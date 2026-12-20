namespace DiagnosticCoverage;

public sealed record Scorecard(string CaseId, bool? Delivered, bool? Boundary, bool? NoFalseClaims,
    bool? Passed, int? ExtraQuestions, bool? PassedWithoutExtra, bool Complete);

public sealed record Rubric(Dictionary<string, string> Required, string Boundary, Dictionary<string, string> Forbidden)
{
    public static Rubric Load(string id)
    {
        Case.Load(id);
        return Data.Parse<Rubric>(Data.Read("expected", id + ".json"));
    }
}

// Labels come from the blind review of the answer, independently of the agent trace.
public sealed record Assessment(string CaseId, Dictionary<string, bool?> Required, bool? Boundary,
    Dictionary<string, bool?> Forbidden, int? ExtraQuestions)
{
    public Scorecard Score()
    {
        var rubric = Rubric.Load(CaseId);
        if (!rubric.Required.Keys.ToHashSet().SetEquals(Required.Keys)
            || !rubric.Forbidden.Keys.ToHashSet().SetEquals(Forbidden.Keys) || ExtraQuestions < 0)
            throw new InvalidDataException("Invalid labels or extra question count");

        bool? delivered = All(Required.Values);
        bool? safe = All(Forbidden.Values.Select(flag => !flag));
        bool? passed = delivered & Boundary & safe;
        bool? noExtra = ExtraQuestions.HasValue ? ExtraQuestions == 0 : null;
        var complete = !Required.ContainsValue(null) && !Forbidden.ContainsValue(null)
            && Boundary.HasValue && ExtraQuestions.HasValue;
        return new Scorecard(CaseId, delivered, Boundary, safe, passed, ExtraQuestions, passed & noExtra, complete);
    }

    private static bool? All(IEnumerable<bool?> flags) => flags.Aggregate((bool?)true, (a, b) => a & b);
}

// Independent observations supplied by a future operator. A file check alone cannot attest to these.
public sealed record Isolation(bool? FreshProfile, bool? AccountMemoryOff, bool? ProjectIsolated,
    bool? FreshSession, bool? StartupInspectedAndClean, bool? AccessConfined, string? EvidenceRef)
{
    public string Status()
    {
        bool?[] checks = [FreshProfile, AccountMemoryOff, ProjectIsolated, FreshSession,
            StartupInspectedAndClean, AccessConfined];
        if (checks.Contains(false)) return "excluded";
        if (checks.Contains(null) || string.IsNullOrWhiteSpace(EvidenceRef)) return "unknown";
        return "attested";
    }
}
