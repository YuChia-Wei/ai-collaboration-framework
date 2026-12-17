using System.ComponentModel;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace RefactorTool;

// FileShare is advisory on Unix. Compare the directory entry with the open
// descriptor, including when a save-by-rename left the old descriptor readable.
internal static class UnixFile
{
    // The stat ABIs for the two admitted native hosts only. Both have a
    // 64-bit inode at offset 8. Keep room for the complete native result.
    // Linux x86-64: bits/struct_stat.h. Darwin arm64: sys/stat.h (stat64).
    [StructLayout(LayoutKind.Explicit, Size = 256)]
    private struct Status
    {
        [FieldOffset(0)] private ulong linuxDevice;
        [FieldOffset(0)] private uint darwinDevice;
        [FieldOffset(4)] private ushort darwinMode;
        [FieldOffset(6)] private ushort darwinLinks;
        [FieldOffset(8)] public ulong Inode;
        [FieldOffset(16)] private ulong linuxLinks;
        [FieldOffset(24)] private uint linuxMode;

        public readonly ulong Device => OperatingSystem.IsMacOS() ? darwinDevice : linuxDevice;
        public readonly ulong Links => OperatingSystem.IsMacOS() ? darwinLinks : linuxLinks;
        public readonly bool Regular => ((OperatingSystem.IsMacOS() ? darwinMode : linuxMode) & 0xf000) == 0x8000;
    }

    [DllImport("libc", EntryPoint = "stat", SetLastError = true)]
    private static extern int Stat(string path, out Status status);
    [DllImport("libc", EntryPoint = "fstat", SetLastError = true)]
    private static extern int FStat(SafeFileHandle handle, out Status status);
    [DllImport("libc", EntryPoint = "realpath", SetLastError = true)]
    private static extern IntPtr RealPath(string path, IntPtr buffer);
    [DllImport("libc", EntryPoint = "free")]
    private static extern void Free(IntPtr buffer);

    private static IOException FileError(string path)
    {
        var error = Marshal.GetLastPInvokeError();
        // Preserve the workspace's missing_file contract for ENOENT/ENOTDIR.
        return error is 2 or 20 ? new FileNotFoundException($"File not found: {path}", path) :
            new IOException($"Cannot identify file: {path}", new Win32Exception(error));
    }

    private static Status Inspect(string path)
    {
        WorkspaceLoader.RequireSupportedHost();
        if (Stat(path, out var status) != 0) throw FileError(path);
        Data.Require(status.Regular, "unsupported_file", $"Expected a regular file: {path}");
        return status;
    }

    public static void RequireRegular(string path) => Inspect(path);

    public static void Verify(FileStream stream, string path, bool writing)
    {
        var entry = Inspect(path);
        if (FStat(stream.SafeFileHandle, out var opened) != 0) throw FileError(path);
        Data.Require(opened.Regular && opened.Device == entry.Device && opened.Inode == entry.Inode,
            "input_drift", $"Path no longer identifies the open file: {path}");
        Data.Require(!writing || opened.Links == 1, "unwritable_source", $"Refusing to write a multiply linked file: {path}");
    }

    public static string CanonicalFile(FileStream stream)
    {
        WorkspaceLoader.RequireSupportedHost();
        var buffer = RealPath(stream.Name, IntPtr.Zero);
        if (buffer == IntPtr.Zero) throw FileError(stream.Name);
        try
        {
            var path = Marshal.PtrToStringUTF8(buffer) ?? throw new IOException("Cannot resolve open file.");
            Verify(stream, path, writing: false);
            return path;
        }
        finally { Free(buffer); }
    }
}
