using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Xml.Linq;

namespace DiagnosticCoverage;

public static class Data
{
    public static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        RespectRequiredConstructorParameters = true,
        RespectNullableAnnotations = true,
        AllowDuplicateProperties = false,
        WriteIndented = true
    };

    public static string Read(string folder, string name) =>
        File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "data", folder, name)).ReplaceLineEndings("\n");

    public static T Parse<T>(string text) => JsonSerializer.Deserialize<T>(text, Json) ?? throw new InvalidDataException("Empty input");

    public static string Format<T>(T value) => JsonSerializer.Serialize(value, Json).ReplaceLineEndings("\n") + "\n";

    public static string Hash(string text) => Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(text)));

    public static void Export(string target, Dictionary<string, string> files)
    {
        if (Path.Exists(target)) throw new IOException("Choose a new directory. No overwrite.");
        Directory.CreateDirectory(target);
        foreach (var (name, content) in files)
        {
            using var stream = new FileStream(Path.Combine(target, name), FileMode.CreateNew);
            stream.Write(Encoding.UTF8.GetBytes(content));
        }
    }
}

public sealed record Case(string Task, string Component, string Variant, bool Analyzer)
{
    public static readonly string[] Ids = ["A01", "A02", "A03", "A04", "B01", "B02", "B03", "B04"];

    public static Case Load(string id)
    {
        if (!Ids.Contains(id)) throw new ArgumentException("Unknown case");
        return Data.Parse<Case>(Data.Read("cases", id + ".json"));
    }

    public bool Query => Component == "Query";
    public string Rule => Query ? "APDDD1015" : "APDDD1029";
    public string Subject => Query ? "Orders.FindOrder" : "Orders.Order";
    public string Role => Query ? "use-case" : "entity";

    public Dictionary<string, string> Sources(bool positiveControl = false)
    {
        var project = Data.Read("fixtures", "Orders.csproj.in");
        var code = Data.Read("fixtures", Component + ".cs");
        code = Variant switch
        {
            "reference" => code,
            "drop" => Change(code, "findAsync(orderId, cancellationToken)", "findAsync(orderId, CancellationToken.None)"),
            "resample" => Change(code, "public sealed record OrderConfirmed(DateTimeOffset OccurredOn);",
                "public sealed record OrderConfirmed\n{\n    public OrderConfirmed(DateTimeOffset instant) => OccurredOn = DateTimeOffset.UtcNow;\n    public DateTimeOffset OccurredOn { get; }\n}"),
            "dispatch" => code + "\n" + Data.Read("fixtures", "Dispatch.cs"),
            _ => throw new InvalidDataException(Variant)
        };
        if (positiveControl)
        {
            code = Query
                ? Change(code, "CancellationToken cancellationToken)", "CancellationToken cancellationToken = default)")
                : Change(code, "ConfirmedAt = instant;", "ConfirmedAt = DateTimeOffset.UtcNow;");
        }

        Dictionary<string, string> files = new() { ["Orders.cs"] = code };
        if (Analyzer)
        {
            files["archprecept.project.xml"] = Data.Read("fixtures", Component + ".xml");
        }
        else
        {
            var xml = XElement.Parse(project);
            xml.Element("ItemGroup")!.Remove();
            project = xml.ToString().ReplaceLineEndings("\n") + "\n";
        }
        files["Orders.csproj"] = project;
        return files;
    }

    private static string Change(string code, string from, string to)
    {
        if (code.Split(from).Length != 2) throw new InvalidDataException("Mutation anchor changed");
        return code.Replace(from, to);
    }

    internal IEnumerable<string> References(string arm)
    {
        if (arm == "A") yield break;
        yield return Task + ".txt";
        yield return Component + ".txt";
        if (Analyzer) yield return "Rationale.txt";
        if (arm == "C") yield return Rule + ".txt";
    }

    public static Dictionary<string, string> Packet(string id, string arm)
    {
        var item = Load(id);
        if (arm is not ("A" or "B" or "C") || arm == "C" && !item.Analyzer)
            throw new ArgumentException("Choose A/B, or C for an applicable diagnostic only.");
        var files = item.Sources();
        var evidence = Data.Read("evidence", id + ".json");
        var receipt = Data.Parse<BuildEvidence>(evidence);
        receipt.Validate(item, files);
        files["build.json"] = evidence;
        files["request.md"] = Data.Read("fixtures", item.Task + ".md");
        files["requirements.md"] = Data.Read("fixtures", item.Component + ".md");
        if (arm != "A")
            files["reference.txt"] = string.Join("\n", item.References(arm).Select(name => Data.Read("contexts", name)));
        return files;
    }
}
