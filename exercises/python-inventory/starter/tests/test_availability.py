import unittest

from inventory.models import StockPosition
from inventory.routes import get_availability_summary, get_warehouse_availability


class AvailabilityTests(unittest.TestCase):
    def test_combines_available_units_for_same_sku(self):
        stock = [
            StockPosition("East", "POSTER", 11, 2),
            StockPosition("West", "POSTER", 5, 2),
        ]

        self.assertEqual(get_availability_summary(stock), {
            "items": [{"sku": "POSTER", "available": 12}],
        })

    def test_over_reserved_position_cannot_offset_other_warehouse(self):
        stock = [
            StockPosition("East", "POSTER", 2, 5),
            StockPosition("West", "POSTER", 11, 2),
        ]

        self.assertEqual(get_availability_summary(stock), {
            "items": [{"sku": "POSTER", "available": 9}],
        })

    def test_returns_sorted_skus_including_zero_availability(self):
        stock = [
            StockPosition("East", "POSTER", 11, 2),
            StockPosition("West", "BOOK", 5, 5),
            StockPosition("East", "BOOK", 0, 1),
            StockPosition("West", "CARD", 3, 0),
        ]

        self.assertEqual(get_availability_summary(stock), {"items": [
            {"sku": "BOOK", "available": 0},
            {"sku": "CARD", "available": 3},
            {"sku": "POSTER", "available": 9},
        ]})

    def test_empty_stock_returns_empty_summary(self):
        self.assertEqual(get_availability_summary([]), {"items": []})

    def test_warehouse_view_retains_local_availability_and_order(self):
        stock = [
            StockPosition("East", "POSTER", 11, 2),
            StockPosition("West", "POSTER", 5, 2),
            StockPosition("East", "BOOK", 2, 3),
        ]

        self.assertEqual(get_warehouse_availability(stock, "East"), {"items": [
            {"sku": "POSTER", "available": 9},
            {"sku": "BOOK", "available": 0},
        ]})
