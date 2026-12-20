using System.Diagnostics;
using System.Text.Json;

namespace DiagnosticCoverage;

public sealed record BuildEvidence(
    string SourceSha256, string? Analyzer, string? Profile, string? Subject, string? Role, string? Diagnostic,
    string? Applicability, string[] WarningsAndErrors)
{
    public static BuildEvidence For(Case item, Dictionary<string, string> files)
    {
        var hash = Data.Hash(string.Concat(files.OrderBy(p => p.Key, StringComparer.Ordinal).Select(p => p.Key + "\n" + Data.Hash(p.Value) + "\n")));
        return item.Analyzer
            ? new(hash, "ArchPrecept.Analyzers.Core 0.3.0", item.Query ? "framework" : "ddd",
                item.Subject, item.Role, item.Rule, "applicable", [])
            : new(hash, null, null, null, null, null, null, []);
    }

    public void Validate(Case item, Dictionary<string, string> files)
    {
        if (Data.Format(this) != Data.Format(For(item, files)))
            throw new InvalidDataException("Fixture or evidence changed. Recalibrate and review.");
    }
}

public static class Calibration
{
    // Build only the predefined synthetic projects. Never execute a submitted answer.
    public static async Task<BuildEvidence> Build(Case item, string directory, bool positiveControl = false)
    {
        var files = item.Sources(positiveControl);
        Data.Export(directory, files);
        File.WriteAllText(Path.Combine(directory, "global.json"), Data.Read("config", "global.json"));
        var start = new ProcessStartInfo("dotnet")
        {
            WorkingDirectory = directory,
            UseShellExecute = false,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true
        };
        foreach (var arg in new[] { "build", "Orders.csproj", "-t:Rebuild", "--disable-build-servers", "-v:q",
            "-p:ErrorLog=compiler.sarif%2cversion=2.1", "-p:NuGetAudit=false", "-p:ImportDirectoryBuildProps=false",
            "-p:ImportDirectoryBuildTargets=false", "-p:ImportDirectoryPackagesProps=false" })
            start.ArgumentList.Add(arg);
        if (Environment.GetEnvironmentVariable("AICF_EVAL_FEED") is { Length: > 0 } feed)
        {
            start.ArgumentList.Add("--source");
            start.ArgumentList.Add(Path.GetFullPath(feed));
        }
        using var child = Process.Start(start) ?? throw new IOException("Cannot start dotnet");
        var stdout = child.StandardOutput.ReadToEndAsync();
        var stderr = child.StandardError.ReadToEndAsync();
        using var timeout = new CancellationTokenSource(TimeSpan.FromMinutes(2));
        try { await child.WaitForExitAsync(timeout.Token); }
        catch (OperationCanceledException) { child.Kill(true); throw; }
        var log = await stdout + await stderr;
        var sarif = Path.Combine(directory, "compiler.sarif");
        if (!File.Exists(sarif)) throw new InvalidOperationException(log);
        using var assets = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(directory, "obj", "project.assets.json")));
        var packages = assets.RootElement.GetProperty("libraries").EnumerateObject()
            .Where(p => p.Name.StartsWith("ArchPrecept.", StringComparison.OrdinalIgnoreCase))
            .Select(p => p.Name).ToArray();
        if (item.Analyzer ? !packages.SequenceEqual(["ArchPrecept.Analyzers.Core/0.3.0"]) : packages.Length != 0)
            throw new InvalidDataException("Unexpected ArchPrecept package set");
        using var doc = JsonDocument.Parse(File.ReadAllBytes(sarif));
        var results = doc.RootElement.GetProperty("runs").EnumerateArray().Single().GetProperty("results").EnumerateArray().ToArray();
        var problems = results.Where(x => x.GetProperty("level").GetString() is "error" or "warning")
            .Select(x => x.GetProperty("ruleId").GetString()).ToArray();
        var scope = results.Where(x => x.GetProperty("ruleId").GetString() == "APDDD0002")
            .Select(x => x.GetProperty("properties").GetProperty("customProperties")).ToArray();
        var evidence = BuildEvidence.For(item, files);
        if (item.Analyzer)
        {
            var assembly = scope.Single(x => x.GetProperty("scopeKind").GetString() == "assembly");
            var target = scope.Single(x => x.GetProperty("scopeKind").GetString() == "type"
                && x.GetProperty("diagnosticId").GetString() == item.Rule
                && x.GetProperty("type").GetString() == item.Subject);
            if (assembly.GetProperty("status").GetString() != "configured"
                || assembly.GetProperty("profiles").GetString() != evidence.Profile
                || target.GetProperty("status").GetString() != "applicable"
                || target.GetProperty("role").GetString() != item.Role)
                throw new InvalidDataException("Unexpected ArchPrecept scope");
        }
        else if (results.Any(x => x.GetProperty("ruleId").GetString()!.StartsWith("APDDD", StringComparison.Ordinal)))
            throw new InvalidDataException("Unexpected analyzer in package-free control");

        if (positiveControl)
        {
            if (!problems.SequenceEqual([item.Rule]) || child.ExitCode != (item.Query ? 1 : 0))
                throw new InvalidDataException("Diagnostic positive control failed: " + log);
        }
        else if (child.ExitCode != 0 || problems.Length != 0) throw new InvalidDataException(log);
        return evidence with { WarningsAndErrors = problems.Select(p => p!).ToArray() };
    }

    public static async Task Capture(string output)
    {
        var scratch = Directory.CreateTempSubdirectory("diagnostic-");
        try
        {
            Dictionary<string, string> files = [];
            foreach (var id in Case.Ids)
            {
                var result = await Build(Case.Load(id), Path.Combine(scratch.FullName, id));
                files[id + ".json"] = Data.Format(result);
                Console.WriteLine($"{id}: {result.Diagnostic ?? "no package"} {result.Applicability}, no warnings/errors");
            }
            foreach (var id in new[] { "A02", "B02" })
            {
                var hit = await Build(Case.Load(id), Path.Combine(scratch.FullName, id + "-probe"), true);
                Console.WriteLine($"Control detected: {hit.WarningsAndErrors.Single()}");
            }
            Data.Export(output, files);
        }
        finally { scratch.Delete(true); }
    }
}
