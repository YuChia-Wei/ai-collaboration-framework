using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;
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
            var names = (await original.SyntaxTree.GetRootAsync()).DescendantNodes(descendIntoTrivia: true).OfType<SimpleNameSyntax>();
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

    private static string Identity(SymbolInfo info, Dictionary<string, Offsets>? maps)
    {
        string Key(ISymbol symbol)
        {
            if (symbol is IAliasSymbol alias) return Key(alias.Target);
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
        return info.Symbol is { } symbol ? Key(symbol) :
            info.CandidateReason + ":" + string.Join(";", info.CandidateSymbols.Select(Key).Order(StringComparer.Ordinal));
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
