# Warehouse inventory service

A retailer's operations page already shows units available at one warehouse. Add a summary for the catalog page that reports the units available to sell across all warehouses.

- `inventory.routes.get_availability_summary(stock)` returns `{"items": [{"sku": "POSTER", "available": 9}, ...]}` with one item per SKU present in the input.
- Each stock position contributes its on-hand units minus its reserved units, with a minimum contribution of zero. An over-reserved warehouse cannot reduce units available in another warehouse. For example, positions for POSTER with 2 on hand and 5 reserved, and 11 on hand and 2 reserved, contribute 0 and 9.
- Include SKUs with zero total availability. Sort the output by SKU using normal ascending Python string order. Empty stock returns `{"items": []}`.
- Preserve the behavior of `inventory.routes.get_warehouse_availability(stock, warehouse)`, including its input order.

The stock feed provides one `StockPosition` per warehouse and SKU, using nonnegative whole unit counts. Reservations may exceed on-hand stock while a warehouse reconciles an adjustment.

Run from this directory with Python 3.10 or newer.

```sh
python -m unittest discover -s tests -v
```

The new summary currently returns an empty list. The warehouse view and empty-summary tests should already pass.
