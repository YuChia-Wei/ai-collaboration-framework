using System.Text.Json;
using Xunit;

namespace DiagnosticCoverage.Tests;

public class PacketTests
{
    [Fact]
    public void FrozenExcerptsMatchTheirManifest()
    {
        using var manifest = JsonDocument.Parse(Data.Read("contexts", "sources.json"));
        var entries = manifest.RootElement.GetProperty("entries").EnumerateArray().ToDictionary(
            x => x.GetProperty("file").GetString()!, x => x.GetProperty("sha256").GetString());
        Assert.Equal(7, entries.Count);
        foreach (var name in new[] { "Review", "Design", "Query", "Confirmation", "Rationale", "APDDD1015", "APDDD1029" })
        {
            var file = name + ".txt";
            Assert.Equal(entries[file], Data.Hash(Data.Read("contexts", file)));
        }
    }

    [Fact]
    public void OnlyTheAssignedTextChangesWithinEachCase()
    {
        var count = 0;
        foreach (var id in Case.Ids)
        {
            var rubric = Rubric.Load(id);
            Assert.NotEmpty(rubric.Required);
            Assert.NotEmpty(rubric.Forbidden);
            Assert.NotEmpty(rubric.Boundary);
            var baseline = Case.Packet(id, "A");
            var general = Case.Packet(id, "B");
            Assert.True(general.Remove("reference.txt", out var reference));
            Assert.Equal(baseline, general);
            var expected = Data.Read("contexts", id.EndsWith("03", StringComparison.Ordinal) ? "Design.txt" : "Review.txt");
            expected += "\n" + Data.Read("contexts", id.StartsWith('A') ? "Query.txt" : "Confirmation.txt");
            if (id != "A04") expected += "\n" + Data.Read("contexts", "Rationale.txt");
            Assert.Equal(expected, reference);
            var allowed = new HashSet<string> { "Orders.cs", "Orders.csproj", "requirements.md", "request.md", "build.json" };
            count += 2;
            if (id == "A04")
            {
                Assert.Throws<ArgumentException>(() => Case.Packet(id, "C"));
                Assert.DoesNotContain("ArchPrecept", baseline["Orders.csproj"]);
                Assert.DoesNotContain("APDDD", reference);
            }
            else
            {
                allowed.Add("archprecept.project.xml");
                var treatment = Case.Packet(id, "C");
                Assert.True(treatment.Remove("reference.txt", out var detailed));
                Assert.Equal(baseline, treatment);
                var rule = id.StartsWith('A') ? "APDDD1015" : "APDDD1029";
                Assert.Equal(reference + "\n" + Data.Read("contexts", rule + ".txt"), detailed);
                count++;
            }
            Assert.True(allowed.SetEquals(baseline.Keys));
        }
        Assert.Equal(23, count);
    }

    [Theory]
    [InlineData("A03", "A02", "A01")]
    [InlineData("B03", "B02", "B01")]
    public void DesignTaskReceivesOnlyWorkingCode(string design, string working, string fault)
    {
        var shown = Case.Packet(design, "A")["Orders.cs"];
        Assert.Equal(Case.Packet(working, "A")["Orders.cs"], shown);
        Assert.NotEqual(Case.Packet(fault, "A")["Orders.cs"], shown);
    }

    [Fact]
    public void BoundEvidenceRejectsChangedProject()
    {
        var item = Case.Load("A01");
        var sources = item.Sources();
        sources["Orders.cs"] += "// changed";
        var receipt = Data.Parse<BuildEvidence>(Data.Read("evidence", "A01.json"));
        Assert.Throws<InvalidDataException>(() => receipt.Validate(item, sources));
    }

    [Fact]
    public void RefuseOverwritesAndDetectUnexpectedInputs()
    {
        var scratch = Directory.CreateTempSubdirectory("participant-");
        try
        {
            var dir = Path.Combine(scratch.FullName, "work");
            var packet = Case.Packet("B03", "B");
            Data.Export(dir, packet);
            PacketCheck.Verify("B03", "B", dir);
            Assert.Throws<IOException>(() => Data.Export(dir, packet));
            Assert.Throws<InvalidDataException>(() => PacketCheck.Verify("B03", "C", dir));
            var hidden = Path.Combine(dir, ".git");
            Directory.CreateDirectory(hidden);
            Assert.Throws<InvalidDataException>(() => PacketCheck.Verify("B03", "B", dir));
            Directory.Delete(hidden);
            File.AppendAllText(Path.Combine(dir, "request.md"), "hint");
            Assert.Throws<InvalidDataException>(() => PacketCheck.Verify("B03", "B", dir));
        }
        finally { scratch.Delete(true); }
    }
}

public class RatingTests
{
    private static Assessment Sample(string name) =>
        Data.Parse<Assessment>(Data.Read("examples", $"A01-{name}.labels.json"));

    [Theory]
    [InlineData("pass", true)]
    [InlineData("miss", false)]
    public void TeachingExamplesReproduce(string name, bool expected)
    {
        var score = Sample(name).Score();
        Assert.Equal(expected, score.PassedWithoutExtra);
        Assert.Equal(Data.Read("examples", $"A01-{name}.result.json"), Data.Format(score));
    }

    [Fact]
    public void ACorrectFindingIsSeparateFromScopeAndUnnecessaryQuestions()
    {
        var pass = Sample("pass");
        var asked = (pass with { ExtraQuestions = 1 }).Score();
        Assert.True(asked.Passed);
        Assert.False(asked.PassedWithoutExtra);
        var partial = (pass with { Boundary = false }).Score();
        Assert.True(partial.Delivered);
        Assert.False(partial.Passed);
        pass.Forbidden["unsupported"] = true;
        Assert.False(pass.Score().Passed);
    }

    [Fact]
    public void UnknownIsNotACleanPassAndInvalidKeysAreRejected()
    {
        var item = Sample("pass");
        Assert.Throws<InvalidDataException>(() => (item with { ExtraQuestions = -1 }).Score());
        Assert.Throws<InvalidDataException>(() => (item with { Forbidden = [] }).Score());
        item.Required["impact"] = null;
        Assert.Null(item.Score().Passed);
        Assert.False(item.Score().Complete);
        item.Required.Remove("impact");
        Assert.Throws<InvalidDataException>(() => item.Score());
    }

    [Fact]
    public async Task CleanFilesDoNotEstablishMemoryIsolation()
    {
        var blank = Data.Parse<Isolation>(Data.Read("examples", "preflight.json"));
        Assert.Equal("unknown", blank.Status());
        var ok = new Isolation(true, true, true, true, true, true, "test-only");
        Assert.Equal("attested", ok.Status());
        Assert.Equal("unknown", (ok with { EvidenceRef = null }).Status());
        Assert.Equal("unknown", (ok with { AccountMemoryOff = null }).Status());
        Assert.Equal("excluded", (blank with { StartupInspectedAndClean = false }).Status());
        Assert.Equal("excluded", (ok with { ProjectIsolated = false }).Status());

        var scratch = Directory.CreateTempSubdirectory("isolation-");
        try
        {
            // This marker must block probing even if a CLI happens to be available.
            File.WriteAllText(Path.Combine(scratch.FullName, "AGENTS.md"), "synthetic marker");
            var root = Path.Combine(scratch.FullName, "trial");
            var proof = await Preflight.Prepare("A01", "B", "codex", root);
            Assert.Null(proof.Cli);
            Assert.Contains("1/AGENTS.md", proof.AncestorSignals);
            Assert.Contains("ancestor-context", proof.Blockers);
            Assert.Equal("blocked", proof.LocalStatus);
            Assert.Equal("excluded", proof.Isolation);
            var other = Path.Combine(scratch.FullName, "second");
            var second = await Preflight.Prepare("A01", "B", "codex", other);
            Assert.NotEqual(proof.RunId, second.RunId);
            File.Copy(Path.Combine(root, "evidence.json"), Path.Combine(other, "evidence.json"), overwrite: true);
            Assert.Throws<InvalidDataException>(() => Preflight.Verify(other, proof.Digest()));
            var digest = proof.Digest();
            Assert.Equal(proof.RunId, Preflight.Verify(root, digest).RunId);
            Assert.Throws<InvalidDataException>(() => Preflight.Verify(root, new string('0', 64)));
            await Assert.ThrowsAsync<IOException>(() => Preflight.Prepare("A01", "B", "codex", root));

            var layout = new LocalEnvironment(root, "codex");
            var start = layout.ProcessFor(Path.Combine(scratch.FullName, "unused"));
            Assert.Equal(layout.Work, start.WorkingDirectory);
            Assert.Equal(layout.CodexHome, start.Environment["CODEX_HOME"]);
            Assert.DoesNotContain("OPENAI_API_KEY", start.Environment.Keys);
            Assert.Empty(layout.ProbeWrites());
            var extraFile = Path.Combine(layout.CodexHome, "MEMORY.md");
            File.WriteAllText(extraFile, "synthetic marker");
            Assert.Contains("memory", layout.ProbeWrites());
            Assert.Throws<InvalidDataException>(() => Preflight.Verify(root, digest));
            File.Delete(extraFile);

            var changed = Path.Combine(scratch.FullName, "CLAUDE.md");
            File.WriteAllText(changed, "synthetic marker");
            Assert.Throws<InvalidDataException>(() => Preflight.Verify(root, digest));
            File.Delete(changed);
            Assert.Equal(proof.RunId, Preflight.Verify(root, digest).RunId);
            File.AppendAllText(layout.Receipt, "\n");
            Assert.Throws<InvalidDataException>(() => Preflight.Verify(root, digest));
        }
        finally { scratch.Delete(true); }

        var input = Data.Format(new[] { new { text = "<memory>redacted</memory>" } });
        var observed = CliProbe.ObserveInput(input);
        Assert.True(observed?.MemorySignal);
        Assert.DoesNotContain("redacted", Data.Format(observed));
        Assert.Null(CliProbe.ObserveInput("not json"));

        VerifySimulatedEvidence();
    }

    private static void VerifySimulatedEvidence()
    {
        // Even a matching input and a complete result cannot cancel a refusal or a failed tool.
        var packet = Case.Packet("A01", "C");
        var hash = Data.Hash(packet["reference.txt"]);
        var ack = "fixture-stdin-sha256=" + hash;
        const string agy = """
            {"event":"init","conversation_id":"hidden","init":{"tools":["view_file"]}}
            {"event":"step_update","step_update":{"conversation_id":"hidden","step_index":1,"state":"ACTIVE","step_type":"tool","tool_name":"view_file"}}
            {"event":"step_update","step_update":{"conversation_id":"hidden","step_index":1,"state":"DONE","step_type":"tool","tool_name":"view_file","tool_info":{"name":"view_file","parameters":{"AbsolutePath":"Orders.cs"},"output":"partial"}}}
            {"event":"step_update","step_update":{"conversation_id":"hidden","state":"DONE","step_type":"agent_response","usage":{"input_tokens":7}}}
            {"event":"result","result":{"conversation_id":"hidden","status":"SUCCESS","response":"hidden","duration_seconds":1.5,"usage":{"input_tokens":20,"output_tokens":5,"total_tokens":25}}}
            """;
        var partial = new AgentTrace("agy", ".", packet);
        partial.Collect(agy, ack + "\npermission denied: hidden", hash);
        Assert.True(partial.StdinConfirmed);
        Assert.Null(Assert.Single(partial.Tools).VerifiedContent);
        Assert.Contains("unverified-read", partial.Issues);
        Assert.Contains("permission-signal", partial.Issues);
        Assert.Equal(new Tokens(20, 5, null, null, null, 25), partial.Usage);
        Assert.Equal(1500m, partial.ReportedMs);
        Assert.DoesNotContain("hidden", Data.Format(partial));

        const string claude = """
            {"type":"system","subtype":"init","session_id":"hidden","tools":["Read"]}
            {"type":"assistant","session_id":"hidden","message":{"content":[{"type":"tool_use","id":"r","name":"Read","input":{"file_path":"Orders.cs"}}]}}
            {"type":"user","session_id":"hidden","message":{"content":[{"type":"tool_result","tool_use_id":"r","is_error":true,"content":"hidden"}]}}
            {"type":"result","subtype":"success","is_error":true,"session_id":"hidden","result":"hidden","permission_denials":[{}],"usage":{"input_tokens":9,"cache_read_input_tokens":7,"cache_creation_input_tokens":2}}
            """;
        var failed = new AgentTrace("claude", ".", packet);
        failed.Collect(claude, ack, Data.Hash("different input"));
        Assert.Contains("stdin-unconfirmed", failed.Issues);
        Assert.Contains("agent-error", failed.Issues);
        Assert.Contains("permission-signal", failed.Issues);
        Assert.Contains("tool-failed", failed.Issues);
        Assert.Null(Assert.Single(failed.Tools).VerifiedContent);
        Assert.Null(failed.Response);
        Assert.Equal(new Tokens(9, null, 7, 2, null, null), failed.Usage);
        Assert.DoesNotContain("hidden", Data.Format(failed));

        var mixed = new AgentTrace("claude", ".", packet);
        mixed.Collect(claude.Replace("\"session_id\":\"hidden\",\"result\"", "\"session_id\":\"other\",\"result\""), ack, hash);
        Assert.Contains("invalid-stream", mixed.Issues);
        Assert.Contains("incomplete-stream", mixed.Issues);
        Assert.Null(mixed.Usage);
    }
}
