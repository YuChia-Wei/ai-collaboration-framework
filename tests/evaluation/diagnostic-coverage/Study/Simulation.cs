using System.ComponentModel;
using System.Diagnostics;
using System.Text;

namespace DiagnosticCoverage;

internal static class Simulation
{
    public static Task<int> FromPreflight(string root, string digest, string destination)
    {
        var source = Preflight.Verify(root, digest);
        if (source.LocalStatus != "checked" || source.Agent is not ("agy" or "claude"))
            throw new InvalidDataException("Expected a verified, locally checked agy or claude receipt.");
        var relative = Path.GetRelativePath(root, destination);
        if (!Path.IsPathRooted(relative) && !relative.StartsWith(".." + Path.DirectorySeparatorChar, StringComparison.Ordinal))
            throw new InvalidDataException("Never write inside the original preflight.");
        return Run(source.CaseId, source.Arm, source.Agent, destination, source);
    }

    public static async Task<int> Run(string id, string arm, string agent, string destination, RunEvidence? source = null)
    {
        var started = DateTimeOffset.UtcNow;
        var clock = Stopwatch.StartNew();
        var options = SimulatedCli.Options(agent);
        var packet = Case.Packet(id, arm);
        var layout = new LocalEnvironment(destination, agent);
        if (layout.AncestorSignals().Length != 0) throw new InvalidDataException("Use a neutral directory outside source projects.");
        layout.Reserve();
        Data.Export(layout.Work, packet);
        layout.CreateProfile();
        var profile = layout.VerifyProfile();
        PacketCheck.Verify(id, arm, layout.Work);

        string[] promptFiles = ["request.md", "requirements.md", "reference.txt"];
        var parts = promptFiles.Where(packet.ContainsKey).ToArray();
        var prompt = string.Join("\n", parts.Select(file => $"## {file}\n{packet[file]}"));
        var input = SimulatedCli.Input(agent, prompt);
        var references = Case.Load(id).References(arm).Select(file => new
        {
            File = file,
            Content = ContentProof.Of(Data.Read("contexts", file))
        }).ToArray();

        var app = Path.Combine(AppContext.BaseDirectory, OperatingSystem.IsWindows() ? "Study.exe" : "Study");
        var start = layout.ProcessFor(app);
        // A user-local runtime may have no system registration. Reuse only the running runtime's root.
        var runtime = System.Runtime.InteropServices.RuntimeEnvironment.GetRuntimeDirectory();
        start.Environment["DOTNET_ROOT"] = Path.GetFullPath("../../..", runtime);
        start.StandardInputEncoding = start.StandardOutputEncoding = start.StandardErrorEncoding = new UTF8Encoding(false, true);
        start.ArgumentList.Add("__fixture");
        start.ArgumentList.Add(agent);
        foreach (var option in options) start.ArgumentList.Add(option);

        if (layout.AncestorSignals().Length != 0) throw new InvalidDataException("Ancestor context changed.");
        var preparedMs = clock.ElapsedMilliseconds;
        var observed = await Execute(start, input);
        var finishedMs = clock.ElapsedMilliseconds;
        var trace = new AgentTrace(agent, layout.Work, packet);
        trace.Collect(observed.Stdout, observed.Stderr, Data.Hash(prompt));
        var issues = new List<string>(trace.Issues);
        if (observed.Failure != null) issues.Add(observed.Failure);
        if (trace.Usage is not { Input: not null, Output: not null }) issues.Add("missing-usage");
        if (trace.ReportedMs == null) issues.Add("missing-duration");
        var loaded = trace.Tools.Where(call => call.VerifiedContent != null).Select(call => call.File);
        if (!packet.Keys.Except(parts).Order(StringComparer.Ordinal).SequenceEqual(loaded.Order(StringComparer.Ordinal))) issues.Add("unexpected-file-coverage");

        try
        {
            PacketCheck.Verify(id, arm, layout.Work);
            if (layout.VerifyProfile() != profile || layout.AncestorSignals().Length != 0) issues.Add("environment-changed");
        }
        catch (Exception error) when (error is IOException or InvalidDataException or UnauthorizedAccessException)
        {
            issues.Add("environment-changed");
        }

        var runId = Guid.NewGuid();
        var status = issues.Count == 0 ? "completed" : "incomplete";
        var receipt = Data.Format(new
        {
            Schema = 1,
            Mode = "simulation",
            ModelCalled = false,
            EligibleForComparison = false,
            Isolation = "unknown",
            ProviderRequestVerified = (bool?)null,
            RunId = runId,
            Started = started,
            CaseId = id,
            Arm = arm,
            Agent = agent,
            SourcePreflight = source == null ? null : new { source.RunId, EvidenceSha256 = source.Digest(), LocalCliVersion = source.Cli?.Version },
            PacketSha256 = Preflight.PacketDigest(packet),
            Execution = new
            {
                Participant = "study-fixture",
                AssemblySha256 = CliProbe.Fingerprint(typeof(Simulation).Assembly.Location),
                Options = options,
                observed.ExitCode,
                PreparationMs = preparedMs,
                ProcessMs = finishedMs - preparedMs,
                ElapsedMs = clock.ElapsedMilliseconds
            },
            Prompt = new
            {
                Content = ContentProof.Of(prompt),
                Files = parts.Select(file => new { File = file, Content = ContentProof.Of(packet[file]) }),
                References = references,
                trace.StdinConfirmed
            },
            Trace = trace,
            Status = status,
            Issues = issues
        });
        using (var stream = new FileStream(Path.Combine(layout.Root, "observation.json"), FileMode.CreateNew))
            stream.Write(Encoding.UTF8.GetBytes(receipt));
        Console.Write(Data.Format(new
        {
            Mode = "simulation",
            RunId = runId,
            CaseId = id,
            Arm = arm,
            Agent = agent,
            Status = status,
            Issues = issues,
            ObservationSha256 = Data.Hash(receipt)
        }));
        return issues.Count == 0 ? 0 : 2;
    }

    private sealed record Output(int? ExitCode, string Stdout, string Stderr, string? Failure);

    private static async Task<Output> Execute(ProcessStartInfo start, string input)
    {
        using var process = new Process { StartInfo = start };
        try { process.Start(); }
        catch (Exception error) when (error is Win32Exception or IOException or UnauthorizedAccessException)
        {
            return new(null, "", "", "start-failed");
        }

        using var limit = new CancellationTokenSource(TimeSpan.FromSeconds(15));
        try
        {
            var stdout = CliProbe.Read(process.StandardOutput, limit.Token);
            var stderr = CliProbe.Read(process.StandardError, limit.Token);
            await process.StandardInput.WriteLineAsync(input.AsMemory(), limit.Token);
            process.StandardInput.Close();
            await process.WaitForExitAsync(limit.Token);
            var output = await stdout;
            var errors = await stderr;
            var failure = output == null || errors == null ? "output-limit" : process.ExitCode != 0 ? "command-failed" : null;
            return new(process.ExitCode, output ?? "", errors ?? "", failure);
        }
        catch (Exception error) when (error is OperationCanceledException or IOException or DecoderFallbackException)
        {
            if (!process.HasExited) process.Kill(entireProcessTree: true);
            await process.WaitForExitAsync();
            return new(null, "", "", error is OperationCanceledException ? "timeout" : "stream-error");
        }
    }
}
