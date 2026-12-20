using System.Text;
using System.Text.Json;

namespace DiagnosticCoverage;

internal sealed record ContentProof(int Bytes, string Sha256)
{
    public static ContentProof Of(string text) => new(Encoding.UTF8.GetByteCount(text), Data.Hash(text));
}

internal sealed record Tokens(long? Input, long? Output, long? CacheRead, long? CacheCreation, long? Thinking, long? Total);
internal sealed record ToolCall(int Started, int? Finished, string Tool, string? File, string Outcome,
    decimal? ReportedMs = null, ContentProof? VerifiedContent = null);

// A bounded single-turn stream. Keep raw messages, session IDs, paths and tool arguments in memory only.
internal sealed class AgentTrace(string agent, string work, Dictionary<string, string> packet)
{
    private string? session;
    private bool terminal;
    private readonly Dictionary<string, int> calls = new(StringComparer.Ordinal);
    private readonly HashSet<string> issues = new(StringComparer.Ordinal);
    public int EventCount { get; private set; }
    public int? OfferedTools { get; private set; }
    public List<ToolCall> Tools { get; } = [];
    public ContentProof? Response { get; private set; }
    public Tokens? Usage { get; private set; }
    public decimal? ReportedMs { get; private set; }
    public decimal? ReportedApiMs { get; private set; }
    public decimal? EstimatedUsd { get; private set; }
    public long? Turns { get; private set; }
    [System.Text.Json.Serialization.JsonIgnore]
    public bool StdinConfirmed { get; private set; }
    [System.Text.Json.Serialization.JsonIgnore]
    public string[] Issues => issues.Order(StringComparer.Ordinal).ToArray();

    public void Collect(string stdout, string stderr, string promptHash)
    {
        foreach (var line in stderr.Split(['\r', '\n'], StringSplitOptions.RemoveEmptyEntries))
        {
            if (!StdinConfirmed && line == "fixture-stdin-sha256=" + promptHash) StdinConfirmed = true;
            else if (line.Contains("denied", StringComparison.OrdinalIgnoreCase)
                || line.Contains("permission", StringComparison.OrdinalIgnoreCase)) issues.Add("permission-signal");
            else issues.Add("unexpected-stderr");
        }
        if (!StdinConfirmed) issues.Add("stdin-unconfirmed");

        try
        {
            using var reader = new StringReader(stdout);
            while (reader.ReadLine() is { } row)
            {
                if (terminal || ++EventCount > 1024) throw new InvalidDataException();
                using var json = JsonDocument.Parse(row, new() { AllowDuplicateProperties = false, MaxDepth = 32 });
                if (agent == "agy") Antigravity(json.RootElement);
                else if (agent == "claude") Claude(json.RootElement);
                else throw new InvalidDataException();
            }
        }
        catch (Exception error) when (error is JsonException or InvalidDataException or InvalidOperationException
            or KeyNotFoundException or FormatException or OverflowException or ArgumentException)
        {
            issues.Add("invalid-stream");
        }
        if (session == null || !terminal) issues.Add("incomplete-stream");
        if (Tools.Any(t => t.Finished == null)) issues.Add("unfinished-tool");
    }

    private void CheckSession(string? id, bool init, JsonElement config = default)
    {
        if (string.IsNullOrEmpty(id) || init != (EventCount == 1) || (!init && id != session))
            throw new InvalidDataException();
        if (!init) return;
        session = id;
        OfferedTools = config.GetProperty("tools").GetArrayLength();
    }

    private void Antigravity(JsonElement row)
    {
        var kind = Text(row, "event");
        var body = row.GetProperty(kind);
        CheckSession(Text(kind == "init" ? row : body, "conversation_id"), kind == "init", body);
        switch (kind)
        {
            case "init": return;
            case "step_update":
                var state = Text(body, "state");
                if (state is not ("ACTIVE" or "DONE")) throw new InvalidDataException();
                var step = Text(body, "step_type");
                if (step is "user_input" or "agent_response" or "checkpoint") return;
                if (step != "tool" || body.TryGetProperty("subagent_info", out _)) throw new InvalidDataException();
                var key = body.GetProperty("step_index").GetInt32();
                if (key < 0) throw new InvalidDataException();
                var id = key.ToString(System.Globalization.CultureInfo.InvariantCulture);
                var name = Text(body, "tool_name");
                if (!calls.ContainsKey(id)) Start(id, name, null);
                if (Tools[calls[id]].Finished != null || name != "view_file") throw new InvalidDataException();
                if (state == "ACTIVE") return;
                var info = body.GetProperty("tool_info");
                if (Text(info, "name") != name) throw new InvalidDataException();
                var path = Text(info.GetProperty("parameters"), "AbsolutePath");
                Finish(id, KnownFile(path), info.TryGetProperty("error", out var error) && error.ValueKind != JsonValueKind.Null,
                    OptionalText(info, "output"), Amount(body, "duration_seconds") * 1000);
                return;
            case "result":
                Complete(body, Text(body, "status") == "SUCCESS", "response");
                return;
            default: throw new InvalidDataException();
        }
    }

    private void Claude(JsonElement row)
    {
        var kind = Text(row, "type");
        var init = kind == "system" && Text(row, "subtype") == "init";
        CheckSession(Text(row, "session_id"), init, row);
        if (init) return;
        if (row.TryGetProperty("parent_tool_use_id", out var parent) && parent.ValueKind != JsonValueKind.Null)
            throw new InvalidDataException();
        switch (kind)
        {
            case "system" when Text(row, "subtype") == "permission_denied":
                issues.Add("permission-signal");
                return;
            case "assistant":
            case "user":
                foreach (var block in row.GetProperty("message").GetProperty("content").EnumerateArray())
                {
                    switch (Text(block, "type"))
                    {
                        case "tool_use" when kind == "assistant":
                            Start(Text(block, "id"), Text(block, "name"),
                                KnownFile(Text(block.GetProperty("input"), "file_path")));
                            break;
                        case "tool_result" when kind == "user":
                            var key = Text(block, "tool_use_id");
                            Finish(key, Tools[calls[key]].File, block.TryGetProperty("is_error", out var failed) && failed.GetBoolean(),
                                OptionalText(block, "content"), null);
                            break;
                        case "text" or "thinking" or "redacted_thinking" when kind == "assistant": break;
                        default: throw new InvalidDataException();
                    }
                }
                return;
            case "result":
                if (row.TryGetProperty("permission_denials", out var denied) && denied.GetArrayLength() > 0)
                    issues.Add("permission-signal");
                Complete(row, Text(row, "subtype") == "success" && !row.GetProperty("is_error").GetBoolean(), "result");
                return;
            default: throw new InvalidDataException();
        }
    }

    private string? KnownFile(string path) => packet.Keys.FirstOrDefault(file =>
        path == file || path == Path.Combine(work, file));

    private void Start(string id, string name, string? file)
    {
        if (string.IsNullOrEmpty(id) || !calls.TryAdd(id, Tools.Count)) throw new InvalidDataException();
        var expected = agent == "agy" ? "view_file" : "Read";
        if (name != expected) issues.Add("unexpected-tool");
        Tools.Add(new(EventCount, null, name == expected ? expected : "other", file, "pending"));
    }

    private void Finish(string id, string? file, bool failed, string? output, decimal? ms)
    {
        var index = calls[id];
        var call = Tools[index];
        if (call.Finished != null) throw new InvalidDataException();
        var exact = !failed && call.Tool != "other" && file != null && output == packet[file];
        if (!exact) issues.Add(failed ? "tool-failed" : "unverified-read");
        Tools[index] = call with
        {
            Finished = EventCount,
            File = file,
            Outcome = failed ? "failed" : exact ? "matched" : "unverified",
            ReportedMs = ms,
            VerifiedContent = exact ? ContentProof.Of(output!) : null
        };
    }

    // Only the terminal counters describe the whole run. Do not add partial messages or cache fields.
    private void Complete(JsonElement row, bool success, string answerKey)
    {
        if (!success) issues.Add("agent-error");
        else if (OptionalText(row, answerKey) is { } answer && !string.IsNullOrWhiteSpace(answer))
            Response = ContentProof.Of(answer);
        else issues.Add("empty-answer");

        Turns = Count(row, "num_turns");
        var agy = agent == "agy";
        ReportedMs = agy ? Amount(row, "duration_seconds") * 1000 : Amount(row, "duration_ms");
        ReportedApiMs = agy ? null : Amount(row, "duration_api_ms");
        EstimatedUsd = agy ? null : Amount(row, "total_cost_usd");
        if (row.TryGetProperty("usage", out var usage) && usage.ValueKind != JsonValueKind.Null)
            Usage = new(Count(usage, "input_tokens"), Count(usage, "output_tokens"),
                Count(usage, agy ? "cache_read_tokens" : "cache_read_input_tokens"),
                agy ? null : Count(usage, "cache_creation_input_tokens"),
                agy ? Count(usage, "thinking_tokens") : null, agy ? Count(usage, "total_tokens") : null);
        terminal = true;
    }

    private static string Text(JsonElement item, string key) => OptionalText(item, key) ?? throw new InvalidDataException();
    private static string? OptionalText(JsonElement item, string key) =>
        item.TryGetProperty(key, out var value) ? value.GetString() : null;

    private static decimal? Amount(JsonElement item, string key)
    {
        if (!item.TryGetProperty(key, out var value) || value.ValueKind == JsonValueKind.Null) return null;
        return value.TryGetDecimal(out var number) && number >= 0 ? number : throw new InvalidDataException();
    }

    private static long? Count(JsonElement item, string key)
    {
        if (!item.TryGetProperty(key, out var value) || value.ValueKind == JsonValueKind.Null) return null;
        return value.TryGetInt64(out var number) && number >= 0 ? number : throw new InvalidDataException();
    }
}
