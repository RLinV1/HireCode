from .models import InvalidTransfer, Receipt, Transfer
from .service import TransferService


def post_transfer(service: TransferService, payload: dict) -> Receipt:
    try:
        transfer = Transfer(
            request_id=payload["request_id"],
            source=payload["source"],
            destination=payload["destination"],
            sku=payload["sku"],
            quantity=payload["quantity"],
        )
    except KeyError as exc:
        raise InvalidTransfer(f"missing field: {exc.args[0]}") from exc
    return service.move(transfer)
