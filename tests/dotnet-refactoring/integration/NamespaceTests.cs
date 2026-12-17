namespace RefactorTool.IntegrationTests;

public sealed class NamespaceTests
{
    private static Request Move(SemanticWorkspace workspace, string destination = "Modern.Api") =>
        workspace.Rename with { Operation = "move-namespace", NewName = "", Symbol = "T:Demo.Service", Namespace = destination };

    private const string Body = "public class Service { public static int Value => 42; }";
    private const string Peer = "public class Stay { /* keep */ public static int Value => 7; }";
    private const string Client = """
        using Demo;
        using S = global::Demo.Service;
        public static class Probe
        {
            public static string Run() => $"{S.Value}:{Service.Value}:{Demo.Service.Value}:{(global::Demo.Service.Value)}:{Stay.Value}:{nameof(Service)}:Demo.Service";
        }
        """;

    /// <summary>Executes a real consumer and checks which type stayed in the original namespace.</summary>
    [Theory]
    [InlineData("namespace Demo; ", "", true)]
    [InlineData("namespace Demo { ", " }", true)]
    [InlineData("namespace Demo; ", "", false)]
    [InlineData("namespace Demo { ", " }", false)]
    public async Task PreservesSiblingAndCrossProjectReferences(string header, string tail, bool first)
    {
        using var workspace = new SemanticWorkspace(Client);
        var source = header + (first ? Body + " " + Peer : Peer + " " + Body) + tail + "\r\n";
        workspace.Add("A/Service.cs", source, bom: true);
        var original = File.ReadAllBytes(workspace.Source);
        var plan = await NamespacePlanner.BuildPlan(Move(workspace), workspace.Loaded);
        Assert.Equal(original, File.ReadAllBytes(workspace.Source));
        Assert.Equal(Client, File.ReadAllText(workspace.ConsumerPath));
        Assert.Equal("T:Demo.Service", plan.Symbol);
        Assert.Equal(["T:Modern.Api.Service"], plan.RelatedSymbols);
        Assert.Equal(2, plan.Edits.Length);
        Assert.All(plan.Edits, e => Assert.Equal("modify", e.Kind));
        var declaration = SemanticWorkspace.After(plan, workspace.Source);
        Assert.StartsWith("\uFEFF", declaration);
        Assert.Contains(Peer, declaration);
        Assert.Contains(Body, declaration);
        Assert.DoesNotContain("\n", declaration.Replace("\r\n", ""));
        var client = SemanticWorkspace.After(plan, workspace.ConsumerPath);
        Assert.Contains("using S = global::Modern.Api.Service;", client);
        Assert.Contains("using Demo;", client);
        Assert.Contains("S.Value", client);
        Assert.Contains("Stay.Value", client);
        Assert.Contains("namespace Modern.Api", plan.Patch);
        Assert.Equal("42:42:42:42:7:Service:Demo.Service", await workspace.RunConsumer(plan, client));
    }

    /// <summary>Uses a position selector and keeps a single-file change localized to the namespace.</summary>
    [Theory]
    [InlineData("namespace Demo; ", "")]
    [InlineData("namespace Demo { ", " }")]
    public async Task MovesOneDeclarationByPosition(string header, string tail)
    {
        using var workspace = new SemanticWorkspace("using Demo; class Caller { public Service Get() => new Service(); }");
        workspace.Add("A/Service.cs", header + Body + tail);
        var request = Move(workspace) with { File = workspace.Source, Line = 1, Column = header.Length + 14, Project = null, Symbol = null };
        var plan = await NamespacePlanner.BuildPlan(request, workspace.Loaded);
        Assert.Equal(header.Replace("Demo", "Modern.Api") + Body + tail, SemanticWorkspace.After(plan, workspace.Source));
        Assert.Contains("using global::Modern.Api;", SemanticWorkspace.After(plan, workspace.ConsumerPath));
    }

    [Fact]
    public async Task PreservesOriginalInterfaceAndDerivedType()
    {
        using var workspace = new SemanticWorkspace(SemanticWorkspace.Consumer);
        workspace.Add("A/Service.cs", SemanticWorkspace.Service);
        var plan = await NamespacePlanner.BuildPlan(Move(workspace), workspace.Loaded);
        var source = SemanticWorkspace.After(plan, workspace.Source);
        Assert.Contains("class Service : global::Demo.IService", source);
        Assert.Contains("class Derived : global::Modern.Api.Service", source);
        var client = SemanticWorkspace.After(plan, workspace.ConsumerPath);
        Assert.Contains("Get Service", client);
        Assert.Equal("11", await workspace.RunConsumer(plan, client +
            "\npublic class Probe { public static string Run() => new Use().Run().ToString(); }"));
    }

    /// <summary>A former peer cannot silently become a different type with the same spelling.</summary>
    [Fact]
    public async Task RefusesSilentRebinding()
    {
        using var workspace = new SemanticWorkspace();
        workspace.Add("A/Service.cs", "namespace Demo; public class Service { public Helper Get() => new Helper(); }");
        workspace.Add("A/Names.cs", "namespace Demo { public class Helper {} } namespace Modern.Api { public class Helper {} }");
        await Reject(workspace, Move(workspace), "namespace_binding_changed");
    }

    /// <summary>Introducing the type must not redirect a previously unrelated reference.</summary>
    [Fact]
    public async Task DetectsShadowedConsumer()
    {
        using var workspace = new SemanticWorkspace("using Other; namespace Modern.Api; public class User { public Service Instance => new Service(); }");
        workspace.Add("A/Service.cs", "namespace Demo; " + Body);
        workspace.Add("A/Other.cs", "namespace Other; public class Service {}");
        await Reject(workspace, Move(workspace), "namespace_binding_changed");
    }

    [Theory]
    [InlineData("namespace Demo; public partial class Service {}", "unsupported_type")]
    [InlineData("namespace Demo; public interface Service<T> {}", "ambiguous_symbol")]
    [InlineData("namespace Demo; public class Service {}\n#if OTHER\nclass Later {}\n#endif", "conditional_source")]
    [InlineData("namespace Demo { using System; public class Service {} class A {} }", "unsupported_scope")]
    [InlineData("namespace Demo { class Service {} } namespace Modern.Api { class Service {} }", "namespace_conflict")]
    public async Task RejectsUnsupportedInputs(string code, string reason)
    {
        using var workspace = new SemanticWorkspace();
        workspace.Add("A/Service.cs", code);
        await Reject(workspace, Move(workspace), reason);
    }

    [Theory]
    [InlineData("Demo", "unchanged_namespace")]
    [InlineData("X..Y", "invalid_namespace")]
    [InlineData("class.Test", "invalid_namespace")]
    [InlineData(@"A.\B", "invalid_namespace")]
    public async Task ValidatesNamespace(string target, string reason)
    {
        using var workspace = new SemanticWorkspace();
        workspace.Add("A/Service.cs", "namespace Demo; " + Body);
        await Reject(workspace, Move(workspace, target), reason);
    }

    [Fact]
    public async Task GeneratedConsumerIsNotEdited()
    {
        using var workspace = new SemanticWorkspace("class Generated { Demo.Service s = new(); }");
        workspace.Add("A/Service.cs", "namespace Demo; " + Body);
        workspace.Loaded.UneditableSources.Add(workspace.ConsumerPath, "generated");
        await Reject(workspace, Move(workspace), "uneditable_reference");
    }

    [Fact]
    public async Task MovesOnlyMiddleTypeAndPreservesSiblingReferences()
    {
        using var workspace = new SemanticWorkspace();
        const string before = "namespace Demo { public class Before {} ";
        const string after = "class Next { public Service Create() => new Service(); } }";
        workspace.Add("A/Service.cs", before + Body + " " + after);
        var plan = await NamespacePlanner.BuildPlan(Move(workspace), workspace.Loaded);
        var source = SemanticWorkspace.After(plan, workspace.Source);
        Assert.StartsWith(before, source);
        Assert.Contains("namespace Modern.Api", source);
        Assert.EndsWith("class Next { public global::Modern.Api.Service Create() => new global::Modern.Api.Service(); } }", source);
        const string probe = "public class Probe { public static string Run() => typeof(Demo.Before).Name + typeof(Modern.Api.Service).Name; }";
        Assert.Equal("BeforeService", await workspace.RunConsumer(plan, probe));
    }

    [Fact]
    public async Task UpdatesStaticImportsAndAliasesWithoutRenamingLookalikes()
    {
        using var workspace = new SemanticWorkspace("""
            using static Demo.Service;
            using Old = Demo;
            using Unrelated = Other.Service;
            public static class Probe
            {
                public static string Run() => Value + ":" + Old::Service.Value + ":" + Old.Stay.Value + ":" + Unrelated.Value;
            }
            """);
        workspace.Add("A/Service.cs", "namespace Demo; " + Body);
        workspace.Add("A/Keep.cs", "namespace Demo; " + Peer);
        workspace.Add("A/Other.cs", "namespace Other; public class Service { public static int Value => 9; }");
        var plan = await NamespacePlanner.BuildPlan(Move(workspace), workspace.Loaded);
        var client = SemanticWorkspace.After(plan, workspace.ConsumerPath);
        Assert.Contains("using static global::Modern.Api.Service;", client);
        Assert.Contains("using Old = Demo;", client);
        Assert.Contains("using Unrelated = Other.Service;", client);
        Assert.Equal("42:42:7:9", await workspace.RunConsumer(plan, client));
    }

    [Fact]
    public async Task RejectsACommentThatWouldBeRemovedWithAQualifier()
    {
        using var workspace = new SemanticWorkspace("class Use { Demo /* reason */ .Service s = new(); }");
        workspace.Add("A/Service.cs", "namespace Demo; " + Body);
        await Reject(workspace, Move(workspace), "unsupported_reference");
    }

    [Fact]
    public async Task RejectsPartialAcrossFiles()
    {
        using var workspace = new SemanticWorkspace();
        workspace.Add("A/Service.cs", "namespace Demo; public partial class Service {}");
        workspace.Add("A/Other.cs", "namespace Demo; public partial class Service {}");
        await Reject(workspace, Move(workspace), "unsupported_type");
    }

    [Fact]
    public async Task RejectsCrossAssemblyDestinationCollision()
    {
        using var workspace = new SemanticWorkspace("namespace Modern.Api; public class Service {}");
        workspace.Add("A/Service.cs", "namespace Demo; " + Body);
        await Reject(workspace, Move(workspace), "namespace_conflict");
    }

    [Fact]
    public async Task RejectsRebindingAnExtensionMethodWhenTheCallStillCompiles()
    {
        using var workspace = new SemanticWorkspace();
        workspace.Add("A/Service.cs", "namespace Demo; public class Service { public int Run() => 1.Read(); }");
        workspace.Add("A/Methods.cs", """
            namespace Demo { public static class Original { public static int Read(this int n) => 1; } }
            namespace Modern.Api { public static class New { public static int Read(this int n) => 2; } }
            """);
        await Reject(workspace, Move(workspace), "namespace_binding_changed");
    }

    [Theory]
    [InlineData("foreach (var item in x) return item; return -1;", "System.Collections.Generic.IEnumerator<int> GetEnumerator(this Shared.Items x)")]
    [InlineData("return await x;", "System.Runtime.CompilerServices.TaskAwaiter<int> GetAwaiter(this Shared.Items x)")]
    [InlineData("var (a, b) = x; return a;", "void Deconstruct(this Shared.Items x, out int a, out int b)")]
    [InlineData("return x is (1, 2) ? 1 : 0;", "void Deconstruct(this Shared.Items x, out int a, out int b)")]
    [InlineData("var bag = new Shared.Bag { 5 }; return 1;", "void Add(this Shared.Bag x, int item)")]
    [InlineData("return from n in x select n + 1;", "int Select(this Shared.Items x, System.Func<int, int> selector)")]
    public async Task RefusesRebindingImplicitExtensionCalls(string body, string signature)
    {
        using var workspace = new SemanticWorkspace();
        workspace.Add("A/Service.cs", $$"""
            namespace Demo;
            public class Service {
                public async System.Threading.Tasks.Task<int> Read(Shared.Items x) { {{body}} }
            }
            """);
        workspace.Add("A/Methods.cs", $$"""
            namespace Shared {
                public class Items {}
                public class Bag : System.Collections.IEnumerable {
                    public System.Collections.IEnumerator GetEnumerator() => throw new System.Exception();
                }
            }
            namespace Demo { public static class Original { public static {{signature}} => throw new System.Exception("Original"); } }
            namespace Modern.Api { public static class Different { public static {{signature}} => throw new System.Exception("Different"); } }
            """);
        await Reject(workspace, Move(workspace), "namespace_binding_changed");
    }

    [Fact]
    public async Task PreservesAttributeShorthand()
    {
        using var workspace = new SemanticWorkspace("[Demo.Marker] public class Use {}");
        workspace.Add("A/Service.cs", "namespace Demo; public class MarkerAttribute : System.Attribute {}");
        var plan = await NamespacePlanner.BuildPlan(Move(workspace) with { Symbol = "T:Demo.MarkerAttribute" }, workspace.Loaded);
        Assert.Contains("[global::Modern.Api.Marker]", SemanticWorkspace.After(plan, workspace.ConsumerPath));
    }

    [Fact]
    public async Task AllowsStableImplicitCalls()
    {
        using var workspace = new SemanticWorkspace();
        workspace.Add("A/Service.cs", """
            namespace Demo;
            public class Service {
                public async System.Threading.Tasks.Task<int> Read() {
                    var items = new System.Collections.Generic.List<int> { 1, 2 };
                    var (a, b) = (1, 2);
                    foreach (var item in items) await System.Threading.Tasks.Task.Yield();
                    return a + b;
                }
            }
            """);
        var plan = await NamespacePlanner.BuildPlan(Move(workspace), workspace.Loaded);
        Assert.Single(plan.Edits);
    }

    private static async Task Reject(SemanticWorkspace workspace, Request request, string reason)
    {
        var original = File.ReadAllBytes(workspace.Source);
        var failure = await Assert.ThrowsAsync<RefactorFailure>(() => NamespacePlanner.BuildPlan(request, workspace.Loaded));
        Assert.Equal(reason, failure.Code);
        Assert.Equal(original, File.ReadAllBytes(workspace.Source));
    }
}
