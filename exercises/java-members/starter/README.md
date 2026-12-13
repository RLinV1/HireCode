# Team directory API

The directory's security review approved a public schema for `GET /teams/{team}/members`. Enforce that schema at the HTTP boundary by mapping each repository record to a typed public response DTO.

## Approved response

The endpoint returns HTTP 200 and an array of members from the requested team, in repository order. Each entry has exactly the three fields shown below. All records and planning labels in this exercise are synthetic.

```json
[
  {"id": 1, "displayName": "Avery Chen", "role": "Engineer"},
  {"id": 3, "displayName": "Sam Rivera", "role": "Designer"}
]
```

## Acceptance criteria

- Only `id` (number), `displayName` (string), and `role` (string) appear in each entry.
- The internal member record retains the team and planning metadata used by the application.
- Teams without members receive HTTP 200 with an empty JSON array.

## Run locally

Use Java 17+ and Maven 3.9+. Run `mvn -B -ntp test` from this directory, or start the server on port 8080 with `mvn spring-boot:run`. The starter fails the strict JSON contract test. Start in `MemberController` and trace the type that Spring serializes.
