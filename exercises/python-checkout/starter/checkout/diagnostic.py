from .routes import quote

for subtotal in (4999, 5000, 5001):
    result = quote({"items": [{"unit_cents": subtotal, "quantity": 1}]})
    print(f"subtotal={subtotal} shipping={result['shipping_cents']}")
