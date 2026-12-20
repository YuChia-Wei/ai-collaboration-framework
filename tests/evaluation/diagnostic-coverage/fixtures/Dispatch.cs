public sealed record Dispatch(OrderConfirmed Event, DateTimeOffset SentAt)
{
    public static Dispatch Send(OrderConfirmed message)
    {
        return new Dispatch(message, DateTimeOffset.UtcNow);
    }
}
