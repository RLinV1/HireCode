from .models import StockPosition


def available_units(position: StockPosition) -> int:
    return max(position.on_hand - position.reserved, 0)


def summarize_availability(stock):
    totals = {}
    for position in stock:
        sku = position.sku
        totals[sku] = totals.get(sku, 0) + available_units(position)

    return [
        {"sku": sku, "available": totals[sku]}
        for sku in sorted(totals)
    ]
