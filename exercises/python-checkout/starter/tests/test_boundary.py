import unittest
from checkout.routes import quote

class BoundaryTests(unittest.TestCase):
    def test_shipping_threshold_through_route(self):
        for subtotal, expected in ((4999, 499), (5000, 0), (5001, 0)):
            with self.subTest(subtotal=subtotal):
                result = quote({"items": [{"unit_cents": subtotal, "quantity": 1}]})
                self.assertEqual(result["shipping_cents"], expected)
                self.assertEqual(result["total_cents"], subtotal + expected)
