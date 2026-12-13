# Public staff directory export

The Community Arts Center keeps a small staff roster and wants to publish a directory feed on its website. The feed is behind a release gate and currently returns an empty list. Implement the agreed export contract before the feed is enabled.

- `directory.routes.get_public_directory(records)` returns `{"profiles": [...]}`.
- Include only records with `directory_opt_in` set to the Boolean `True`. Older records can omit the field. A string or integer in that field is not affirmative consent.
- Each public profile contains exactly `display_name` and `department`. A public projection should stay the same when a new staff-side field is added to the source record.
- Preserve the order of eligible records and leave the supplied records intact.
- `directory.routes.get_staff_cards(records)` is an existing caller for the staff view. Preserve its current response, including its room assignments and its name sort order.

Inputs are roster mappings. They always have a display name, a department, and a staff room assignment. The tests use fictional people and room assignments.

Run from this directory with Python 3.10 or newer.

```sh
python -m unittest discover -s tests -v
```

Several public export tests initially fail. The empty feed and staff view tests should already pass.
