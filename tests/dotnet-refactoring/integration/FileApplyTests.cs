using System.Text;

namespace RefactorTool.IntegrationTests;

public sealed class FileApplyTests
{
    /// <summary>Denies a competing writer on Windows or detects its changes before modifying source on Unix.</summary>
    [RefactorHostFact]
    public void ProtectsUnchangedInputUntilHandlesClose()
    {
        using var directory = new TestDirectory();
        var unchanged = directory.Write("unchanged.cs", "caller");
        var changed = directory.Write("changed.cs", "before");
        var output = directory.PathFor("new.cs");
        string physical;
        using (var stream = File.OpenRead(unchanged)) physical = Paths.CanonicalFile(stream);
        var locks = InputLocks.Open(new Plan
        {
            Inputs = [new(unchanged, Data.Hash("caller"u8.ToArray()), physical), Before(changed)],
            Edits = [Edit(changed), Create(output)]
        });
        try
        {
            if (OperatingSystem.IsWindows())
            {
                AssertWindowsDenied(Record.Exception(() => WriteFromEditor(unchanged)));
                Assert.Equal("applied", FileApply.Write(locks).Status);
            }
            else
            {
                WriteFromEditor(unchanged);
                Assert.Equal("input_drift", Assert.Throws<RefactorFailure>(() => FileApply.Write(locks)).Code);
            }
        }
        finally { Assert.Empty(FileApply.Close(locks.All)); }

        Assert.Equal(OperatingSystem.IsWindows() ? "AFTER!" : "before", File.ReadAllText(changed));
        Assert.Equal(OperatingSystem.IsWindows(), File.Exists(output));
        Assert.Equal(OperatingSystem.IsWindows() ? "caller" : "editor", File.ReadAllText(unchanged));
        File.WriteAllText(unchanged, "released");
        Assert.Equal("released", File.ReadAllText(unchanged));
    }

    private static void AssertWindowsDenied(Exception? failure)
    {
        // Windows may refuse replacement via ERROR_ACCESS_DENIED (5)
        // or ERROR_SHARING_VIOLATION (32), depending on the operation.
        const int accessDenied = unchecked((int)0x80070005), sharingViolation = unchecked((int)0x80070020);
        Assert.True(failure is (UnauthorizedAccessException or IOException) && failure.HResult is accessDenied or sharingViolation,
            failure?.ToString() ?? "Writer was allowed.");
    }

    private static void WriteFromEditor(string path)
    {
        using var writer = new FileStream(path, FileMode.Open, FileAccess.Write, FileShare.ReadWrite);
        writer.Write("editor"u8);
        writer.Flush(true);
    }

    /// <summary>Protects the open file and the current path even for an editor saving identical bytes.</summary>
    [RefactorHostTheory]
    [InlineData("replace")]
    [InlineData("delete")]
    [InlineData("link")]
    public void ChangedPathCannotSilentlyRedirectAWrite(string change)
    {
        using var directory = new TestDirectory();
        var source = directory.Write("source.cs", "before");
        var copy = directory.Write("replacement.cs", "before");
        var saved = directory.PathFor("old.cs");
        var locks = InputLocks.Open(new Plan { Inputs = [Before(source)], Edits = [Edit(source)] });
        try
        {
            if (OperatingSystem.IsWindows())
            {
                AssertWindowsDenied(Record.Exception(() =>
                {
                    if (change == "delete") File.Delete(source);
                    else if (change == "link") File.Move(source, saved);
                    else File.Move(copy, source, overwrite: true);
                }));
                Assert.Equal("applied", FileApply.Write(locks).Status);
            }
            else
            {
                File.Move(source, saved);
                if (change == "replace") File.Move(copy, source);
                if (change == "link") File.CreateSymbolicLink(source, saved);
                var failure = Assert.Throws<RefactorFailure>(() => FileApply.Write(locks));
                Assert.Equal(change switch { "replace" => "input_drift", "link" => "linked_path", _ => "missing_file" }, failure.Code);
            }
        }
        finally { Assert.Empty(FileApply.Close(locks.All)); }

        if (OperatingSystem.IsWindows()) Assert.Equal("AFTER!", File.ReadAllText(source));
        else
        {
            Assert.Equal("before", File.ReadAllText(saved));
            if (change == "delete") Assert.False(File.Exists(source));
            else Assert.Equal("before", File.ReadAllText(source));
        }
    }

    /// <summary>After writes, reports replacement of the current path or drift of a captured input.</summary>
    [RefactorHostTheory]
    [InlineData("source")]
    [InlineData("output")]
    [InlineData("consumer")]
    public void RechecksAfterTheLastFlush(string change)
    {
        using var directory = new TestDirectory();
        var source = directory.Write("source.cs", "before");
        var consumer = directory.Write("consumer.cs", "before");
        var output = directory.PathFor("output.cs");
        var replacement = directory.Write("replacement.cs", "editor");
        var locks = InputLocks.Open(new Plan
        {
            Inputs = [Before(source), Before(consumer)],
            Edits = [Edit(source), Create(output)]
        });
        ApplyResult result;
        var target = change switch { "source" => source, "output" => output, _ => consumer };
        // Assert outside the callback so the product's I/O recovery catch
        // cannot turn a failed test assertion into a partial write report.
        Exception? saveError = null;
        void Compete() => saveError = Record.Exception(() =>
        {
            if (change == "consumer") WriteFromEditor(consumer);
            else File.Move(replacement, target, overwrite: true);
        });
        try { result = FileApply.Write(locks, edit => new EditorOnFlush(edit.Path, Compete)); }
        finally { Assert.Empty(FileApply.Close(locks.All)); }

        if (OperatingSystem.IsWindows())
        {
            AssertWindowsDenied(saveError);
            Assert.Equal("applied", result.Status);
            Assert.Equal("before", File.ReadAllText(consumer));
            Assert.Equal("AFTER!", File.ReadAllText(source));
            Assert.Equal("interface I {}", File.ReadAllText(output));
            Assert.Equal("editor", File.ReadAllText(replacement));
        }
        else
        {
            Assert.Null(saveError);
            Assert.Equal("editor", File.ReadAllText(target));
            Assert.Equal("partial_failure", result.Status);
            Assert.NotNull(result.Recovery);
            Assert.Contains(target, result.Error);
            foreach (var file in result.Files)
            {
                Assert.Equal(file.Path == target ? "unknown" : "applied", file.State);
                if (file.State == "unknown") Assert.Null(file.Hash);
            }
        }
    }

    private sealed class EditorOnFlush(string path, Action save)
        : FileStream(path, FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None, bufferSize: 1)
    {
        public override void Flush(bool flushToDisk)
        {
            base.Flush(flushToDisk);
            if (flushToDisk) save();
        }
    }

    /// <summary>A hard link must never turn a single edit into a write to an unselected path.</summary>
    [RefactorLinkFact]
    public async Task RefusesMultiplyLinkedWriteTargets()
    {
        using var directory = new TestDirectory();
        var source = directory.Write("source.cs", "before");
        var alias = directory.PathFor("alias.cs");
        var link = OperatingSystem.IsWindows()
            ? await TestDirectory.RunProcess(RefactorTestProfile.RequirePwsh(), directory.Root,
                ["-NoProfile", "-Command", "New-Item -ItemType HardLink -Path alias.cs -Target source.cs -ErrorAction Stop"], TimeSpan.FromSeconds(30))
            : await TestDirectory.RunProcess("ln", directory.Root, [source, alias], TimeSpan.FromSeconds(30));
        Assert.True(link.ExitCode == 0, link.Error);
        var failure = Assert.Throws<RefactorFailure>(() => InputLocks.Open(new Plan { Inputs = [Before(source)], Edits = [Edit(source)] }));
        Assert.Equal("unwritable_source", failure.Code);
        Assert.Equal("before", File.ReadAllText(alias));
        Assert.Equal("before", File.ReadAllText(source));
    }

    /// <summary>Replacing the checked parent cannot redirect a new plan or source through another directory.</summary>
    [RefactorHostTheory]
    [InlineData(false)]
    [InlineData(true)]
    public void CreateStaysBoundToTheCheckedDirectory(bool link)
    {
        using var fixture = new TestDirectory();
        var path = Directory.CreateDirectory(fixture.PathFor("destination")).FullName;
        var other = Directory.CreateDirectory(fixture.PathFor("outside")).FullName;
        var old = fixture.PathFor("old");
        using var parent = OutputDirectory.Open(path);
        var name = link ? "plan.json" : "created.cs";
        if (OperatingSystem.IsWindows())
        {
            AssertWindowsDenied(Record.Exception(() => Directory.Move(path, old)));
            using var created = parent.Create(name, privateFile: link);
            Assert.True(File.Exists(Path.Combine(path, name)));
        }
        else
        {
            Directory.Move(path, old);
            if (link) Directory.CreateSymbolicLink(path, other);
            else Directory.CreateDirectory(path);
            var failure = Assert.Throws<RefactorFailure>(() => parent.Create(name, privateFile: link));
            Assert.Equal(link ? "linked_path" : "input_drift", failure.Code);
            Assert.Empty(Directory.EnumerateFileSystemEntries(old));
            Assert.False(File.Exists(Path.Combine(path, name)));
        }
        Assert.Empty(Directory.EnumerateFileSystemEntries(other));
    }

    /// <summary>Creates a private plan and a source that remains writable by its owner on Unix.</summary>
    [RefactorHostFact]
    public void NewOutputsAreExclusiveAndRetainOwnerAccess()
    {
        using var directory = new TestDirectory();
        foreach (var plan in new[] { false, true })
        {
            var path = directory.PathFor(plan ? "plan.json" : "source.cs");
            using (var output = OutputDirectory.CreateNew(path, plan))
            {
                output.Write("kept"u8);
                output.Flush(true);
                Assert.ThrowsAny<IOException>(() => OutputDirectory.CreateNew(path, plan));
            }
            Assert.Equal("kept", File.ReadAllText(path));
            if (!OperatingSystem.IsWindows())
            {
                var mode = File.GetUnixFileMode(path);
                const UnixFileMode owner = UnixFileMode.UserRead | UnixFileMode.UserWrite;
                Assert.Equal(owner, mode & owner);
                if (plan) Assert.Equal(owner, mode);
            }
        }
    }

    /// <summary>Leaves a competing creator's output and existing source intact after an exclusive create fails.</summary>
    [Fact]
    public void CompetingCreatorOwnsOutputAndExistingSourceStaysOriginal()
    {
        using var directory = new TestDirectory();
        string changed = null!, created = null!;
        ApplyResult result = null!;
        CloseFailure[] closed = null!;

        this.Given(GivenAnExistingSourceAndAnAbsentOutput, "an existing source and an absent output")
            .When(WhenApplyingAfterACompetingWriterCreatesTheOutput, "applying after a competing writer creates the output")
            .Then(ThenPreserveTheCompetingOutputAndExistingSource, "preserve the competing output and existing source")
            .BDDfy();

        void GivenAnExistingSourceAndAnAbsentOutput()
        {
            changed = directory.Write("changed.cs", "before");
            created = directory.PathFor("created.cs");
        }

        void WhenApplyingAfterACompetingWriterCreatesTheOutput()
        {
            var locks = InputLocks.Open(new Plan { Inputs = [Before(changed)], Edits = [Edit(changed), Create(created)] });
            try
            {
                File.WriteAllText(created, "other writer");
                result = FileApply.Write(locks);
            }
            finally { closed = FileApply.Close(locks.All); }
        }

        void ThenPreserveTheCompetingOutputAndExistingSource()
        {
            Assert.Empty(closed);
            Assert.Equal("partial_failure", result.Status);
            Assert.Equal("original", Assert.Single(result.Files, f => f.Path == changed).State);
            Assert.Equal("unknown", Assert.Single(result.Files, f => f.Path == created).State);
            Assert.Equal("other writer", File.ReadAllText(created));
            Assert.Equal("before", File.ReadAllText(changed));
        }
    }

    /// <summary>Distinguishes an empty created file, a failed create, and outputs that were never attempted.</summary>
    [Fact]
    public void CreateAcquisitionFailureDistinguishesEmptyAndUnattemptedOutputs()
    {
        using var directory = new TestDirectory();
        using var original = Original();
        using var empty = new MemoryStream();
        string first = directory.PathFor("first.cs");
        FileEdit[] creates = null!;
        ApplyResult result = null!;
        CloseFailure[] closed = null!;

        this.Given(GivenThreeNewOutputsAndAnExistingSource, "three new outputs and an existing source")
            .When(WhenTheSecondCreateFailsDuringApply, "the second create fails during apply")
            .Then(ThenDistinguishEmptyUnknownAndUnattemptedOutputs, "distinguish empty, unknown and unattempted outputs")
            .BDDfy();

        void GivenThreeNewOutputsAndAnExistingSource() =>
            creates = [Create(first), Create(directory.PathFor("second.cs")), Create(directory.PathFor("third.cs"))];

        void WhenTheSecondCreateFailsDuringApply()
        {
            var handles = new List<(string Path, Stream Stream)>();
            try
            {
                result = FileApply.Write([(Edit("existing"), original)], creates, handles,
                    edit => edit.Path == first ? empty : throw new IOException("injected create failure"));
            }
            finally { closed = FileApply.Close(handles); }
        }

        void ThenDistinguishEmptyUnknownAndUnattemptedOutputs()
        {
            Assert.Empty(closed);
            Assert.Equal(new[] { "original", "created_empty", "unknown", "not_created" }, result.Files.Select(f => f.State));
            Assert.Empty(empty.ToArray());
        }
    }

    /// <summary>Reports partial bytes and recovery for a failed write to a newly created output.</summary>
    [Fact]
    public void PartialNewFileRequiresRecoveryForCreatedFile()
    {
        using var directory = new TestDirectory();
        using var original = Original();
        using var partial = new FailingCreatedStream();
        FileEdit created = null!;
        ApplyResult result = null!;
        CloseFailure[] closed = null!;

        this.Given(GivenAnExistingSourceAndANewOutput, "an existing source and a new output")
            .When(WhenTheNewOutputWriteFailsPartway, "the new output write fails partway")
            .Then(ThenReportRecoveryAndKeepTheObservedPartialBytes, "report recovery and keep the observed partial bytes")
            .BDDfy();

        void GivenAnExistingSourceAndANewOutput() => created = Create(directory.PathFor("created.cs"));

        void WhenTheNewOutputWriteFailsPartway()
        {
            var handles = new List<(string Path, Stream Stream)>();
            try { result = FileApply.Write([(Edit("existing"), original)], [created], handles, _ => partial); }
            finally { closed = FileApply.Close(handles); }
        }

        void ThenReportRecoveryAndKeepTheObservedPartialBytes()
        {
            Assert.Empty(closed);
            Assert.Equal(new[] { "applied", "partial" }, result.Files.Select(f => f.State));
            Assert.Contains("no original file", result.Recovery);
            Assert.Contains("never replace it with an empty", result.Recovery);
            Assert.Equal("in", Encoding.UTF8.GetString(partial.ToArray()));
        }
    }

    private static FileEdit Edit(string path) => new(path, "modify", Convert.ToBase64String("before"u8), Convert.ToBase64String("AFTER!"u8));
    private static FileEdit Create(string path) => new(path, "create", "", Convert.ToBase64String("interface I {}"u8));
    private static InputFile Before(string path) => new(path, Data.Hash("before"u8.ToArray()));

    private static MemoryStream Original()
    {
        var stream = new MemoryStream();
        stream.Write("before"u8);
        stream.Position = 0;
        return stream;
    }
}

sealed class FailingCreatedStream : MemoryStream
{
    public override void Write(byte[] buffer, int offset, int count)
    {
        base.Write(buffer, offset, 2);
        throw new IOException("injected new-file write failure");
    }
}
