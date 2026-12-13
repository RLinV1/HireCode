# Room availability API

A facilities coordinator reports that the room calendar rejects back-to-back reservations. Fix the conflict check used by `GET /rooms/{room}/availability?start=HH:mm&end=HH:mm`.

## Current API contract

The endpoint returns a JSON object with one boolean, `available`. It checks same-day local times against the requested room's schedule. Cedar has a booking from 10:00 to 11:00. Birch has one from 13:00 to 14:00. A malformed time or an interval whose end is at or before its start returns HTTP 400 with `{"error":"invalid_request"}`.

## Acceptance criteria

- Booking intervals are half-open. They include the start and exclude the end.
- Cedar is available from 09:30 to 10:00 and from 11:00 to 11:30.
- Partial overlaps, contained intervals, and identical intervals remain unavailable.
- Room filtering, validation, and the response format stay consistent.

## Run locally

Use Java 17+ and Maven 3.9+. Run `mvn -B -ntp test` from this directory, or start the server on port 8080 with `mvn spring-boot:run`. The starter fails the MockMvc test for adjacent intervals. Start with `BookingController` and follow the availability check to the overlap predicate.
