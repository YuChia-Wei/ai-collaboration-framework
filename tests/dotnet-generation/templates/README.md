# Native template tests

The source integration project registers the canonical source copied at build
time in an isolated `dotnet new` hive. Five cases cover discovery of the seven
short names, a typed consumer of the three C# items, both generated API starters
and the two generated domain contract project shapes. Each case uses its own
output directory. The API cases build and start a generated app and follow the
created work item's HTTP Location. The tests discover the .NET 10 SDK and
ASP.NET Core 10.0 runtime automatically.

The source cases use xUnit with BDDfy and named Given/When/Then steps. Each
case sets up its fixture, performs the real SDK or HTTP action, and checks its
observable result. The generated domain contract examples use their own
Given/When/Then steps.

```text
dotnet test tests/dotnet-generation/templates/Generation.Templates.IntegrationTests.csproj -c Release
```

The daily tools solution also runs the six package-free example tests directly
from their source project. The knowledge template workflow generates that
example and runs the same cases from the generated project. The
[optional CT-005 example](../../../src/knowledge/dotnet/testing/domain-contract-examples.md)
restores five exact ArchPrecept Contracts 0.1.0 packages and supports .NET 8/10.

The artifact project tests registration and named generation from the actual
nupkg and its extracted content. Use the
[artifact preparation commands](../../../src/tools/dotnet/README.md#published-artifact-acceptance)
to set the absolute `AICF_TEMPLATE_PACKAGE` path before running:

```text
dotnet test tests/dotnet-generation/templates/artifact/Generation.Templates.ArtifactIntegrationTests.csproj -c Release
```
