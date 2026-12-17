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
