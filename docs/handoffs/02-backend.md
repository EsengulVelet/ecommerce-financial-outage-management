# Stage 2 handoff — Backend, storage and financial model

**Owner:** Bilgehan Yıldırım

**Next owner:** Alperen Senyücel

**Branch:** `feat/02-bilgehan-backend-financial-model`

**Date:** 2026-10-31
**Status:** Implemented and locally verified; prepared for branch delivery. Team review and merge remain pending. Stage 3 starts after team acceptance/merge.

## Project intent and Stage 1 acceptance

The platform links technical failures with business impact so infrastructure
incidents can be prioritized using explicit financial assumptions. User mistakes
must not become critical outage alerts, and unknown cases require review rather
than a confident guess. The storefront remains a synthetic test source.

The existing Stage 1 checkout was retained, including its cart, scenario controls,
event inspector, successful-order lock and manual delivery retry. The checkout was
clean on the requested branch and current main was an ancestor. The original five
Stage 1 Node tests passed before integration. Browser checks then demonstrated all
three outcomes and retained-cart/success-lock behavior against the real API.

## Delivered and acceptance evidence

| Stage 2 responsibility | Implementation/evidence |
| --- | --- |
| Finalize event contract from Stage 1 | Wire 0.1 retained; unchanged three JSON examples accepted in tests; strict totals/server catalog validation |
| FastAPI ingestion/validation/storage | /api/v1/events, body limits, validation errors without echoed input, atomic SQLite commit |
| Mask before classification | Reject unknown fields, discard free-text messages and unknown code text; narrow classifier input without scenario label |
| Storefront integration | submitEvent posts to same-origin API, checks acknowledgement, times out after 5 seconds, retries retain ID |
| Financial risk model | Decimal scenario projection, AOV/traffic/conversion/affected share/duration/SLA assumptions and reproducible normal/promotion samples |
| Dashboard endpoints | Events/detail, incidents/detail, all-time summary, financial assumptions, service/storage health |
| Replaceable classifier | Classifier protocol, injected adapter, explicit rule-based mock, validation/failure-to-review behavior |
| Stage 4 output | Versioned incident payload, priority/suppress/review routes, polling cursor, deduplication guidance |

## Run and interfaces

Follow [backend setup](../../backend/README.md) from the repository root.
The API initializes SQLite on startup. Start FastAPI on 127.0.0.1:8000 and open
`/frontend/storefront/`; do not use the former static-only HTTP server for delivery.
Configuration and database details are in backend/README.md and .env.example.

- [Input contract](../contracts/event-contract.md)
- [API requests, responses, limits and errors](../contracts/api-contract.md)
- [Financial formula, inputs and sample results](../contracts/financial-model.md)
- [Alperen classifier seam and Elif incident payload](../contracts/incident-contract.md)

Alperen replaces `MockClassifier` by injecting an adapter into `create_app`.
Only masked ClassifierInput is provided; never include evaluation scenario in the
model prompt. Existing committed IDs return saved classification even after an
adapter change; use a new synthetic event ID to evaluate a new attempt.

## Executed verification

Environment: Windows, Python 3.11.9, Node 24.15.0, FastAPI 0.139.0,
Pydantic 2.13.4, uvicorn 0.51.0, httpx 0.28.1.

```powershell
python -m unittest discover -s backend/tests -v
node --test frontend/storefront/domain.test.mjs frontend/storefront/transport.test.mjs
node --check frontend/storefront/app.mjs
```

**13 Python tests and 7 JavaScript tests passed; JS syntax check passed.**
Python checks cover all Stage 1 fixtures/routes, persistence across app restart,
conflicting ID rejection, 12 concurrent deliveries producing one record, price and
quantity tampering, masking before inference/storage/readback, unknown errors,
provider exception/invalid output fallback, financial normal/promotion/zero/rounding
cases, pagination/empty/404 states, host/origin/JSON/size/chunked limits, shared
catalog parity and storage failure without acknowledgement. JS checks cover domain
behavior plus failed-payment POST, retry ID preservation, HTTP/network/receipt
failures and timeout cancellation. Test databases are temporary.

Real browser checks against uvicorn:

- User error: declined result, bag preserved, API acknowledgement, stored user/suppress record.
- Systemic error: unavailable result, bag preserved, API acknowledgement, stored systemic/priority record.
- Success: confirmation, API acknowledgement, disabled repeated-payment action.
- New order resets cart, fresh ID on new attempt.
- Server stopped: delivery failed/retry visible, success outcome and lock preserved.
- Server restarted: Retry event delivery accepted with **unchanged** ID
  `3db8c7d6-b3e1-4655-bac5-399c1122f3c8`; read API confirmed persisted sequence 5.
- Updated UI shows Backend API and acknowledgement explicitly says persisted.

The demo database contains only synthetic browser verification events and is
Git-ignored. Production performance/ingestion SLA/alert latency were **not measured**.
TestClient emits an upstream Starlette/httpx deprecation warning; tests pass and
no warning is suppressed. Network permission was necessary for Windows asyncio's
local socket initialization in this execution environment.

## Financial check

Defaults: AOV 200000 kuruş, 100 visits/min, 0.03 baseline conversion, zero incident
conversion, 10 minutes, affected share 1, 5-minute SLA grace, 10000 kuruş/excess min.
Result: 30 expected lost orders, 6000000 revenue minor + 50000 SLA minor = **6050000
kuruş (TRY 60,500)**. At 300 visits/min: **18050000 kuruş (TRY 180,500)**.
These are illustrative projections, not observed losses. Do not sum overlapping
per-event outage projections. Business/finance interviews were not available;
calibration findings are not claimed.

## Remaining stages and limits

- Stage 3 owns real AI/ML evaluation, provider timeout handling and ambiguity.
- Stage 4 owns n8n notifications, durable delivery status and test destination checks.
- Stage 5 owns dashboard UI, full chain verification and measured latency/MTTD/MTTR.
- No real payments, external provider calls, alerts, authentication, PostgreSQL,
  Redis, resolution lifecycle, aggregate outage detection or deployment added here.
- SQLite is the implemented local persistent store, not a claim of production scale.
- Local single-user loopback only; review authentication, rate limits, retention and
  transport security before any external deployment.
- Incoming error messages are discarded rather than retained for future model work;
  adding free-text inference requires an explicit masking design.
- Incident status open is an immutable failed-event record, not a live outage timer.
- Team review/acceptance and merge remain pending; branch publication does not imply acceptance.
