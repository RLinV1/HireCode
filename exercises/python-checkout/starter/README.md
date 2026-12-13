# Checkout service
A small existing checkout API. `quote(payload)` is the route handler; the HTTP adapter can call this function directly. Prices and shipping use integer cents. Free shipping starts at a merchandise subtotal of 5,000 cents (inclusive); otherwise shipping is 499 cents. Empty or invalid item lists are rejected.

Ticket: a customer buying exactly $50 of merchandise was charged shipping. Trace the route to the shared policy, reproduce the issue with the boundary test, and fix the policy.

Run from this directory with Python 3.10+: `python -m unittest discover -s tests -v`.
The public boundary regression intentionally fails in the starter. Diagnostic: `python -m checkout.diagnostic` prints the quoted shipping at the three boundary values; the starter prints 499, 499, 0. Expected contract: 499, 0, 0.
