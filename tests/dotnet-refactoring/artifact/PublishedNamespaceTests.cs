namespace RefactorTool.IntegrationTests;

[Trait("Boundary", "Artifact")]
[Collection(SdkCollection.Name)]
public sealed class PublishedNamespaceTests
{
    /// <summary>Exercises the published CLI against a solution, including a sibling in the same file.</summary>
    [RefactorArtifactFact]
    public async Task SingleFileMovesOneTypeAndUpdatesCrossProjectReferences()
    {
        using var fixture = new SdkFixture(twoProjects: true);
        var executable = PublishedArtifactTests.CopyExecutable(fixture);
        fixture.Write("A/Service.cs", "namespace Demo; public class Service {} public class Keep {}");
        fixture.Write("B/Use.cs", "using Key = Demo.Service; using Demo; public class Use { public Key Get(Keep k) => new Service(); }");
        await fixture.Restore();
        var original = fixture.Snapshot();
        var project = File.ReadAllBytes(fixture.Project);
        var request = new Request
        {
            Workspace = fixture.Workspace,
            Project = fixture.Project,
            Operation = "move-namespace",
            Symbol = "T:Demo.Service",
            Namespace = "App.Core"
        };
        (await fixture.Preview(request, artifact: executable)).Previewed();
        fixture.AssertSnapshot(original);
        var plan = fixture.Plan();
        Assert.Equal(2, plan.Edits.Length);
        Assert.All(plan.Edits, e => Assert.Equal("modify", e.Kind));
        (await fixture.Apply(executable)).Applied();
        var source = File.ReadAllText(fixture.Source);
        Assert.Contains("namespace App.Core", source);
        Assert.Contains("namespace Demo", source);
        Assert.Contains("public class Keep {}", source);
        Assert.Equal("using Key = global::App.Core.Service; using Demo; public class Use { public Key Get(Keep k) => new global::App.Core.Service(); }",
            File.ReadAllText(fixture.Consumer));
        Assert.Equal(project, File.ReadAllBytes(fixture.Project));
        await fixture.Dotnet("build", fixture.Workspace, "--no-restore");
    }
}
