# Warehouse transfer service

A client retried a warehouse transfer after timing out and the stock moved twice. Trace `post_transfer(service, payload)` in `transfers/routes.py` to the shared service and fix its handling of request IDs.

The payload contains `request_id`, `source`, `destination`, `sku`, and `quantity`. Warehouse IDs, SKU, and request ID must be nonempty strings. The warehouses must be different and the quantity must be a positive integer. Stock is tracked independently for each warehouse and SKU.

- The first successful request debits the source, credits the destination, and returns a receipt with the resulting balances.
- An exact retry with the same request ID returns the original receipt and leaves stock untouched, even if the balances have since changed.
- If a successful request ID is reused with different transfer details, raise `RequestConflict` without changing stock.
- A new request with invalid details or insufficient stock raises `InvalidTransfer` without changing stock or reserving the request ID. A later corrected request can use that ID.

Request IDs are scoped to one `TransferService` instance. The service uses in-memory state and processes requests sequentially.

Run the public tests from this directory with Python 3.10 or later.

```sh
python -m unittest discover -s tests -v
```

The retry and conflict regressions fail in the starter.
