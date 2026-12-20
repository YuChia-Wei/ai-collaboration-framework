using System.Security.Cryptography;
using System.Text;

namespace DiagnosticCoverage;

internal sealed record RunEvidence(
    int Schema, Guid RunId, string RootBinding, DateTimeOffset CollectedAt, string CaseId, string Arm, string Agent,
    string PacketSha256, string ProfileSha256, Dictionary<string, string> Controls,
    string[] AncestorSignals, CodexHomeCheck? WindowsHome, CliEvidence? Cli)
{
    public string[] Blockers => Reasons().ToArray();
    public string LocalStatus => Blockers.Length == 0 ? "checked" : "blocked";
    // Never promote a file check or a flag to evidence about the provider or an actual turn.
    public string Isolation => AncestorSignals.Length != 0 || Blockers.Contains("preview-context") ? "excluded" : "unknown";
    public string[] Unverified => ["account-memory", "managed-context", "actual-request", "session-history", "runtime-access"];

    private IEnumerable<string> Reasons()
    {
        if (AncestorSignals.Length > 0) yield return "ancestor-context";
        if (WindowsHome is { OpenError: not 0 }) yield return "codex-home-open";
        else if (WindowsHome is { DosError: not 0 })
            yield return WindowsHome.NtError == 0 ? "codex-home-dos-path-unavailable" : "codex-home-path-unavailable";
        if (Cli == null)
        {
            if (AncestorSignals.Length == 0) yield return "cli-unavailable";
            yield break;
        }
        foreach (var reason in Cli.Events.Where(e => e.Error != null).Select(e => e.Error!).Distinct())
            yield return reason;
        if (Cli.DisposableProfileWrites.Any(w => w != "other")) yield return "probe-created-context";
        if (Cli.Version == null) yield return "unknown-version";
        if (Cli.Missing.Length != 0) yield return "missing-options";
        if (Agent == "codex")
        {
            if (Cli.MemoriesDisabled != true) yield return "memory-setting-unconfirmed";
            if (Cli.Preview == null) yield return "preview-unavailable";
            if (Cli.Preview is { MemorySignal: true } or { InstructionSignal: true }) yield return "preview-context";
        }
    }

    public string Digest() => Data.Hash(Data.Format(this));

    public int Print()
    {
        Console.Write(Data.Format(new
        {
            RunId,
            CaseId,
            Arm,
            Agent,
            EvidenceSha256 = Digest(),
            LocalStatus,
            Blockers,
            AncestorSignals,
            WindowsHome,
            Cli,
            Isolation,
            Unverified
        }));
        return LocalStatus == "checked" ? 0 : 2;
    }
}

internal static class Preflight
{
    public static async Task<RunEvidence> Prepare(string id, string arm, string agent, string destination)
    {
        _ = CliProbe.Options(agent);
        var packet = Case.Packet(id, arm);
        var layout = new LocalEnvironment(destination, agent);
        layout.Reserve();
        Data.Export(layout.Work, packet);
        layout.CreateProfile();
        var before = layout.AncestorSignals();
        var home = agent == "codex" ? CodexHomeCheck.Inspect(layout.CodexHome) : null;
        CliEvidence? cli = null;
        if (before.Length == 0 && CliProbe.Locate(agent) is { } binary)
        {
            // Help and version commands can themselves write caches. Never reuse their home for the task.
            var sample = new LocalEnvironment(Path.Combine(layout.Root, "probe"), agent);
            sample.Reserve();
            try
            {
                Data.Export(sample.Work, packet);
                sample.CreateProfile();
                sample.VerifyProfile();
                if (sample.AncestorSignals().Length != 0) throw new IOException("Probe context changed.");
                cli = await CliProbe.Collect(agent, binary, sample);
                PacketCheck.Verify(id, arm, sample.Work);
            }
            finally { Directory.Delete(sample.Root, recursive: true); }
        }

        PacketCheck.Verify(id, arm, layout.Work);
        var runId = Guid.NewGuid();
        var receipt = new RunEvidence(1, runId, layout.Bind(runId), DateTimeOffset.UtcNow, id, arm, agent,
            PacketDigest(packet), layout.VerifyProfile(), layout.Controls(), before, home, cli);
        if (!before.SequenceEqual(layout.AncestorSignals())) throw new InvalidDataException("Ancestor context changed.");
        using (var stream = new FileStream(layout.Receipt, FileMode.CreateNew))
            stream.Write(Encoding.UTF8.GetBytes(Data.Format(receipt)));
        return Verify(layout.Root, receipt.Digest());
    }

    public static RunEvidence Verify(string root, string digest)
    {
        LocalEnvironment.RequireDirectory(root);
        var entries = new DirectoryInfo(root).EnumerateFileSystemInfos().ToArray();
        if (!entries.Select(e => e.Name).Order(StringComparer.Ordinal).SequenceEqual(["evidence.json", "profile", "work"])
            || entries.Any(e => e.Attributes.HasFlag(FileAttributes.ReparsePoint)))
            throw new InvalidDataException("Unexpected run contents or link.");
        var file = new FileInfo(Path.Combine(root, "evidence.json"));
        if (!file.Exists || file.Length > 64 * 1024) throw new InvalidDataException("Missing or oversized receipt.");
        var bytes = File.ReadAllBytes(file.FullName);
        if (Convert.ToHexStringLower(SHA256.HashData(bytes)) != digest)
            throw new InvalidDataException("Receipt does not match the controller digest.");
        var evidence = Data.Parse<RunEvidence>(Encoding.UTF8.GetString(bytes));
        if (evidence.Schema != 1 || evidence.RunId == Guid.Empty || evidence.Digest() != digest)
            throw new InvalidDataException("Unsupported receipt.");
        var layout = new LocalEnvironment(root, evidence.Agent);
        PacketCheck.Verify(evidence.CaseId, evidence.Arm, layout.Work);
        if (layout.Bind(evidence.RunId) != evidence.RootBinding
            || PacketDigest(Case.Packet(evidence.CaseId, evidence.Arm)) != evidence.PacketSha256
            || layout.VerifyProfile() != evidence.ProfileSha256
            || Data.Format(layout.Controls()) != Data.Format(evidence.Controls)
            || !layout.AncestorSignals().SequenceEqual(evidence.AncestorSignals)
            || evidence.WindowsHome != (evidence.Agent == "codex" ? CodexHomeCheck.Inspect(layout.CodexHome) : null))
            throw new InvalidDataException("Prepared environment changed.");
        if (evidence.AncestorSignals.Length == 0
            && CliProbe.Fingerprint(CliProbe.Locate(evidence.Agent)) != evidence.Cli?.ExecutableSha256)
            throw new InvalidDataException("CLI availability or binary changed.");
        return evidence;
    }

    internal static string PacketDigest(Dictionary<string, string> packet) =>
        Data.Hash(string.Concat(packet.OrderBy(p => p.Key, StringComparer.Ordinal)
            .Select(p => p.Key + "\n" + Data.Hash(p.Value) + "\n")));
}
