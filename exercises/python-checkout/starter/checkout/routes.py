from .shipping import shipping_cents

def quote(payload):
    items = payload.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("items must be a nonempty list")
    subtotal = 0
    for item in items:
        price, quantity = item.get("unit_cents"), item.get("quantity")
        if type(price) is not int or price < 0 or type(quantity) is not int or quantity < 1:
            raise ValueError("invalid price or quantity")
        subtotal += price * quantity
    shipping = shipping_cents(subtotal)
    return {"subtotal_cents": subtotal, "shipping_cents": shipping, "total_cents": subtotal + shipping}
