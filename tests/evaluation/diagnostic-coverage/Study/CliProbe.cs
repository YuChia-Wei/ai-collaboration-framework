using System.ComponentModel;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace DiagnosticCoverage;

internal sealed record ProbeEvent(string Operation, int? ExitCode, string? Error);
internal sealed record PromptObservation(int Items, bool MemorySignal, bool InstructionSignal, string Sha256);

internal sealed record CliEvidence(string? ExecutableSha256, string? Version, string[] Supported,
    string[] Missing, ProbeEvent[] Events, string[] DisposableProfileWrites, bool? MemoriesDisabled, PromptObservation? Preview);

internal static class CliProbe
{
    // Fixed local commands only. Never pass an evaluation question to any of them.
    public static string[] Options(string agent) => agent switch
    {
        "codex" => ["--disable", "--ephemeral", "--json", "--no-subagents", "--skip-git-repo-check", "--ignore-user-config"],
        "agy" => ["--no-server", "--disable-slash-commands", "--settings", "--output-format", "--sandbox"],
        "claude" => ["--bare", "--safe-mode", "--no-session-persistence", "--tools", "--strict-mcp-config", "--output-format"],
        "pi" => ["--agent-dir", "--no-session", "--no-context-files", "--no-approve", "--no-extensions",
            "--no-skills", "--no-mcp", "--no-prompt-templates", "--no-tools"],
        _ => throw new ArgumentException("Choose codex, agy, claude or pi.")
    };

    // Do not use shell aliases, implicit current-directory lookup, or command wrappers.
    public static string? Locate(string agent)
    {
        _ = Options(agent);
        var name = OperatingSystem.IsWindows() ? agent + ".exe" : agent;
        foreach (var segment in (Environment.GetEnvironmentVariable("PATH") ?? "").Split(Path.PathSeparator))
        {
            var dir = segment.Trim('"');
            if (!Path.IsPathFullyQualified(dir)) continue;
            var file = Path.GetFullPath(Path.Combine(dir, name));
            if (File.Exists(file)) return file;
        }
        return null;
    }

    public static string? Fingerprint(string? executable)
    {
        if (executable == null) return null;
        using var stream = File.OpenRead(executable);
        return Convert.ToHexStringLower(SHA256.HashData(stream));
    }

    public static async Task<CliEvidence> Collect(string agent, string executable, LocalEnvironment environment)
    {
        var digest = Fingerprint(executable);
        var events = new List<ProbeEvent>();
        var versionText = await Run("version", "--version");
        var version = VersionFrom(agent, versionText);
        string help = "";
        bool? disabled = null;
        PromptObservation? preview = null;
        if (version != null)
        {
            help = agent switch
            {
                "codex" => await Run("exec-help", "exec", "--help"),
                "pi" => await Run("help", "--no-extensions", "--no-skills", "--no-context-files", "--no-approve", "--no-mcp", "--help"),
                _ => await Run("help", "--help")
            };
        }

        var options = Options(agent);
        var supported = options.Where(flag => Regex.IsMatch(help,
            @"(?m)^[ \t]*(?:-[a-zA-Z]+,[ \t]+)?" + Regex.Escape(flag) + @"(?=[\s=,]|$)")).ToArray();
        if (agent == "codex" && supported.Contains("--disable"))
        {
            var debug = await Run("debug-help", "debug", "--help");
            var features = await Run("features", "features", "list", "--disable", "memories");
            var state = Regex.Match(features, @"(?m)^[ \t]*memories[ \t]+[^\r\n]*?[ \t]+(true|false)[ \t]*\r?$");
            if (state.Success) disabled = state.Groups[1].Value == "false";
            if (disabled == true && Regex.IsMatch(debug, @"(?m)^[ \t]*prompt-input[ \t]"))
            {
                var input = await Run("preview", "debug", "prompt-input", "--disable", "memories");
                if (input.Length > 0) preview = ObserveInput(input);
            }
        }
        return new(digest, version, supported, options.Except(supported).ToArray(), events.ToArray(), environment.ProbeWrites(), disabled, preview);

        async Task<string> Run(string operation, params string[] args)
        {
            var start = environment.ProcessFor(executable);
            foreach (var arg in args) start.ArgumentList.Add(arg);
            using var process = new Process { StartInfo = start };
            try { process.Start(); }
            catch (Exception error) when (error is Win32Exception or IOException or UnauthorizedAccessException)
            {
                events.Add(new(operation, null, "start-failed"));
                return "";
            }
            process.StandardInput.Close();
            using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(15));
            try
            {
                var output = Read(process.StandardOutput, timeout.Token);
                var errors = Read(process.StandardError, timeout.Token);
                await process.WaitForExitAsync(timeout.Token);
                var stdout = await output;
                var stderr = await errors;
                string? failure = stdout == null || stderr == null ? "output-limit"
                    : stderr.Contains("failed to canonicalize CODEX_HOME", StringComparison.OrdinalIgnoreCase)
                        ? "codex-home-canonicalization"
                    : process.ExitCode != 0 ? "command-failed" : null;
                events.Add(new(operation, process.ExitCode, failure));
                if (process.ExitCode != 0 || stdout == null || stderr == null) return "";
                return string.IsNullOrWhiteSpace(stdout) ? stderr : stdout;
            }
            catch (OperationCanceledException)
            {
                if (!process.HasExited) process.Kill(entireProcessTree: true);
                await process.WaitForExitAsync();
                events.Add(new(operation, null, "timeout"));
                return "";
            }
        }
    }

    internal static async Task<string?> Read(StreamReader stream, CancellationToken token)
    {
        const int limit = 1024 * 1024;
        var result = new StringBuilder();
        var buffer = new char[4096];
        int length;
        while ((length = await stream.ReadAsync(buffer.AsMemory(), token)) != 0)
            if (result.Length <= limit) result.Append(buffer, 0, length);
        return result.Length <= limit ? result.ToString() : null;
    }

    private static string? VersionFrom(string agent, string text)
    {
        var prefix = agent switch { "codex" => "codex-cli ", "agy" => @"(?:agy )?", "pi" => @"(?:pi )?", _ => "" };
        var suffix = agent == "claude" ? @" \(Claude Code\)" : "";
        var found = Regex.Match(text, "(?m)^" + prefix + @"(\d{1,6}\.\d{1,6}\.\d{1,6}(?:[-+][\w.-]{1,48})?)" + suffix + @"\s*$");
        return found.Success ? found.Groups[1].Value : null;
    }

    private static IEnumerable<string> TextFields(JsonElement element)
    {
        switch (element.ValueKind)
        {
            case JsonValueKind.String:
                yield return element.GetString()!;
                break;
            case JsonValueKind.Object:
                foreach (var field in element.EnumerateObject())
                    foreach (var value in TextFields(field.Value)) yield return value;
                break;
            case JsonValueKind.Array:
                foreach (var item in element.EnumerateArray())
                    foreach (var value in TextFields(item)) yield return value;
                break;
        }
    }

    internal static PromptObservation? ObserveInput(string input)
    {
        try
        {
            using var document = JsonDocument.Parse(input);
            var messages = document.RootElement;
            if (messages.ValueKind != JsonValueKind.Array || messages.GetArrayLength() == 0) return null;
            var text = string.Join('\n', TextFields(messages));
            var memory = Regex.IsMatch(text, @"memory_summary|memory\.md|<memory>|memories_v2|memory_citation", RegexOptions.IgnoreCase);
            var instructions = Regex.IsMatch(text, @"<instructions>|AGENTS(?:\.override)?\.md instructions|<user_instructions>", RegexOptions.IgnoreCase);
            return new(messages.GetArrayLength(), memory, instructions, Data.Hash(input));
        }
        catch (JsonException) { return null; }
    }
}
