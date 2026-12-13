from copy import deepcopy
import unittest

from directory.routes import get_public_directory, get_staff_cards


def staff_record(name, department="Education", **extra):
    return {
        "display_name": name,
        "department": department,
        "staff_room": "Studio 4",
        **extra,
    }


class DirectoryTests(unittest.TestCase):
    def test_only_affirmative_consent_is_accepted(self):
        records = [
            staff_record("Legacy Record"),
            staff_record("Confirmed", directory_opt_in=True),
            staff_record("Declined", directory_opt_in=False),
            staff_record("Pending", directory_opt_in=None),
            staff_record("Imported Text", directory_opt_in="yes"),
            staff_record("Imported Number", directory_opt_in=1),
        ]

        self.assertEqual(
            get_public_directory(records),
            {"profiles": [{"display_name": "Confirmed", "department": "Education"}]},
        )

    def test_missing_declined_and_non_boolean_consent_yield_empty_feed(self):
        records = [
            staff_record("Legacy Record"),
            staff_record("Declined", directory_opt_in=False),
            staff_record("Imported Text", directory_opt_in="yes"),
            staff_record("Imported Number", directory_opt_in=1),
        ]

        self.assertEqual(get_public_directory(records), {"profiles": []})

    def test_public_fields_are_explicit_and_records_stay_intact(self):
        record = staff_record(
            "Indigo Brook", "Exhibitions",
            directory_opt_in=True, staff_badge_color="green",
        )
        original = deepcopy(record)

        profiles = get_public_directory([record])["profiles"]

        self.assertEqual(profiles, [{
            "display_name": "Indigo Brook", "department": "Exhibitions",
        }])
        profiles[0]["department"] = "Changed by caller"
        self.assertEqual(record, original)

    def test_public_export_keeps_eligible_records_in_input_order(self):
        records = [
            staff_record("Juniper Stone", "Exhibitions", directory_opt_in=True),
            staff_record("Cedar Marsh", directory_opt_in=True),
        ]

        profiles = get_public_directory(records)["profiles"]

        self.assertEqual(
            [profile["display_name"] for profile in profiles],
            ["Juniper Stone", "Cedar Marsh"],
        )

    def test_staff_cards_keep_room_and_include_all_records(self):
        records = [
            staff_record("Juniper Stone", directory_opt_in=True),
            staff_record("Cedar Marsh", directory_opt_in=False),
        ]

        self.assertEqual(get_staff_cards(records), {"cards": [
            {"display_name": "Cedar Marsh", "department": "Education", "staff_room": "Studio 4"},
            {"display_name": "Juniper Stone", "department": "Education", "staff_room": "Studio 4"},
        ]})
