from .export import public_profiles
from .roster import staff_cards


def get_public_directory(records):
    return {"profiles": public_profiles(records)}


def get_staff_cards(records):
    return {"cards": staff_cards(records)}
