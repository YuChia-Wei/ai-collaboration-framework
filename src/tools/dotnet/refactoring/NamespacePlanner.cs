using System.Text;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Microsoft.CodeAnalysis.Text;

namespace RefactorTool;

internal static class NamespacePlanner
{
    public static async Task<Plan> Preview(Request request)
    {
        using var loaded = await WorkspaceLoader.Load(request);
        return await BuildPlan(request, loaded);
    }

    internal static async Task<Plan> BuildPlan(Request request, LoadedWorkspace loaded)
    {
        var destination = request.Namespace!;
        Data.Require(destination.Split('.').All(part => SyntaxFacts.IsValidIdentifier(part) &&
            !part.StartsWith('@') && SyntaxFacts.GetKeywordKind(part) == SyntaxKind.None),
            "invalid_namespace", "Use a nonempty dotted namespace with unescaped identifiers.");
        request = request with
        {
            Workspace = Path.GetFullPath(request.Workspace),
            Project = request.Project is null ? null : Path.GetFullPath(request.Project),
            File = request.File is null ? null : Path.GetFullPath(request.File)
        };
        var before = loaded.Workspace.CurrentSolution;
        await InterfacePlanner.RequireGeneratorScope(before);
        var baseline = await RenamePlanner.Errors(before);
        Data.Require(baseline.Count == 0, "compilation_errors", "Resolve compilation errors before moving a type.", baseline);
        var selected = await RenamePlanner.Select(before, request);
        Data.Require(selected is INamedTypeSymbol
        {
            ContainingType: null, Arity: 0, IsFileLocal: false,
            TypeKind: TypeKind.Class or TypeKind.Interface or TypeKind.Struct or TypeKind.Enum
        } &&
            selected.DeclaringSyntaxReferences.Length == 1, "unsupported_type", "Select one non-generic top-level type in source.");
        var type = (INamedTypeSymbol)selected;
        RenamePlanner.RequireEditable(type, loaded);
        var syntax = await type.DeclaringSyntaxReferences.Single().GetSyntaxAsync();
        if (syntax is not BaseTypeDeclarationSyntax declaration || declaration.Modifiers.Any(SyntaxKind.PartialKeyword) ||
            declaration.Parent is not BaseNamespaceDeclarationSyntax { Parent: CompilationUnitSyntax } scope)
            throw new RefactorFailure("unsupported_type", "Use a non-partial declaration in a single, explicit namespace scope.");

        var source = before.GetDocument(declaration.SyntaxTree)!;
        Data.Require(type.ContainingNamespace.ToDisplayString() != destination, "unchanged_namespace", "The type already belongs to the destination namespace.");
        Data.Require(request.Project is null || Paths.Comparer.Equals(source.Project.FilePath, request.Project),
            "invalid_selector", "Select the project declaring this type.");
        var edits = new Dictionary<DocumentId, List<TextChange>>();
        var header = DeclarationChanges(scope, declaration, destination, await source.GetTextAsync());
        edits.Add(source.Id, header);
        // Check which imports still have a namespace to refer to after the move.
        // Other projects can contribute types to the same namespace.
        var moved = source.WithText((await source.GetTextAsync()).WithChanges(header)).Project.Solution;
        foreach (var project in before.Projects)
        {
            var original = (await project.GetCompilationAsync())!;
            Data.Require(original.GetTypesByMetadataName(destination + "." + type.Name).IsEmpty,
                "namespace_conflict", $"Type already present: {destination}.{type.Name}");
            var next = (await moved.GetProject(project.Id)!.GetCompilationAsync())!;
            var oldRemains = FindNamespace(next, type.ContainingNamespace) is not null;
            foreach (var document in project.Documents)
            {
                var root = (await document.GetSyntaxRootAsync())!;
                Data.Require(!root.DescendantTrivia(descendIntoTrivia: true).Any(t => t.IsKind(SyntaxKind.DisabledTextTrivia)
                    || t.GetStructure() is ConditionalDirectiveTriviaSyntax or ElseDirectiveTriviaSyntax),
                    "conditional_source", $"Conditional declarations or references require manual review: {document.FilePath}");
                var model = (await document.GetSemanticModelAsync())!;
                var changes = References(root, model, type, destination, oldRemains);
                if (document.Id == source.Id && oldRemains)
                    PreservePeers(changes, model, next, declaration, type, destination);
                if (changes.Count == 0) continue;
                if (edits.TryGetValue(document.Id, out var existing)) existing.AddRange(changes);
                else edits.Add(document.Id, changes);
            }
        }

        var after = before;
        var files = new List<FileEdit>();
        var patch = new StringBuilder();
        foreach (var (id, changes) in edits.OrderBy(e => before.GetDocument(e.Key)!.FilePath, StringComparer.Ordinal))
        {
            var doc = before.GetDocument(id)!;
            RenamePlanner.RequireEditableDocument(doc, loaded, "uneditable_reference");
            var path = doc.FilePath!;
            Data.Require((File.GetAttributes(path) & FileAttributes.ReadOnly) == 0, "read_only_source", $"Read-only source: {path}");
            changes.Sort((a, b) => a.Span.Start.CompareTo(b.Span.Start));
            var text = await doc.GetTextAsync();
            var updated = text.WithChanges(changes);
            after = after.WithDocumentText(id, updated);
            if (RenamePlanner.Modify(path, text, updated) is { } edit) files.Add(edit);
            patch.Append(RenamePlanner.Patch(Path.GetRelativePath(Path.GetDirectoryName(request.Workspace)!, path), text, updated, changes));
        }
        await InterfacePlanner.RequireGeneratorScope(after);
        var errors = await RenamePlanner.Errors(after);
        Data.Require(errors.Count == 0, "namespace_conflict", "The proposed move does not compile.", errors);
        var assembly = (await after.GetProject(source.Project.Id)!.GetCompilationAsync())!.Assembly;
        var result = assembly.GetTypeByMetadataName(destination + "." + type.Name);
        Data.Require(result is not null && result.Locations.Any(l => l.SourceTree?.FilePath == source.FilePath),
            "namespace_conflict", "The target type could not be identified at its new location.");
        await NamespaceBindings.Verify(before, after, edits);
        loaded.VerifyInputs();
        return new Plan
        {
            Request = request,
            Sdk = loaded.Sdk,
            Roslyn = typeof(Compilation).Assembly.GetName().Version!.ToString(),
            Symbol = type.GetDocumentationCommentId()!,
            RelatedSymbols = [result!.GetDocumentationCommentId()!],
            Projects = loaded.Projects.ToArray(),
            Inputs = loaded.Inputs.Values.ToArray(),
            Edits = files.ToArray(),
            Patch = patch.ToString(),
            Limits = loaded.Limits.Concat(new[] {
                "Only the selected type and loaded C# source references in this configuration are covered. File paths, projects and assembly names stay unchanged.",
                "A new type identity can break external consumers, reflection and serialization. Review strings, documentation and other configurations separately.",
                OperatingSystem.IsWindows() ? "Keep the workspace idle. File sharing does not protect directory membership." : InputLocks.UnixLimit
            }).Distinct().ToArray()
        };
    }

    private static INamespaceSymbol? FindNamespace(Compilation compilation, INamespaceSymbol name)
    {
        if (name.IsGlobalNamespace) return compilation.GlobalNamespace;
        return FindNamespace(compilation, name.ContainingNamespace)?.GetNamespaceMembers().FirstOrDefault(n => n.Name == name.Name);
    }

    private static List<TextChange> DeclarationChanges(BaseNamespaceDeclarationSyntax scope,
        BaseTypeDeclarationSyntax declaration, string destination, SourceText text)
    {
        var changes = new List<TextChange>();
        var index = scope.Members.IndexOf(declaration);
        if (index == 0) changes.Add(Replace(scope.Name, destination));
        if (scope.Members.Count == 1) return changes;
        Data.Require(scope.Usings.Count == 0 && scope.Externs.Count == 0,
            "unsupported_scope", "Move namespace-local imports outside a shared scope before splitting it.");
        // Split in place to retain the original declaration order, comments and body bytes.
        var nl = text.ToString(TextSpan.FromBounds(text.Lines[0].End, text.Lines[0].EndIncludingLineBreak));
        if (nl.Length == 0) nl = "\n";
        void Split(int position, string name) =>
            changes.Add(new(new TextSpan(position, 0), $"{nl}}}{nl}namespace {name}{nl}{{{nl}"));
        if (scope is FileScopedNamespaceDeclarationSyntax file)
        {
            changes.Add(new(file.SemicolonToken.Span, " {"));
            changes.Add(new(new TextSpan(text.Length, 0), nl + "}" + (text.Lines[^1].Span.IsEmpty ? nl : "")));
        }
        if (index > 0) Split(declaration.FullSpan.Start, destination);
        if (index + 1 < scope.Members.Count) Split(scope.Members[index + 1].FullSpan.Start, scope.Name.ToString());
        return changes;
    }

    private static TextChange Replace(SyntaxNode syntax, string value)
    {
        RequirePlain(syntax, syntax.Span);
        return new(syntax.Span, value);
    }

    private static void RequirePlain(SyntaxNode syntax, TextSpan span) =>
        Data.Require(!syntax.DescendantTrivia(span).Any(t => span.OverlapsWith(t.Span) &&
            !t.IsKind(SyntaxKind.WhitespaceTrivia) && !t.IsKind(SyntaxKind.EndOfLineTrivia)),
            "unsupported_reference", "Rewriting a qualified name would remove comments or directives.");

    // Qualify a former peer (for example a base interface) only if the move
    // drops it from scope. Verify any name still in scope against its old binding.
    private static void PreservePeers(List<TextChange> changes, SemanticModel original, Compilation moved,
        BaseTypeDeclarationSyntax declaration, INamedTypeSymbol type, string destination)
    {
        var site = moved.Assembly.GetTypeByMetadataName(destination + "." + type.Name)?.DeclaringSyntaxReferences.SingleOrDefault();
        if (site is null) throw new RefactorFailure("namespace_conflict", "The moved declaration is ambiguous.");
        var model = moved.GetSemanticModel(site.SyntaxTree);
        foreach (var name in declaration.DescendantNodes().OfType<SimpleNameSyntax>())
        {
            if (name.IsVar || name.Parent is QualifiedNameSyntax q && q.Right == name ||
                name.Parent is AliasQualifiedNameSyntax || name.Parent is MemberAccessExpressionSyntax member && member.Name == name ||
                name is IdentifierNameSyntax id && original.GetAliasInfo(id) is not null) continue;
            var symbol = original.GetSymbolInfo(name).Symbol;
            if (symbol is IMethodSymbol { MethodKind: MethodKind.Constructor } ctor) symbol = ctor.ContainingType;
            if (symbol is not INamedTypeSymbol { ContainingType: null } peer ||
                SymbolEqualityComparer.Default.Equals(peer, type) ||
                !SymbolEqualityComparer.Default.Equals(peer.ContainingNamespace, type.ContainingNamespace)) continue;
            var position = site.Span.Start + name.SpanStart - declaration.SpanStart;
            if (model.LookupNamespacesAndTypes(position, name: peer.Name).Length > 0) continue;
            changes.Add(new(new TextSpan(name.SpanStart, 0), Qualifier(name) + peer.ContainingNamespace.ToDisplayString() + "."));
        }
    }

    // A colon can start a format clause in an interpolation.
    private static string Qualifier(SimpleNameSyntax name) =>
        name.Ancestors().OfType<InterpolationSyntax>().Any() ? "" : "global::";

    private static List<TextChange> References(SyntaxNode root, SemanticModel model, INamedTypeSymbol type,
        string destination, bool oldRemains)
    {
        var changes = new List<TextChange>();
        if (!oldRemains)
        {
            foreach (var import in root.DescendantNodes().OfType<UsingDirectiveSyntax>())
            {
                if (import.Name is { } name && model.GetSymbolInfo(name).Symbol is INamespaceSymbol ns &&
                    ns.ToDisplayString() == type.ContainingNamespace.ToDisplayString())
                    changes.Add(Replace(name, "global::" + destination));
            }
        }

        foreach (var name in root.DescendantNodes(descendIntoTrivia: true).OfType<IdentifierNameSyntax>())
        {
            var spelling = name.Identifier.ValueText;
            if (spelling != type.Name && !(type.Name.EndsWith("Attribute", StringComparison.Ordinal) &&
                spelling + "Attribute" == type.Name && name.Ancestors().OfType<AttributeSyntax>().Any())) continue;
            if (model.GetAliasInfo(name) is not null) continue;
            var symbol = model.GetSymbolInfo(name).Symbol;
            if (symbol is IMethodSymbol { MethodKind: MethodKind.Constructor } ctor) symbol = ctor.ContainingType;
            if (symbol is not INamedTypeSymbol reference || !reference.ContainingAssembly.Identity.Equals(type.ContainingAssembly.Identity)
                || reference.GetDocumentationCommentId() != type.GetDocumentationCommentId()) continue;

            SyntaxNode full = name.Parent switch
            {
                QualifiedNameSyntax q when q.Right == name => q,
                AliasQualifiedNameSyntax alias when alias.Name == name => alias,
                MemberAccessExpressionSyntax member when member.Name == name => member,
                _ => name
            };
            var prefix = TextSpan.FromBounds(full.SpanStart, name.SpanStart);
            RequirePlain(full, prefix);
            changes.Add(new(prefix, Qualifier(name) + destination + "."));
        }
        return changes;
    }
}
