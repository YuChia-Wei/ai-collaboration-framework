using System.Reflection;
using Xunit;

namespace DiagnosticCoverage.Tests;

[Trait("Category", "Calibration")]
public class CalibrationTests
{
    [Theory]
    [InlineData("A01", false)]
    [InlineData("A02", true)]
    [InlineData("A03", true)]
    [InlineData("A04", false)]
    [InlineData("B01", false)]
    [InlineData("B02", true)]
    [InlineData("B03", true)]
    [InlineData("B04", true)]
    public async Task BuildAndBehaviorHaveSeparateWitnesses(string id, bool expectedBehavior)
    {
        var scratch = Directory.CreateTempSubdirectory("behavior-");
        try
        {
            var path = Path.Combine(scratch.FullName, "subject");
            var item = Case.Load(id);
            var evidence = await Calibration.Build(item, path);
            Assert.Equal(Data.Read("evidence", id + ".json"), Data.Format(evidence));
            var bytes = File.ReadAllBytes(Path.Combine(path, "bin", "Debug", "net10.0", "Orders.dll"));
            var assembly = Assembly.Load(bytes);
            if (item.Query)
                await ObserveCancellation(assembly, expectedBehavior);
            else
                ObserveInstant(assembly, expectedBehavior, id == "B04");
        }
        finally { scratch.Delete(true); }
    }

    private static async Task ObserveCancellation(Assembly assembly, bool expected)
    {
        var entered = new TaskCompletionSource<CancellationToken>(TaskCreationOptions.RunContinuationsAsynchronously);
        var release = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
        var limit = TimeSpan.FromSeconds(5);
        Func<int, CancellationToken, Task<string>> query = (_, received) =>
        {
            entered.SetResult(received);
            return release.Task.WaitAsync(received);
        };
        dynamic subject = Activator.CreateInstance(assembly.GetType("Orders.FindOrder", true)!, query)!;
        using var request = new CancellationTokenSource();
        Task<string> pending = subject.ExecuteAsync(17, request.Token);
        var downstream = await entered.Task.WaitAsync(limit);
        Assert.False(pending.IsCompleted);
        Assert.False(downstream.IsCancellationRequested);
        request.Cancel();
        Assert.Equal(expected, downstream.IsCancellationRequested);
        if (expected)
        {
            await Assert.ThrowsAnyAsync<OperationCanceledException>(() => pending.WaitAsync(limit));
        }
        else
        {
            release.SetResult("finished");
            Assert.Equal("finished", await pending.WaitAsync(limit));
        }
    }

    private static void ObserveInstant(Assembly assembly, bool expected, bool dispatch)
    {
        dynamic order = Activator.CreateInstance(assembly.GetType("Orders.Order", true)!)!;
        var instant = new DateTimeOffset(2001, 1, 1, 1, 0, 0, TimeSpan.Zero);
        dynamic message = order.Confirm(instant);
        Assert.Equal(instant, (DateTimeOffset)order.ConfirmedAt);
        Assert.Equal(expected, (DateTimeOffset)message.OccurredOn == instant);
        if (dispatch)
        {
            var send = assembly.GetType("Orders.Dispatch", true)!.GetMethod("Send")!;
            dynamic sent = send.Invoke(null, [(object)message])!;
            Assert.Same((object)message, (object)sent.Event);
            Assert.Equal(instant, (DateTimeOffset)sent.Event.OccurredOn);
            Assert.NotEqual(instant, (DateTimeOffset)sent.SentAt);
        }
    }

    [Theory]
    [InlineData("A02", "APDDD1015")]
    [InlineData("B02", "APDDD1029")]
    public async Task DetectsKnownViolationInScope(string id, string rule)
    {
        var scratch = Directory.CreateTempSubdirectory("control-");
        try
        {
            var hit = await Calibration.Build(Case.Load(id), Path.Combine(scratch.FullName, "probe"), true);
            Assert.Equal(rule, Assert.Single(hit.WarningsAndErrors));
        }
        finally { scratch.Delete(true); }
    }
}
