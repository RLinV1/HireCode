from dataclasses import dataclass


@dataclass(frozen=True)
class StockPosition:
    warehouse: str
    sku: str
    on_hand: int
    reserved: int
