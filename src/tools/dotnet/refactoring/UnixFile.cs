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

    // openat(2) is variadic. The optional mode is passed in a register on
    // Linux x64 and on the stack (after x0..x7) on Darwin arm64.
    [DllImport("libc", EntryPoint = "openat", SetLastError = true)]
    private static extern int OpenAt(int directory, string name, int flags);
    [DllImport("libc", EntryPoint = "openat", SetLastError = true)]
    private static extern int OpenAt(SafeFileHandle directory, string name, int flags);
    [DllImport("libc", EntryPoint = "openat", SetLastError = true)]
    private static extern int CreateAtLinux(SafeFileHandle directory, string name, int flags, int mode);
    [DllImport("libc", EntryPoint = "openat", SetLastError = true)]
    private static extern int CreateAtDarwin(SafeFileHandle directory, string name, int flags,
        nint x3, nint x4, nint x5, nint x6, nint x7, int mode);
    [DllImport("libc", EntryPoint = "flock", SetLastError = true)]
    private static extern int Lock(SafeFileHandle handle, int operation);

    private static int CurrentDirectory => OperatingSystem.IsMacOS() ? -2 : -100; // AT_FDCWD
    private static int NoFollow => OperatingSystem.IsMacOS() ? 0x100 : 0x20000;
    private static int CloseOnExec => OperatingSystem.IsMacOS() ? 0x01000000 : 0x80000;

    private static SafeFileHandle Handle(int descriptor, string path) =>
        descriptor < 0 ? throw FileError(path) : new SafeFileHandle((IntPtr)descriptor, ownsHandle: true);

    public static SafeFileHandle OpenDirectory(string path)
    {
        WorkspaceLoader.RequireSupportedHost();
        // Request traversal, not directory listing, on search-only parents.
        const int darwinSearch = 0x40000000 | 0x100000; // O_SEARCH
        const int linuxDirectory = 0x200000 | 0x10000; // O_PATH | O_DIRECTORY
        var flags = CloseOnExec | NoFollow | (OperatingSystem.IsMacOS() ? darwinSearch : linuxDirectory);
        var current = Handle(OpenAt(CurrentDirectory, "/", flags), "/");
        try
        {
            // No component may be followed through a symlink. In particular
            // a replaced ancestor cannot redirect the last openat into it.
            foreach (var part in path.Split('/', StringSplitOptions.RemoveEmptyEntries))
            {
                var next = Handle(OpenAt(current, part, flags), path);
                current.Dispose();
                current = next;
            }
            return current;
        }
        catch { current.Dispose(); throw; }
    }

    public static FileStream CreateNew(SafeFileHandle directory, string parent, string name, bool privateFile)
    {
        if (FStat(directory, out var opened) != 0 || Stat(parent, out var entry) != 0) throw FileError(parent);
        Data.Require(opened.Device == entry.Device && opened.Inode == entry.Inode,
            "input_drift", $"Output directory changed: {parent}");
        const int readWrite = 2, exclusiveNonBlocking = 2 | 4;
        var flags = readWrite | CloseOnExec | NoFollow;
        var mode = privateFile ? 0x180 : 0x1b6; // 0600 for plans, 0666 for source, subject to umask.
        // O_CREAT | O_EXCL makes absence a condition of this open.
        var descriptor = OperatingSystem.IsMacOS()
            ? CreateAtDarwin(directory, name, flags | 0x200 | 0x800, 0, 0, 0, 0, 0, mode)
            : CreateAtLinux(directory, name, flags | 0x40 | 0x80, mode);
        var handle = Handle(descriptor, Path.Combine(parent, name));
        try
        {
            if (Lock(handle, exclusiveNonBlocking) != 0) throw FileError(name);
            return new FileStream(handle, FileAccess.ReadWrite, bufferSize: 1);
        }
        catch { handle.Dispose(); throw; }
    }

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
