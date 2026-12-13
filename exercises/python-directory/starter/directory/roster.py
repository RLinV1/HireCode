def staff_cards(records):
    return [
        {
            "display_name": record["display_name"],
            "department": record["department"],
            "staff_room": record["staff_room"],
        }
        for record in sorted(records, key=lambda record: record["display_name"])
    ]
