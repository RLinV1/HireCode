from .models import StockPosition


def available_units(position: StockPosition) -> int:
    return max(position.on_hand - position.reserved, 0)


def summarize_availability(stock):
    # The catalog has a route but does not yet have a summary.
    return []
