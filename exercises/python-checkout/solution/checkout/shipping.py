FREE_SHIPPING_CENTS = 5000
STANDARD_SHIPPING_CENTS = 499

def shipping_cents(subtotal_cents):
    return 0 if subtotal_cents >= FREE_SHIPPING_CENTS else STANDARD_SHIPPING_CENTS
