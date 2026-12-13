# Ticket API
Java 17+, Maven 3.9+, Spring Boot 3.5.3. Run tests: `mvn -B -ntp test`; run server: `mvn spring-boot:run` (port 8080).

Existing `GET /tickets?page=0&size=2` returns `{items,total,page,size}`, ordered by ascending ID. Defaults: page 0, size 2. Page must be >= 0, size 1..100. Invalid query values return 400 with JSON `{error:"invalid_request"}`. The repository seeds five tickets with alternating OPEN/CLOSED statuses.

Ticket: add optional `status=OPEN` or `status=CLOSED` using TicketStatus. Apply filtering before pagination; total counts matching tickets. Unfiltered behavior must stay unchanged. Unknown (or empty) status must follow the 400 convention.

Baseline diagnostic: run the service and request `/tickets?status=OPEN&size=2`. Starter ignores status and returns IDs 1,2 with total 5; expected IDs 1,3 with total 3. The unfiltered JUnit/MockMvc tests pass; the two status-filter tests intentionally fail in the starter. Stop the development server after inspection.
