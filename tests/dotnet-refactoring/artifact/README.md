# RefactorTool delivery acceptance

Test the actual standalone executable on its native Windows x64, Linux x64
(glibc) or macOS arm64 host. Verify the apphost architecture, BuildHost,
notices, licenses and absence of bundled CoreCLR and test dependencies.
Run preview and apply for Extract Interface and cross-project Rename on real
restored workspaces.

Follow the [test overview](../README.md) to publish, extract, and select the
executable. Run from the repository root.

```powershell
dotnet test tests/dotnet-refactoring/artifact/RefactorTool.ArtifactIntegrationTests.csproj -c Release
```
