# Checkout event contract

**Finalized for Stage 2 by Bilgehan Yıldırım. Wire version 0.1 retained**:
the three Stage 1 JSON examples and live events remain compatible.
POST `/api/v1/events`, Content-Type `application/json`.

| Field | Accepted value |
| --- | --- |
| schema_version | "0.1" |
| event_id | 1–100 ASCII letters/digits/underscore/hyphen. Live UUIDs and fixed Stage 1 IDs accepted; synthetic only. |
| occurred_at | ISO 8601 timestamp with timezone. Historical samples accepted; not outage-duration input. |
| source | "checkout-simulator" |
| operation | "payment" |
| synthetic | Boolean true; not 1/string |
| scenario | success, user_error, systemic_error; evaluation label, excluded from classifier input |
| status | succeeded or failed; independent of ingestion acknowledgement |
| amount_minor | Strict integer 0–100,000,000; must equal server-priced sum |
| currency | "TRY"; minor unit is kuruş |
| items | 1–4 unique products, no duplicate rows |
| error | Required null on success, object on failure |
| delivery_option | standard or pickup; defaults to standard when absent, both free |

Item: `product_id`, strict integer `quantity` 1–10, strict integer
`unit_price_minor` matching the server catalog:
headphones **249900**, lamp **159900**, speaker **129900**, keyboard **189900**.
Catalog owner: backend/models.py. Tampered prices/totals are rejected.
Error: `code` matching `[A-Z][A-Z0-9_]{0,63}`, `message` string ≤1000 chars,
strict integer `http_status` 400–599 (gateway status, not ingestion status).
Unknown fields at every level are rejected. Never submit personal/card data,
PINs, tokens, customer identifiers or credentials.

## Outcomes and masking

| Scenario | Status | Example code | Gateway HTTP |
| --- | --- | --- | --- |
| success | succeeded | null error | omitted |
| user_error | failed | INSUFFICIENT_FUNDS | 402 |
| systemic_error | failed | GATEWAY_TIMEOUT | 504 |

Scenario success must have succeeded status/null error; failure scenarios require
failed status/error. Failure **codes are not validated against scenario labels**:
unknown codes remain possible and classification cannot infer from test ground truth.
Messages are discarded as `[REDACTED]`; unrecognized codes become `UNKNOWN_ERROR`
before storage/classification. See the classifier contract for the safe-code list.

## Durable delivery and retries

`frontend/storefront/transport.mjs` preserves `async submitEvent(event)`.
Same-origin POST, 5-second timeout. Resolve only for successful HTTP status and
boolean `accepted:true`, same event_id, `mode:"api"`. HTTP/network/timeout errors,
bad JSON or malformed receipts reject. The UI offers manual retry with the same ID;
there is no mock fallback, automatic retry or durable offline queue.

201 means masked event, classification and any incident committed atomically.
Same ID + identical sanitized content → 200, duplicate true, same sequence/incident.
Same ID + different sanitized semantics → 409. Changes only to discarded messages
or unknown-code text do not create a conflict. Concurrent retries cannot duplicate
records. A new payment attempt gets a new ID; delivery retry retains its old ID.
Failed payments are valid stored events. Successful simulation locks the bag even
if delivery fails; delivery retry remains available.

Unchanged examples: `examples/success.json`, `examples/user-error.json`,
`examples/systemic-error.json`. Tests exercise all three fixed historical samples.
See [API](api-contract.md) for receipts, limits and errors.
