# Delivery estimate API

Customers are seeing weekend arrival dates for packages that travel only on weekdays. Fix the estimate returned by `GET /delivery/estimate?shipDate=2026-01-09&businessDays=1`.

The endpoint takes an ISO date and a nonnegative whole number of transit days. It returns HTTP 200 with a JSON object such as `{"deliveryDate":"2026-01-12"}`. An invalid date or negative day count returns HTTP 400 with `{"error":"invalid_request"}`.

## Acceptance criteria

- For a positive day count, count Monday through Friday starting on the day after the ship date. Saturday and Sunday never consume a transit day.
- Friday plus one business day and Saturday plus one business day both land on Monday.
- Zero business days returns the ship date unchanged, including Saturdays and Sundays.
- Use weekdays only. Holidays have no special handling.

## Run locally

Use Java 17+ and Maven 3.9+. Run `mvn -B -ntp test` from this directory or start the API on port 8080 with `mvn spring-boot:run`. The starter fails the weekend estimates. Start in `DeliveryController` and follow its calendar call.
