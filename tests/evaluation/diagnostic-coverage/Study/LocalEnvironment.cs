using System.Diagnostics;

namespace DiagnosticCoverage;

// One use only. Keep every controller file outside the participant's work directory.
internal sealed class LocalEnvironment(string root, string agent)
{
    public string Root { get; } = Path.TrimEndingDirectorySeparator(Path.GetFullPath(root));
    public string Work => Path.Combine(Root, "work");
    public string Profile => Path.Combine(Root, "profile");
    public string CodexHome => Path.Combine(Profile, "home", ".codex");
    public string Receipt => Path.Combine(Root, "evidence.json");

    private const string CodexSettings = """
        [features]
        memories = false

        [memories]
        use_memories = false
        generate_memories = false
        """;

    private static readonly Dictionary<string, string> Locations = new()
    {
        ["HOME"] = "home",
        ["USERPROFILE"] = "home",
        ["XDG_CONFIG_HOME"] = "config",
        ["XDG_CACHE_HOME"] = "cache",
        ["XDG_DATA_HOME"] = "data",
        ["XDG_STATE_HOME"] = "state",
        ["APPDATA"] = "roaming",
        ["LOCALAPPDATA"] = "local",
        ["TMP"] = "tmp",
        ["TEMP"] = "tmp",
        ["TMPDIR"] = "tmp"
    };

    private Dictionary<string, string> ProfileLocations()
    {
        var dirs = new Dictionary<string, string>(Locations);
        switch (agent)
        {
            case "codex": dirs["CODEX_HOME"] = "home/.codex"; break;
            case "claude": dirs["CLAUDE_CONFIG_DIR"] = "home/.claude"; break;
            case "pi":
                dirs["PI_CODING_AGENT_DIR"] = "home/.pi/agent";
                dirs["PI_CODING_AGENT_SESSION_DIR"] = "sessions";
                break;
            case "agy": break;
            default: throw new ArgumentException("Choose codex, agy, claude or pi.");
        }
        return dirs;
    }

    // Only relative locations and fixed non-secret switches can enter the receipt.
    public Dictionary<string, string> Controls()
    {
        var settings = ProfileLocations();
        if (agent == "claude")
        {
            settings["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1";
            settings["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] = "1";
            settings["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"] = "1";
            settings["DISABLE_AUTOUPDATER"] = "1";
        }
        return settings;
    }

    public static void RequireDirectory(string path)
    {
        for (var dir = new DirectoryInfo(path); dir != null; dir = dir.Parent)
        {
            if (!dir.Exists || dir.Attributes.HasFlag(FileAttributes.ReparsePoint))
                throw new IOException("Use an accessible, existing directory without linked ancestors.");
        }
    }

    public void Reserve()
    {
        var parent = Path.GetDirectoryName(Root) ?? throw new IOException("Choose a fresh child directory.");
        RequireDirectory(parent);
        if (Path.Exists(Root)) throw new IOException("Choose a new directory. No overwrite.");
        // An exclusive rename prevents a concurrent preparer from reusing our run.
        var temporary = Path.Combine(parent, ".new-" + Guid.NewGuid().ToString("N"));
        if (OperatingSystem.IsWindows()) Directory.CreateDirectory(temporary);
        else Directory.CreateDirectory(temporary, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
        try { Directory.Move(temporary, Root); }
        catch { Directory.Delete(temporary); throw; }
    }

    public void CreateProfile()
    {
        foreach (var path in ProfileLocations().Values)
            Directory.CreateDirectory(Path.Combine(Profile, path));
        if (agent == "codex")
            File.WriteAllText(Path.Combine(CodexHome, "config.toml"), CodexSettings.ReplaceLineEndings("\n") + "\n");
    }

    // Bind the receipt to this particular staging directory without recording its absolute path.
    public string Bind(Guid runId) => Data.Hash(runId.ToString("N") + "\n" +
        (OperatingSystem.IsWindows() ? Root.ToUpperInvariant() : Root));

    public string VerifyProfile()
    {
        var expected = new HashSet<string>(StringComparer.Ordinal);
        foreach (var location in ProfileLocations().Values)
        {
            string? relative = location;
            while (!string.IsNullOrEmpty(relative))
            {
                expected.Add(relative);
                relative = Path.GetDirectoryName(relative)?.Replace(Path.DirectorySeparatorChar, '/');
            }
        }
        if (agent == "codex") expected.Add("home/.codex/config.toml");
        RequireDirectory(Profile);
        var identities = new List<string>();
        Inspect(new DirectoryInfo(Profile));
        if (expected.Count != 0) throw new InvalidDataException("Missing profile entry.");
        return Data.Hash(string.Join('\n', identities.Order(StringComparer.Ordinal)));

        void Inspect(DirectoryInfo folder)
        {
            foreach (var child in folder.EnumerateFileSystemInfos())
            {
                var relative = Path.GetRelativePath(Profile, child.FullName).Replace(Path.DirectorySeparatorChar, '/');
                if (!expected.Remove(relative) || child.Attributes.HasFlag(FileAttributes.ReparsePoint))
                    throw new InvalidDataException("Unexpected profile data or link.");
                if (child is DirectoryInfo dir && relative != "home/.codex/config.toml")
                {
                    identities.Add(relative + "/");
                    Inspect(dir);
                }
                else if (child is FileInfo file && relative == "home/.codex/config.toml"
                    && file.Length < 1024 && File.ReadAllBytes(file.FullName).AsSpan().SequenceEqual(
                        System.Text.Encoding.UTF8.GetBytes(CodexSettings.ReplaceLineEndings("\n") + "\n")))
                    identities.Add(relative + " " + Data.Hash(CodexSettings.ReplaceLineEndings("\n") + "\n"));
                else throw new InvalidDataException("Unexpected profile file or directory.");
            }
        }
    }

    public ProcessStartInfo ProcessFor(string executable)
    {
        var start = new ProcessStartInfo(executable)
        {
            WorkingDirectory = Work,
            UseShellExecute = false,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true
        };
        start.Environment.Clear();
        if (OperatingSystem.IsWindows())
        {
            foreach (var key in new[] { "SystemRoot", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT", "ProgramFiles", "ProgramData", "OS" })
                if (Environment.GetEnvironmentVariable(key) is { } value) start.Environment[key] = value;
        }
        var tools = Path.GetDirectoryName(executable)!;
        start.Environment["PATH"] = OperatingSystem.IsWindows() ? tools + ";" + Environment.SystemDirectory : tools + ":/usr/bin:/bin";
        start.Environment["NO_COLOR"] = "1";
        var paths = ProfileLocations();
        foreach (var (name, value) in Controls())
            start.Environment[name] = paths.ContainsKey(name) ? Path.GetFullPath(value, Profile) : value;
        return start;
    }

    // A help command can create state. Report file names by category only in its disposable profile.
    public string[] ProbeWrites()
    {
        var changes = new HashSet<string>(StringComparer.Ordinal);
        Scan(new DirectoryInfo(Profile));
        return changes.Order(StringComparer.Ordinal).ToArray();

        void Scan(DirectoryInfo directory)
        {
            foreach (var entry in directory.EnumerateFileSystemInfos())
            {
                if (entry.Attributes.HasFlag(FileAttributes.ReparsePoint)) { changes.Add("link"); continue; }
                if (entry is DirectoryInfo child) { Scan(child); continue; }
                var name = Path.GetRelativePath(Profile, entry.FullName).Replace(Path.DirectorySeparatorChar, '/').ToLowerInvariant();
                if (agent == "codex" && name == "home/.codex/config.toml") continue;
                if (name.Contains("memor", StringComparison.Ordinal)) changes.Add("memory");
                else if (name.Contains("session", StringComparison.Ordinal) || name.Contains("history", StringComparison.Ordinal)
                    || name.Contains("conversation", StringComparison.Ordinal)) changes.Add("history");
                else if (entry.Name.ToUpperInvariant() is "AGENTS.MD" or "CLAUDE.MD" or "GEMINI.MD") changes.Add("instructions");
                else changes.Add("other");
            }
        }
    }

    // Check a superset across providers, before the CLI can load any of them. Never open their contents.
    public string[] AncestorSignals()
    {
        string[] names = [".git", ".jj", "AGENTS.md", "AGENTS.override.md", "CLAUDE.md", "CLAUDE.local.md",
            "GEMINI.md", ".agents", ".agent", "_agents", "_agent", ".claude", ".codex", ".gemini", ".pi", ".mcp.json"];
        var signals = new List<string>();
        var level = 0;
        for (var dir = new DirectoryInfo(Root); dir != null; dir = dir.Parent, level++)
        {
            foreach (var name in names)
            {
                try { File.GetAttributes(Path.Combine(dir.FullName, name)); }
                catch (FileNotFoundException) { continue; }
                catch (DirectoryNotFoundException) { continue; }
                signals.Add($"{level}/{name}");
            }
        }
        return signals.ToArray();
    }
}
