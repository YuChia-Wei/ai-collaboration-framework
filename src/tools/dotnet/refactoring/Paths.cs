using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;
using Microsoft.Win32.SafeHandles;

namespace RefactorTool;

internal static class Paths
{
    public static StringComparer Comparer => OperatingSystem.IsWindows() ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal;
    public static bool PortableName(string name) =>
        !name.Any(c => c < ' ' || @"<>:""/\|?*".Contains(c)) && name.TrimEnd(' ', '.') == name &&
        !System.Text.RegularExpressions.Regex.IsMatch(name.Split('.')[0], @"^(CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9¹²³]|LPT[1-9¹²³])$",
            System.Text.RegularExpressions.RegexOptions.IgnoreCase | System.Text.RegularExpressions.RegexOptions.CultureInvariant);

    public static bool IsWithin(string path, string directory, bool includeAliases = false)
    {
        // GetRelativePath folds case on macOS, including on case-sensitive volumes.
        // Require exact spelling for source admission. For excluded plan locations
        // also reject case and Unicode variants on case-insensitive Mac volumes.
        var parent = Path.TrimEndingDirectorySeparator(Path.GetFullPath(directory));
        var candidate = Path.GetFullPath(path);
        if (includeAliases && OperatingSystem.IsMacOS())
        {
            parent = parent.Normalize();
            candidate = candidate.Normalize();
        }
        var comparison = OperatingSystem.IsWindows() || (includeAliases && OperatingSystem.IsMacOS())
            ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal;
        var prefix = Path.EndsInDirectorySeparator(parent) ? parent : parent + Path.DirectorySeparatorChar;
        return candidate.Equals(parent, comparison) || candidate.StartsWith(prefix, comparison);
    }

    public static void RegularFile(string path)
    {
        Data.Require(File.Exists(path), "missing_file", $"Required file is missing: {path}");
        if (!OperatingSystem.IsWindows()) UnixFile.RequireRegular(path);
        var reparse = FirstReparsePoint(path);
        Data.Require(reparse is null, "linked_path", $"Symbolic/reparse paths are unsupported: {reparse}");
    }
    public static string? FirstReparsePoint(string path)
    {
        for (FileSystemInfo? entry = new FileInfo(path); entry is not null; entry = entry is FileInfo file ? file.Directory : ((DirectoryInfo)entry).Parent)
            if ((entry.Attributes & FileAttributes.ReparsePoint) != 0) return entry.FullName;
        return null;
    }
    public static void RegularDirectory(string path)
    {
        Data.Require(Directory.Exists(path), "missing_directory", $"Plan directory must already exist: {path}");
        for (var directory = new DirectoryInfo(path); directory is not null; directory = directory.Parent)
            Data.Require((directory.Attributes & FileAttributes.ReparsePoint) == 0, "linked_path", $"Symbolic/reparse paths are unsupported: {directory.FullName}");
    }

    public static void AbsentFile(string path)
    {
        RegularDirectory(Path.GetDirectoryName(path)!);
        // GetAttributes also detects a directory or dangling reparse entry.
        try { _ = File.GetAttributes(path); }
        catch (FileNotFoundException) { return; }
        catch (DirectoryNotFoundException) { throw new RefactorFailure("missing_directory", $"Output parent disappeared: {path}"); }
        throw new RefactorFailure("output_exists", $"New file path already exists: {path}");
    }

    public static void VerifyWriteTarget(FileStream stream, string path)
    {
        RegularFile(path);
        if (OperatingSystem.IsWindows())
        {
            if (!GetFileInformationByHandle(stream.SafeFileHandle, out var info))
                throw new IOException($"Cannot identify open file: {path}", new Win32Exception(Marshal.GetLastWin32Error()));
            Data.Require(info.Links == 1, "unwritable_source", $"Refusing to write a multiply linked file: {path}");
        }
        else UnixFile.Verify(stream, path, writing: true);
    }

    [StructLayout(LayoutKind.Explicit, Size = 52)]
    private struct ByHandleFileInformation
    {
        [FieldOffset(40)] public uint Links;
    }

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool GetFileInformationByHandle(SafeFileHandle handle, out ByHandleFileInformation info);

    public static string CanonicalFile(FileStream stream)
    {
        // Resolve the object reached by this open, including junctions and
        // file links. Do not resolve a path separately from the handle hashed
        // and retained by apply.
        if (!OperatingSystem.IsWindows()) return UnixFile.CanonicalFile(stream);
        var path = new StringBuilder(512);
        const uint volumeNameNt = 2;
        uint flags = 0;
        while (true)
        {
            var length = GetFinalPathNameByHandle(stream.SafeFileHandle, path, (uint)path.Capacity, flags);
            if (length == 0)
            {
                var error = Marshal.GetLastWin32Error();
                if (flags == 0 && error is 1 or 3 or 50)
                {
                    flags = volumeNameNt;
                    continue;
                }
                throw new IOException($"Cannot resolve the open file path ({error}): {stream.Name}", new Win32Exception(error));
            }
            if (length < path.Capacity) return path.ToString();
            path.EnsureCapacity(checked((int)length + 1));
        }
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true, EntryPoint = "GetFinalPathNameByHandleW")]
    private static extern uint GetFinalPathNameByHandle(SafeFileHandle handle, StringBuilder path, uint capacity, uint flags);
}
