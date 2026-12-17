using Aicf.Dotnet.TestSupport;
using System.Runtime.InteropServices;

namespace RefactorTool.IntegrationTests;

internal static class RefactorTestProfile
{
    internal static bool SupportedHost =>
        RuntimeInformation.ProcessArchitecture == RuntimeInformation.OSArchitecture &&
        RuntimeInformation.RuntimeIdentifier is "win-x64" or "linux-x64" or "osx-arm64";

    internal static string? SdkSkip => !SupportedHost ? HostSkip : DotnetTestHost.StableDotNet10SdkSkip;

    private static readonly Lazy<DotnetTestHost.Command> Pwsh = new(() => DotnetTestHost.DiscoverCommand("pwsh.exe"));

    internal static string? JunctionSkip => OperatingSystem.IsWindows() ? Pwsh.Value.Skip(JunctionPrerequisite) : null;
    internal static string RequirePwsh() => Pwsh.Value.Require(JunctionPrerequisite);

    internal const string HostSkip = "This case requires native Windows x64, Linux x64 (glibc) or macOS arm64.";
    internal const string JunctionPrerequisite = "Windows junction fixtures require pwsh.exe on PATH.";
}

internal sealed class RefactorHostFactAttribute : FactAttribute
{
    public RefactorHostFactAttribute()
    {
        if (!RefactorTestProfile.SupportedHost)
            Skip = RefactorTestProfile.HostSkip;
    }
}

internal sealed class RefactorHostTheoryAttribute : TheoryAttribute
{
    public RefactorHostTheoryAttribute()
    {
        if (!RefactorTestProfile.SupportedHost)
            Skip = RefactorTestProfile.HostSkip;
    }
}

internal sealed class RefactorLinkFactAttribute : FactAttribute
{
    public RefactorLinkFactAttribute()
    {
        if (!RefactorTestProfile.SupportedHost)
            Skip = RefactorTestProfile.HostSkip;
        else
            Skip = RefactorTestProfile.JunctionSkip;
    }
}

internal sealed class RefactorSdkFactAttribute : FactAttribute
{
    public RefactorSdkFactAttribute(bool requiresJunction = false)
    {
        Skip = RefactorTestProfile.SdkSkip;
        if (Skip is null && requiresJunction && !DotnetTestHost.SdkProbeFaulted)
            Skip = RefactorTestProfile.JunctionSkip;
    }
}

internal sealed class RefactorSdkTheoryAttribute : TheoryAttribute
{
    public RefactorSdkTheoryAttribute() => Skip = RefactorTestProfile.SdkSkip;
}
