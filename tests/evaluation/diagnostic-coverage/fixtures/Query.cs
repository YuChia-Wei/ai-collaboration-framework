namespace Orders;

public sealed class FindOrder(Func<int, CancellationToken, Task<string>> findAsync)
{
    public Task<string> ExecuteAsync(int orderId, CancellationToken cancellationToken)
    {
        return findAsync(orderId, cancellationToken);
    }
}
