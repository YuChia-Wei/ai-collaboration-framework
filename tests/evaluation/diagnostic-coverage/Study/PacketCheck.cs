namespace DiagnosticCoverage;

public static class PacketCheck
{
    public static void Verify(string id, string arm, string directory)
    {
        var expected = Case.Packet(id, arm);
        var root = new DirectoryInfo(directory);
        if (root.Attributes.HasFlag(FileAttributes.ReparsePoint)) throw new InvalidDataException("Linked root");
        var entries = root.EnumerateFileSystemInfos().ToArray();
        if (entries.Length != expected.Count) throw new InvalidDataException("Unexpected packet size");
        foreach (var entry in entries)
        {
            if (entry is not FileInfo file || file.Attributes.HasFlag(FileAttributes.ReparsePoint)
                || !expected.TryGetValue(file.Name, out var text)
                || !File.ReadAllBytes(file.FullName).AsSpan().SequenceEqual(System.Text.Encoding.UTF8.GetBytes(text)))
                throw new InvalidDataException("Unexpected file, link, directory or content");
        }
    }
}
