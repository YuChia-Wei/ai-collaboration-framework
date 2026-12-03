using Published = ArchPrecept.Contracts.Domain;
using PublishedEs = ArchPrecept.Contracts.Domain.EventSourcing;

namespace PublishedDomainContract.IntegrationTests;

public sealed class PublishedContractTests
{
    /// <summary>Separates editable non-ES buffers from the read-only ES event source.</summary>
    [Fact]
    public void NonEsBufferCanClearWithoutGrantingThatCapabilityToEs()
    {
        var aggregate = new BufferedCounter();
        var fact = new Fact(4);
        Published.IDomainEventBuffer buffer = aggregate;
        buffer.AddDomainEvent(fact);
        Assert.Same(fact, Assert.Single(buffer.DomainEvents));
        buffer.ClearDomainEvents();
        Assert.Empty(buffer.DomainEvents);
        Assert.False(typeof(Published.IDomainEventBuffer).IsAssignableFrom(typeof(Counter)));
    }

    /// <summary>Exercises the Application dispatcher and the publisher's compatibility overload.</summary>
    [Fact]
    public async Task PortsKeepTheirOwnCompletionAndMetadataResponsibilities()
    {
        var dispatcher = new RecordingDispatcher();
        var fact = new Fact(3);
        using var cancellation = new CancellationTokenSource();
        await dispatcher.DispatchAsync([fact], cancellation.Token);
        Assert.Same(fact, Assert.Single(dispatcher.Events));
        Assert.Equal(cancellation.Token, dispatcher.Token);

        var adapter = new RecordingPublisher();
        ArchPrecept.Contracts.Application.Messaging.IIntegrationEventPublisher publisher = adapter;
        var message = new Notice(DateTime.UnixEpoch);
        var delivery = new ArchPrecept.Contracts.Application.Messaging.IntegrationMessageDelivery(
            Guid.Parse("ed56ac2f-3473-4ca5-98f2-2eb0dbcae026"), "counter");
        await publisher.PublishAsync(message, delivery);
        Assert.Same(message, Assert.Single(adapter.Messages));
        // The interface default forwards to the old overload. It does not consume delivery metadata.
    }

    /// <summary>Restores committed state with no pending events and rejects a second history load.</summary>
    [Fact]
    public void LoadingHistoryRestoresStateWithoutPendingEventsAndCannotRepeat()
    {
        Published.IDomainEvent[] history = null!;
        var counter = new Counter();
        Exception? reloading = null;

        this.Given(GivenTwoCommittedFacts, "two committed facts")
            .When(WhenLoadingHistory, "loading history")
            .Then(ThenRestoreCommittedStateWithoutPendingEvents, "restore committed state without pending events")
            .When(WhenReloading, "attempting to reload history")
            .Then(ThenRejectReloadAndExposeOnlyTheEventSourceCapability, "reject reload and expose only the event source capability")
            .BDDfy();

        void GivenTwoCommittedFacts() => history = [new Fact(2), new Fact(3)];
        void WhenLoadingHistory() => counter.Load(history);

        void ThenRestoreCommittedStateWithoutPendingEvents()
        {
            Assert.Equal(5, counter.Total);
            Assert.Equal(2, counter.Version);
            Assert.Empty(counter.DomainEvents);
        }

        void WhenReloading()
        {
            reloading = Record.Exception(() => counter.Load([]));
        }

        void ThenRejectReloadAndExposeOnlyTheEventSourceCapability()
        {
            Assert.IsType<InvalidOperationException>(reloading);
            Assert.IsAssignableFrom<Published.IDomainEventSource>(counter);
            Assert.False(typeof(Published.IDomainEventBuffer).IsAssignableFrom(typeof(Counter)));
            Assert.Null(typeof(Counter).GetMethod("ClearDomainEvents"));
        }
    }

    /// <summary>Keeps pending facts through unconfirmed append and clears the batch only after confirmation.</summary>
    [Fact]
    public void PendingBatchSurvivesRejectedOrUnconfirmedAppendAndClearsOnConfirmation()
    {
        Counter counter = null!;
        Fact fact = null!;
        Exception? badVersion = null, reloading = null;

        this.Given(GivenACounterAtRevisionTwo, "a counter at revision two")
            .When(WhenChangingTheCounter, "changing the counter")
            .Then(ThenKeepTheNewFactPending, "keep the new fact pending")
            .When(WhenConfirmingTheWrongVersion, "confirming the wrong version")
            .Then(ThenRejectTheVersionAndKeepTheExactBatchPending, "reject the version and keep the exact batch pending")
            .When(WhenConfirmingTheCapturedBatch, "confirming the captured batch")
            .Then(ThenAdvanceTheVersionAndClearPendingEvents, "advance the version and clear pending events")
            .When(WhenLoadingHistoryAgain, "loading history again")
            .Then(ThenRejectRepeatedLoading, "reject repeated loading")
            .BDDfy();

        void GivenACounterAtRevisionTwo() => counter = LoadedCounter();
        void WhenChangingTheCounter() => counter.Change(4);

        void ThenKeepTheNewFactPending()
        {
            Assert.Equal(9, counter.Total);
            Assert.Equal(2, counter.Version);
            fact = Assert.IsType<Fact>(Assert.Single(counter.DomainEvents));
            Assert.Equal(4, fact.Delta);
        }

        void WhenConfirmingTheWrongVersion() =>
            badVersion = Record.Exception(() => counter.MarkChangesAsCommitted(99));

        void ThenRejectTheVersionAndKeepTheExactBatchPending()
        {
            Assert.IsType<InvalidOperationException>(badVersion);
            Assert.Equal(2, counter.Version);
            Assert.Same(fact, Assert.Single(counter.DomainEvents));
            // The caller captures this exact batch and waits to reconcile unknown append outcomes.
            var pending = counter.DomainEvents.ToArray();
            var expectedRevision = counter.Version;
            Assert.Equal(2, expectedRevision);
            Assert.Same(fact, Assert.Single(pending));
            Assert.Same(fact, Assert.Single(counter.DomainEvents));
        }

        void WhenConfirmingTheCapturedBatch() => counter.MarkChangesAsCommitted(3);

        void ThenAdvanceTheVersionAndClearPendingEvents()
        {
            Assert.Equal(3, counter.Version);
            Assert.Empty(counter.DomainEvents);
        }

        void WhenLoadingHistoryAgain() => reloading = Record.Exception(() => counter.Load([]));
        void ThenRejectRepeatedLoading() => Assert.IsType<InvalidOperationException>(reloading);
    }

    /// <summary>Rejects subsequent operations on an instance whose history replay failed.</summary>
    [Fact]
    public void FailedReplayRejectsFurtherOperationsOnTheSameInstance()
    {
        var counter = new Counter();
        Published.IDomainEvent[] history = null!;
        Exception? replay = null, change = null, commit = null, reload = null;

        this.Given(GivenHistoryContainingAnUnknownFact, "history containing an unknown fact")
            .When(WhenLoadingHistory, "loading history")
            .Then(ThenRefuseTheUnsupportedFact, "refuse the unsupported fact")
            .When(WhenReusingTheFailedCounter, "reusing the failed counter")
            .Then(ThenRejectAllFurtherLifecycleOperations, "reject all further lifecycle operations")
            .BDDfy();

        void GivenHistoryContainingAnUnknownFact() => history = [new Fact(2), new UnknownFact()];
        void WhenLoadingHistory() => replay = Record.Exception(() => counter.Load(history));
        void ThenRefuseTheUnsupportedFact() => Assert.IsType<NotSupportedException>(replay);

        void WhenReusingTheFailedCounter()
        {
            change = Record.Exception(() => counter.Change(1));
            commit = Record.Exception(() => counter.MarkChangesAsCommitted(counter.Version));
            reload = Record.Exception(() => counter.Load([]));
        }

        void ThenRejectAllFurtherLifecycleOperations()
        {
            Assert.IsType<InvalidOperationException>(change);
            Assert.IsType<InvalidOperationException>(commit);
            Assert.IsType<InvalidOperationException>(reload);
        }
    }

    private static Counter LoadedCounter()
    {
        var counter = new Counter();
        counter.Load([new Fact(2), new Fact(3)]);
        return counter;
    }

    private sealed record Fact(int Delta) : Published.IDomainEvent
    {
        public Guid EventId { get; } = Guid.NewGuid();
        public DateTime OccurredOn => DateTime.UnixEpoch;
    }

    private sealed record UnknownFact : Published.IDomainEvent
    {
        public Guid EventId { get; } = Guid.NewGuid();
        public DateTime OccurredOn => DateTime.UnixEpoch;
    }

    private sealed class BufferedCounter() : Published.AggregateRoot<string>("buffered");

    private sealed class RecordingDispatcher : ArchPrecept.Contracts.Application.IDomainEventDispatcher
    {
        public Published.IDomainEvent[] Events { get; private set; } = [];
        public CancellationToken Token { get; private set; }
        public Task DispatchAsync(IEnumerable<Published.IDomainEvent> events, CancellationToken ct = default)
        {
            Events = events.ToArray();
            Token = ct;
            return Task.CompletedTask;
        }
    }

    private sealed record Notice(DateTime OccurredOn) : ArchPrecept.Contracts.Messaging.IIntegrationEvent;

    private sealed class RecordingPublisher : ArchPrecept.Contracts.Application.Messaging.IIntegrationEventPublisher
    {
        public List<ArchPrecept.Contracts.Messaging.IIntegrationEvent> Messages { get; } = [];
        public Task PublishAsync(ArchPrecept.Contracts.Messaging.IIntegrationEvent integrationEvent)
        {
            Messages.Add(integrationEvent);
            return Task.CompletedTask;
        }
    }

    private sealed class Counter() : PublishedEs.EsAggregateRoot<string>("counter")
    {
        public int Total { get; private set; }
        public void Load(IEnumerable<Published.IDomainEvent> history) => LoadFromHistory(history);
        public void Change(int delta) => Apply(new Fact(delta));
        protected override void When(Published.IDomainEvent fact)
        {
            if (fact is not Fact known)
                throw new NotSupportedException("Unsupported event.");
            Total += known.Delta;
        }
    }
}
