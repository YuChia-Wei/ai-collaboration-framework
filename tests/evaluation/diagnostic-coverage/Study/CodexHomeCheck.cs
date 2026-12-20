using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace DiagnosticCoverage;

// Retain only Win32 outcomes. No aliases, volume changes or substitution of an existing user home.
internal sealed record CodexHomeCheck(int OpenError, int? DosError, int? NtError)
{
    public static CodexHomeCheck? Inspect(string directory)
    {
        if (!OperatingSystem.IsWindows()) return null;
        const int backupSemantics = 0x02000000;
        using var handle = CreateFileW(directory, 0, FileShare.ReadWrite | FileShare.Delete,
            IntPtr.Zero, FileMode.Open, backupSemantics, IntPtr.Zero);
        if (handle.IsInvalid) return new(Marshal.GetLastWin32Error(), null, null);
        return new(0, Error(0), Error(2)); // VOLUME_NAME_DOS, VOLUME_NAME_NT

        int Error(int flags)
        {
            var buffer = new char[32768];
            var count = GetFinalPathNameByHandleW(handle, buffer, buffer.Length, flags);
            if (count == 0) return Marshal.GetLastWin32Error();
            return count >= buffer.Length ? 122 : 0;
        }
    }

    [DllImport("kernel32.dll", ExactSpelling = true, CharSet = CharSet.Unicode, SetLastError = true)]
    [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
    private static extern SafeFileHandle CreateFileW(string name, int access, FileShare share, IntPtr security,
        FileMode mode, int flags, IntPtr template);

    [DllImport("kernel32.dll", ExactSpelling = true, CharSet = CharSet.Unicode, SetLastError = true)]
    [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
    private static extern int GetFinalPathNameByHandleW(SafeFileHandle handle, [Out] char[] path, int size, int flags);
}
