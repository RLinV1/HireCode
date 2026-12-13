from dataclasses import dataclass


@dataclass(frozen=True)
class Transfer:
    request_id: str
    source: str
    destination: str
    sku: str
    quantity: int


@dataclass(frozen=True)
class Receipt:
    request_id: str
    source_remaining: int
    destination_on_hand: int


class InvalidTransfer(ValueError):
    pass


class RequestConflict(ValueError):
    pass
