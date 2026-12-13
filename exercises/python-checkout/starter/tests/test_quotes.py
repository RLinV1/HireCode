import unittest
from checkout.routes import quote

class QuoteTests(unittest.TestCase):
    def test_large_order_and_quantity(self):
        self.assertEqual(quote({"items": [{"unit_cents": 3000, "quantity": 2}]}),
                         {"subtotal_cents": 6000, "shipping_cents": 0, "total_cents": 6000})
    def test_small_order(self):
        self.assertEqual(quote({"items": [{"unit_cents": 1000, "quantity": 1}]})["total_cents"], 1499)
    def test_rejects_invalid_orders(self):
        for payload in ({"items": []}, {"items": [{"unit_cents": -1, "quantity": 1}]},
                        {"items": [{"unit_cents": 100, "quantity": 0}]}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                quote(payload)
