# Accounts and subscriptions

Create an account from the home page and sign in using the same installation and port. Guests can use the public interviews, imports and the configured AI provider. Signing in on either plan unlocks Python inventory transfers, TypeScript product search and Java delivery estimates. The catalog lists these tickets for guests, and opening one requires an account. Working files and test progress are saved in browser storage under the current guest or account profile. Pro members can also save and restore an account-backed checkpoint for each exercise. A checkpoint contains the working copy and belongs to the signed-in account.

The service stores accounts in `accounts.sqlite3` inside `LAB_DATA_DIR` (default `.lab-data/`). It salts and hashes passwords with PBKDF2-HMAC-SHA256. Opaque session tokens expire after 30 days. The database stores token hashes. The HttpOnly, SameSite=Lax cookie supports returning to the local site from Checkout. Logging out revokes the session. The service rate-limits repeated login attempts. This release provides local password authentication without email verification or password recovery.

## Enable paid subscriptions

Configure a recurring Stripe Price and enable the customer billing portal in your Stripe account. Start with Stripe test mode. Set the following variables in the environment that runs the Python server.

| Variable | Value |
| --- | --- |
| `LAB_STRIPE_SECRET_KEY` | The server-side Stripe key for the intended mode |
| `LAB_STRIPE_PRICE_ID` | The recurring Price ID in that same mode |
| `LAB_STRIPE_PRICE_LABEL` | The matching amount, currency and billing interval to display |
| `LAB_STRIPE_RETURN_ORIGIN` | The exact loopback origin used to open the workbench, including port |

The configured Price ID determines the charge. Keep the displayed label in sync when changing prices. The app displays checkout availability from the server. Visiting the home page or signing up creates no subscription.

When a member chooses Pro, the service creates or reuses a Stripe-hosted Checkout session tied to that account. After payment it checks the session and subscription with Stripe, including ownership, price, status and billing period, before granting checkpoint access. Members manage subscriptions in Stripe's hosted billing portal. A return URL alone grants no entitlement. Service tests use Stripe fixtures and make no payments.

Billing and lab sign-in are separate from the workstation's AI-provider connection. The built-in local server is designed for a trusted workstation.
