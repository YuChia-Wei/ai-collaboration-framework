using System.Text;
using System.Text.Json;

namespace DiagnosticCoverage;

// The only participant executable in phase 2 is this study's own apphost.
// The two wire formats exercise the same controller without an account or model.
internal static class SimulatedCli
{
    public static string[] Options(string agent) => agent switch
    {
        "agy" => ["--no-server", "--disable-slash-commands", "--input-format", "stream-json", "--output-format", "stream-json"],
        "claude" => ["--print", "--verbose", "--no-session-persistence", "--strict-mcp-config", "--tools", "Read",
            "--input-format", "stream-json", "--output-format", "stream-json"],
        _ => throw new ArgumentException("Simulation supports agy and claude only.")
    };

    public static string Input(string agent, string prompt) => agent == "agy"
        ? JsonSerializer.Serialize(new { @event = "user", message = new { content = prompt } })
        : JsonSerializer.Serialize(new { type = "user", message = new { role = "user", content = prompt } });

    public static int Run(string agent, string[] options)
    {
        if (!Options(agent).SequenceEqual(options)) return 1;
        Console.InputEncoding = Console.OutputEncoding = new UTF8Encoding(false);
        var line = Console.ReadLine();
        if (line == null || Console.ReadLine() != null) return 1;
        using var input = JsonDocument.Parse(line);
        var root = input.RootElement;
        if (root.GetProperty(agent == "agy" ? "event" : "type").GetString() != "user") return 1;
        var message = root.GetProperty("message");
        if (agent == "claude" && message.GetProperty("role").GetString() != "user") return 1;
        var prompt = message.GetProperty("content").GetString();
        if (string.IsNullOrEmpty(prompt)) return 1;
        // A simulator-only acknowledgement, separate from provider event formats.
        Console.Error.WriteLine("fixture-stdin-sha256=" + Data.Hash(prompt));
        var session = Guid.NewGuid().ToString("N");
        var files = new[] { "Orders.cs", "Orders.csproj", "archprecept.project.xml", "build.json" };
        if (agent == "agy")
        {
            Emit(new { @event = "init", conversation_id = session, init = new { tools = new[] { "view_file" }, permission_mode = "request-review" } });
            Emit(new { @event = "step_update", step_update = new { conversation_id = session, step_index = 0, step_type = "user_input", state = "DONE" } });
        }
        else
            Emit(new { type = "system", subtype = "init", session_id = session, tools = new[] { "Read" } });

        int step = 0;
        foreach (var name in files)
        {
            if (name == "archprecept.project.xml" && !File.Exists(name)) continue;
            var file = new FileInfo(name);
            if (!file.Exists || file.Attributes.HasFlag(FileAttributes.ReparsePoint) || file.Length > 65536) return 1;
            var content = File.ReadAllText(name);
            var path = file.FullName;
            step++;
            if (agent == "agy")
            {
                Emit(new
                {
                    @event = "step_update",
                    step_update = new { conversation_id = session, step_index = step, step_type = "tool", state = "ACTIVE", tool_name = "view_file" }
                });
                Emit(new
                {
                    @event = "step_update",
                    step_update = new
                    {
                        conversation_id = session,
                        step_index = step,
                        step_type = "tool",
                        state = "DONE",
                        tool_name = "view_file",
                        duration_seconds = 0.015,
                        tool_info = new { name = "view_file", parameters = new { AbsolutePath = path }, output = content }
                    }
                });
            }
            else
            {
                var id = $"call-{step}";
                var call = new { type = "tool_use", id, name = "Read", input = new { file_path = path } };
                var result = new { type = "tool_result", tool_use_id = id, content, is_error = false };
                Emit(new { type = "assistant", session_id = session, message = new { role = "assistant", content = new[] { call } } });
                Emit(new { type = "user", session_id = session, message = new { role = "user", content = new[] { result } } });
            }
        }

        const string answer = "Synthetic response for transport validation only.";
        if (agent == "agy")
        {
            Emit(new
            {
                @event = "step_update",
                step_update = new
                {
                    conversation_id = session,
                    step_index = step + 1,
                    step_type = "agent_response",
                    state = "DONE",
                    text_delta = answer,
                    usage = new { input_tokens = 80, output_tokens = 12 }
                }
            });
            Emit(new
            {
                @event = "result",
                result = new
                {
                    conversation_id = session,
                    status = "SUCCESS",
                    response = answer,
                    duration_seconds = 1.25,
                    num_turns = 1,
                    usage = new { input_tokens = 120, output_tokens = 16, thinking_tokens = 5, cache_read_tokens = 32, total_tokens = 136 }
                }
            });
        }
        else
        {
            Emit(new
            {
                type = "assistant",
                session_id = session,
                message = new { role = "assistant", content = new[] { new { type = "text", text = answer } }, usage = new { output_tokens = 12 } }
            });
            Emit(new
            {
                type = "result",
                session_id = session,
                subtype = "success",
                is_error = false,
                result = answer,
                duration_ms = 1450,
                duration_api_ms = 980,
                num_turns = 1,
                total_cost_usd = 0.0012m,
                permission_denials = Array.Empty<object>(),
                usage = new { input_tokens = 90, output_tokens = 18, cache_read_input_tokens = 24, cache_creation_input_tokens = 8 }
            });
        }
        return 0;
    }

    private static void Emit(object item) => Console.WriteLine(JsonSerializer.Serialize(item));
}
