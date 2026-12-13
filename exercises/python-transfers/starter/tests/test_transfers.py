import unittest

from transfers.models import InvalidTransfer, Receipt, RequestConflict
from transfers.routes import post_transfer
from transfers.service import TransferService


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.service = TransferService({("east", "lamp"): 12, ("west", "lamp"): 2})
        self.payload = {
            "request_id": "move-1",
            "source": "east",
            "destination": "west",
            "sku": "lamp",
            "quantity": 4,
        }

    def balances(self):
        return self.service.on_hand("east", "lamp"), self.service.on_hand("west", "lamp")

    def test_moves_stock_and_returns_receipt(self):
        receipt = post_transfer(self.service, self.payload)
        self.assertEqual(receipt, Receipt("move-1", 8, 6))
        self.assertEqual(self.balances(), (8, 6))

    def test_retry_returns_original_receipt_after_stock_changes(self):
        original = post_transfer(self.service, self.payload)
        post_transfer(self.service, dict(self.payload, request_id="move-2", quantity=5))

        self.assertEqual(self.balances(), (3, 11))
        self.assertEqual(post_transfer(self.service, self.payload), original)
        self.assertEqual(self.balances(), (3, 11))

    def test_immediate_retry_moves_stock_only_once(self):
        original = post_transfer(self.service, self.payload)
        self.assertEqual(post_transfer(self.service, self.payload), original)
        self.assertEqual(self.balances(), (8, 6))

    def test_conflicting_request_cannot_change_stock(self):
        post_transfer(self.service, self.payload)

        with self.assertRaises(RequestConflict):
            post_transfer(self.service, dict(self.payload, quantity=2))
        self.assertEqual(self.balances(), (8, 6))

    def test_insufficient_stock_does_not_reserve_id(self):
        with self.assertRaises(InvalidTransfer):
            post_transfer(self.service, dict(self.payload, quantity=13))

        self.assertEqual(self.balances(), (12, 2))
        self.assertEqual(post_transfer(self.service, self.payload), Receipt("move-1", 8, 6))

    def test_rejects_invalid_transfer_details(self):
        for overrides in (
            {"request_id": ""},
            {"sku": ""},
            {"destination": "east"},
            {"quantity": True},
            {"quantity": 0},
            {"quantity": -1},
        ):
            with self.subTest(overrides=overrides), self.assertRaises(InvalidTransfer):
                post_transfer(self.service, dict(self.payload, **overrides))

        self.assertEqual(self.balances(), (12, 2))
        self.assertEqual(post_transfer(self.service, self.payload), Receipt("move-1", 8, 6))
