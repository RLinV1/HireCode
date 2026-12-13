# Support ticket service
TypeScript 5.7 / Node 20+. `createTicket` models the existing route handler and receives a log sink so tests can capture serialized records. Logging policy: exactly `requestId`, `route` (the static route template), and `status`. Bodies and arbitrary request fields must never be logged. Use synthetic values in tests.

Ticket: the shared logger currently emits fields beyond this contract. Make it an allowlist so future request properties remain private. Preserve the 201 response and body.

Prepare: `npm install --ignore-scripts --no-audit --no-fund`. Run: `npm test` (compiles actual TypeScript then runs Node's test runner). Diagnostic: `npm run diagnostic`; starter output contains a synthetic private marker. The public logging-contract tests intentionally fail in the starter.
