from .models import InvalidTransfer, Receipt, RequestConflict, Transfer


class TransferService:
    def __init__(self, stock: dict[tuple[str, str], int]):
        self._stock = dict(stock)
        self._completed: dict[str, tuple[Transfer, Receipt]] = {}

    def on_hand(self, warehouse: str, sku: str) -> int:
        return self._stock.get((warehouse, sku), 0)

    def move(self, transfer: Transfer) -> Receipt:
        if not isinstance(transfer.request_id, str) or not transfer.request_id:
            raise InvalidTransfer("request ID must be a nonempty string")
        if completed := self._completed.get(transfer.request_id):
            original, receipt = completed
            if transfer != original or type(transfer.quantity) is not int:
                raise RequestConflict("request ID already used for a different transfer")
            return receipt

        labels = (transfer.source, transfer.destination, transfer.sku)
        if any(not isinstance(label, str) or not label for label in labels):
            raise InvalidTransfer("warehouses and SKU must be nonempty strings")
        if transfer.source == transfer.destination:
            raise InvalidTransfer("source and destination must differ")
        if type(transfer.quantity) is not int or transfer.quantity <= 0:
            raise InvalidTransfer("quantity must be a positive integer")

        source_remaining = self.on_hand(transfer.source, transfer.sku) - transfer.quantity
        if source_remaining < 0:
            raise InvalidTransfer("insufficient stock")

        destination_on_hand = self.on_hand(transfer.destination, transfer.sku) + transfer.quantity
        self._stock[transfer.source, transfer.sku] = source_remaining
        self._stock[transfer.destination, transfer.sku] = destination_on_hand
        receipt = Receipt(transfer.request_id, source_remaining, destination_on_hand)
        self._completed[transfer.request_id] = transfer, receipt
        return receipt
