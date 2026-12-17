# RefactorTool integration tests

Verify Rename, Move Namespace and Extract Interface with real Roslyn compilations, command
input and apply preflight with local files, and project loading and compile
inclusion with MSBuild. Native SDK cases require a stable .NET 10 SDK on
Windows x64, Linux x64 (glibc) or macOS arm64. Link fixtures use PowerShell on
Windows and symbolic links or `ln` on Unix. The writer tests check actual
sharing, save-by-rename, deletion, hard links and changes during flush.

Run from the repository root.

```powershell
dotnet test tests/dotnet-refactoring/integration/RefactorTool.IntegrationTests.csproj
```

See the [test overview](../README.md) for fixtures and scenario mapping.

## Debug a Rename across two projects

Open the integration project in your IDE or run this filter at the repository
root with the .NET 10 SDK.

```powershell
dotnet test tests/dotnet-refactoring/integration/RefactorTool.IntegrationTests.csproj -c Release --filter "FullyQualifiedName~RenameTests.TypeRenameUpdatesDeclarationAndConsumer"
```

The two rows in `RenameTests.cs` rename either `Service` or `IService`. Read
the library and consumer in `SemanticWorkspace.Service` and
`SemanticWorkspace.Consumer` in `TestWorkspace.cs`. Debug either row and
break in `ThenUpdateDeclarationAndConsumer`. Inspect
`SemanticWorkspace.After(plan, workspace.Source)` and
`SemanticWorkspace.After(plan, workspace.ConsumerPath)`. For the class row,
expect `class RenamedService : IService` and `new RenamedService()`. For the
interface row, expect `class Service : IRenamedService` and a consumer variable
of type `IRenamedService`.

The fixture creates disposable files. Preview leaves the originals untouched.
For command-line refusal behavior, run
`RenameRefusesDerivedMethodShadowingWithoutAPlanOrSourceWrites` in the same
test project. To check a standalone executable against restored projects,
use the [artifact tests](../artifact/README.md).
