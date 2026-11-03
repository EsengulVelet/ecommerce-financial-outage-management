# Classifier seam and incident output v1.0

## Stage 3: Alperen's adapter

backend/classifier.py defines Classifier protocol:
`classify(ClassifierInput) -> Classification`.
Inject via `create_app(classifier=YourClassifier())`.
The default is a local scikit-learn LogisticRegression model trained on synthetic,
allowlisted categorical feature rows. It reports provider `sklearn-logreg-v1`, is_mock:false,
and the maximum class probability as confidence. The older MockClassifier remains
available for explicit test injection only.

Only this object reaches inference:

```json
{"operation":"payment","status":"failed","error_code":"GATEWAY_TIMEOUT","http_status":504}
```

No raw event, scenario ground truth, basket, IDs, timestamp, customer or free text.
Before storage/inference messages become [REDACTED], unknown codes UNKNOWN_ERROR.
Safe codes: INSUFFICIENT_FUNDS, INVALID_PIN, GATEWAY_TIMEOUT, INTERNAL_SERVER_ERROR,
SERVICE_UNAVAILABLE. Extending free text requires a privacy design and tests.

Required result:

```json
{"category":"systemic","confidence":0.0,"provider":"stage2-rules-v1","is_mock":true,"reason_code":"known_system_error"}
```

category systemic|user|unknown; confidence finite 0–1; provider 1–64 letters/digits/
underscore/dot/hyphen; is_mock boolean. reason_code:
known_system_error|known_user_error|no_error|unrecognized_error|ambiguous_result|classifier_failure.
No unknown fields or raw provider text. Dict outputs are validated too.
Exceptions/invalid results become unknown, confidence 0, provider fallback,
is_mock:false, reason_code classifier_failure; false does not mean real inference
succeeded. The local model abstains as unknown below its 0.65 confidence threshold;
known but conflicting signals use `ambiguous_result`. The adapter makes no remote
inference calls, so remote provider timeouts and retries do not apply.

Classification is synchronous during ingestion; no queue, reclassification API
or provider timeout wrapper is claimed in Stage 2. Retries of committed IDs use
saved results. The legacy mock remains injectable for tests. Success →
unknown/no_error and no incident.

## Stage 4: Elif's polling interface

GET /api/v1/incidents?after=0&limit=50 returns immutable failed-event outputs
ordered by server ingestion sequence. Example item:

```json
{
  "sequence":1,
  "schema_version":"1.0",
  "incident_id":"inc_example-systemic_error-001",
  "event_id":"example-systemic_error-001",
  "created_at":"2026-10-31T10:00:00+00:00",
  "occurred_at":"2026-10-29T10:00:00Z",
  "status":"open",
  "synthetic":true,
  "classification":{
    "category":"systemic","confidence":0.0,"provider":"stage2-rules-v1",
    "is_mock":true,"reason_code":"known_system_error"
  },
  "route":"priority",
  "currency":"TRY",
  "observed_at_risk_minor":409800,
  "financial_estimate":{
    "model_version":"stage2-v1","currency":"TRY","estimated_lost_orders":"30.00",
    "revenue_loss_minor":6000000,"sla_penalty_minor":50000,"total_loss_minor":6050000,
    "assumptions":{
      "currency":"TRY","aov_minor":200000,"visits_per_minute":"100",
      "baseline_conversion":"0.03","incident_conversion":"0","duration_minutes":"10",
      "affected_fraction":"1","sla_grace_minutes":"5","sla_penalty_minor_per_minute":10000
    },
    "is_projection":true
  },
  "notification_status":"not_implemented"
}
```

Envelope: {items:[...],next_cursor:1}. Gaps are normal (successes have no incident).
Save cursor after processing; deduplicate delivery by incident_id across retries/
crashes. Historical events still get new ingestion sequences. No push webhook,
notification sender/acknowledgement, resolution/update API yet. Stage 4 owns durable
delivery state and may extend the contract. No credentials in outputs.

| Category | route | Estimate | Consumer |
| --- | --- | --- | --- |
| systemic | priority | Backend projection + assumptions | Cost-tagged test alert, visibly synthetic/mock/projected |
| user | suppress | null | Suppress critical infrastructure alerts |
| unknown/failure | review | null | Explicit review path, no zero-loss claim |

Observed basket exposure is systemic failed basket amount, 0 otherwise, not
confirmed loss. "open" labels an immutable event record, not measured ongoing
outage. Never accumulate overlapping projections. Notification status remains
not_implemented until Stage 4. Stage 5 consumes APIs and backend calculations.
