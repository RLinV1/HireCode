def public_profiles(records):
    return [
        {
            "display_name": record["display_name"],
            "department": record["department"],
        }
        for record in records
        if record.get("directory_opt_in") is True
    ]
