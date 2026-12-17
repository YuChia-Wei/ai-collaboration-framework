using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Microsoft.CodeAnalysis.Operations;
using Microsoft.CodeAnalysis.Text;

namespace RefactorTool;

// Rebind the actual proposed texts. A clean compilation can still select a
// different type, overload or extension method after a change in scope.
internal static class NamespaceBindings
{
    internal static async Task Verify(Solution before, Solution after, Dictionary<DocumentId, List<TextChange>> edits)
    {
        var maps = edits.ToDictionary(e => before.GetDocument(e.Key)!.FilePath!, e => new Offsets(e.Value), Paths.Comparer);
        foreach (var doc in before.Projects.SelectMany(p => p.Documents))
        {
            var original = (await doc.GetSemanticModelAsync())!;
            var current = (await after.GetDocument(doc.Id)!.GetSemanticModelAsync())!;
            var root = await current.SyntaxTree.GetRootAsync();
            maps.TryGetValue(doc.FilePath!, out var map);
            var prior = await original.SyntaxTree.GetRootAsync();
            Data.Require(ImplicitCalls(original, prior, maps).SequenceEqual(ImplicitCalls(current, root, null)),
                "namespace_binding_changed", $"The move would change an implicit call in {doc.FilePath}.");
            var names = prior.DescendantNodes(descendIntoTrivia: true).OfType<SimpleNameSyntax>();
            foreach (var name in names)
            {
                // Rewritten qualifiers and namespace headers have no old binding to preserve.
                // The final type token remains in the text and must still denote the same declaration.
                var pos = name.SpanStart;
                if (map?.InsideChange(pos) == true) continue;
                var token = root.FindToken(map?.Project(pos) ?? pos, findInsideTrivia: true);
                if (token.Parent is not SimpleNameSyntax other || token.ValueText != name.Identifier.ValueText ||
                    Identity(original.GetSymbolInfo(name), maps) != Identity(current.GetSymbolInfo(other), null))
                    throw new RefactorFailure("namespace_binding_changed",
                        $"The move would change a binding at {doc.FilePath}:{pos} ({name}).");
            }
        }
    }

    // Header edits and type qualifiers never change the order of these calls.
    // Their target methods can change even though no identifier spells them.
    private static IEnumerable<string> ImplicitCalls(SemanticModel model, SyntaxNode root, Dictionary<string, Offsets>? maps)
    {
        string Target(ISymbol? symbol) => symbol is null ? "-" : Key(symbol, maps);
        IEnumerable<string> Deconstruct(DeconstructionInfo info)
        {
            yield return Target(info.Method);
            if (!info.Nested.IsDefaultOrEmpty)
                foreach (var child in info.Nested)
                    foreach (var item in Deconstruct(child)) yield return item;
        }

        foreach (var node in root.DescendantNodes())
        {
            switch (node)
            {
                case CommonForEachStatementSyntax loop:
                    var enumerator = model.GetForEachStatementInfo(loop);
                    yield return Target(enumerator.GetEnumeratorMethod);
                    yield return Target(enumerator.MoveNextMethod);
                    yield return Target(enumerator.CurrentProperty);
                    yield return Target(enumerator.DisposeMethod);
                    if (loop is ForEachVariableStatementSyntax variables)
                        foreach (var item in Deconstruct(model.GetDeconstructionInfo(variables))) yield return item;
                    break;
                case AwaitExpressionSyntax expression:
                    var awaiter = model.GetAwaitExpressionInfo(expression);
                    yield return Target(awaiter.GetAwaiterMethod);
                    yield return Target(awaiter.GetResultMethod);
                    yield return Target(awaiter.IsCompletedProperty);
                    break;
                case AssignmentExpressionSyntax { Left: TupleExpressionSyntax or DeclarationExpressionSyntax } assignment:
                    foreach (var item in Deconstruct(model.GetDeconstructionInfo(assignment))) yield return item;
                    break;
                case RecursivePatternSyntax { PositionalPatternClause: not null } pattern:
                    yield return Target((model.GetOperation(pattern) as IRecursivePatternOperation)?.DeconstructSymbol);
                    break;
                case InitializerExpressionSyntax initializer when initializer.IsKind(SyntaxKind.CollectionInitializerExpression):
                    foreach (var element in initializer.Expressions)
                        yield return Identity(model.GetCollectionInitializerSymbolInfo(element), maps);
                    break;
                case QueryClauseSyntax clause:
                    var query = model.GetQueryClauseInfo(clause);
                    yield return Identity(query.CastInfo, maps);
                    yield return Identity(query.OperationInfo, maps);
                    break;
                case SelectOrGroupClauseSyntax select:
                    yield return Identity(model.GetSymbolInfo(select), maps);
                    break;
                case OrderingSyntax order:
                    yield return Identity(model.GetSymbolInfo(order), maps);
                    break;
            }
        }
    }

    private static string Identity(SymbolInfo info, Dictionary<string, Offsets>? maps) =>
        info.Symbol is { } symbol ? Key(symbol, maps) :
            info.CandidateReason + ":" + string.Join(";", info.CandidateSymbols.Select(s => Key(s, maps)).Order(StringComparer.Ordinal));

    private static string Key(ISymbol symbol, Dictionary<string, Offsets>? maps)
    {
        if (symbol is IAliasSymbol alias) return Key(alias.Target, maps);
        if (symbol is INamespaceSymbol ns) return "namespace:" + ns.ToDisplayString();
        if (symbol is IMethodSymbol { ReducedFrom: { } extension }) symbol = extension;
        symbol = symbol.OriginalDefinition;
        // Source declaration IDs change even for unselected methods whose
        // parameters include the moved type. Compare the declaration sites.
        var prefix = $"{symbol.Kind}|{symbol.ContainingAssembly?.Identity}|{symbol.MetadataName}|";
        var location = symbol.Locations.FirstOrDefault(l => l.IsInSource);
        if (location?.SourceTree is not { } tree) return prefix + (symbol.GetDocumentationCommentId() ?? symbol.ToDisplayString());
        var position = location.SourceSpan.Start;
        if (maps is not null && maps.TryGetValue(tree.FilePath, out var map)) position = map.Project(position);
        return $"{prefix}{tree.FilePath}|{position}";
    }

    // Map original token positions through the sorted, non-overlapping edits.
    private sealed class Offsets
    {
        private readonly TextSpan[] spans;
        private readonly int[] delta;

        public Offsets(List<TextChange> changes)
        {
            spans = changes.Select(c => c.Span).ToArray();
            delta = new int[changes.Count + 1];
            for (var i = 0; i < spans.Length; i++)
                delta[i + 1] = delta[i] + changes[i].NewText!.Length - spans[i].Length;
        }

        private int Completed(int position)
        {
            int low = 0, high = spans.Length;
            while (low < high)
            {
                var mid = low + (high - low) / 2;
                if (spans[mid].End <= position) low = mid + 1;
                else high = mid;
            }
            return low;
        }

        public int Project(int position) => position + delta[Completed(position)];
        public bool InsideChange(int position)
        {
            var index = Completed(position);
            return index < spans.Length && spans[index].Contains(position);
        }
    }
}
