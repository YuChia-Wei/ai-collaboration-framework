# RefactorTool delivery acceptance

Test the actual standalone executable on its native Windows x64, Linux x64
(glibc) or macOS arm64 host. Verify the apphost architecture, BuildHost,
notices, licenses and absence of bundled CoreCLR and test dependencies.
Run preview and apply for Extract Interface, cross-project Rename and Move
Namespace on restored workspaces. The namespace case rebuilds the solution
after checking the sibling declaration, consumer and project file.

Follow the [test overview](../README.md) to publish, extract, and select the
executable. Run from the repository root.

```powershell
dotnet test tests/dotnet-refactoring/artifact/RefactorTool.ArtifactIntegrationTests.csproj -c Release
```
