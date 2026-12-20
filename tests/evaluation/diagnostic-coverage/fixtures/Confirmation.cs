namespace Orders;

public sealed class Order
{
    public DateTimeOffset? ConfirmedAt { get; private set; }

    public OrderConfirmed Confirm(DateTimeOffset instant)
    {
        ConfirmedAt = instant;
        return new OrderConfirmed(instant);
    }
}

public sealed record OrderConfirmed(DateTimeOffset OccurredOn);
