using System.ComponentModel;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace RefactorTool;

// The final name must be created exclusively in an ordinary directory. Pin
// the parent across the check/create window for both plans and new sources.
internal sealed class OutputDirectory : IDisposable
{
    private readonly string directory;
    private readonly List<SafeFileHandle> handles = [];

    private OutputDirectory(string path) => directory = path;

    public static OutputDirectory Open(string path)
    {
        var directory = Path.GetFullPath(path);
        Paths.RegularDirectory(directory);
        var result = new OutputDirectory(directory);
        try
        {
            if (OperatingSystem.IsWindows())
            {
                // Open from the volume root down. Deny delete and reparse
                // changes only for the short duration of exclusive creation.
                var ancestors = new Stack<string>();
                for (var current = new DirectoryInfo(directory); current.Parent is not null; current = current.Parent)
                    ancestors.Push(current.FullName);
                foreach (var name in ancestors)
                {
                    const uint openExisting = 3, backupSemantics = 0x02000000, openReparsePoint = 0x00200000;
                    const uint listDirectory = 1, readAttributes = 0x80;
                    var handle = CreateFile(name, listDirectory | readAttributes, FileShare.Read, IntPtr.Zero, openExisting,
                        backupSemantics | openReparsePoint, IntPtr.Zero);
                    if (handle.IsInvalid) throw new IOException($"Cannot pin directory: {name}", new Win32Exception(Marshal.GetLastPInvokeError()));
                    result.handles.Add(handle);
                    Data.Require((File.GetAttributes(handle) & (FileAttributes.Directory | FileAttributes.ReparsePoint)) == FileAttributes.Directory,
                        "linked_path", $"Expected an ordinary output directory: {name}");
                }
            }
            else result.handles.Add(UnixFile.OpenDirectory(directory));
            return result;
        }
        catch { result.Dispose(); throw; }
    }

    public FileStream Create(string name, bool privateFile)
    {
        Data.Require(name.Length > 0 && Paths.PortableName(name) && Path.GetFileName(name) == name,
            "invalid_output", "Expected a single portable filename.");
        Paths.RegularDirectory(directory);
        return OperatingSystem.IsWindows()
            ? new FileStream(Path.Combine(directory, name), FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None, bufferSize: 1)
            : UnixFile.CreateNew(handles[0], directory, name, privateFile);
    }

    public static FileStream CreateNew(string path, bool privateFile = false)
    {
        using var parent = Open(Path.GetDirectoryName(path)!);
        return parent.Create(Path.GetFileName(path), privateFile);
    }

    public void Dispose()
    {
        foreach (var handle in handles) handle.Dispose();
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern SafeFileHandle CreateFile(string path, uint access, FileShare sharing, IntPtr security,
        uint disposition, uint flags, IntPtr template);
}
