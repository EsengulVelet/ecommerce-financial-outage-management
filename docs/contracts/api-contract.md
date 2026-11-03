# API v1

Base <http://127.0.0.1:8000>; interactive schemas `/docs`, OpenAPI `/openapi.json`.
Read endpoints expose masked data. No authentication for loopback demo; no CORS,
cookies or browser secrets. Run with `--no-access-log`.

## Reproduce with existing sample

PowerShell, repository root, server running:

```powershell
$body = Get-Content docs/contracts/examples/systemic-error.json -Raw
Invoke-RestMethod http://127.0.0.1:8000/api/v1/events -Method Post -ContentType 'application/json' -Body $body
Invoke-RestMethod http://127.0.0.1:8000/api/v1/events/example-systemic_error-001
Invoke-RestMethod http://127.0.0.1:8000/api/v1/incidents/inc_example-systemic_error-001
```

First response (sequence depends on existing data):

```json
{"accepted":true,"event_id":"example-systemic_error-001","mode":"api","duplicate":false,"sequence":1,"incident_id":"inc_example-systemic_error-001"}
```

First insert 201; repeated POST 200, duplicate true. Successful payments have
incident_id null. Failed payments still have accepted true.

| Method/path | Input and output |
| --- | --- |
| GET /health | Storage query, status, schema version, active classifier provider, notifications not_implemented; DB failure 503 |
| POST /api/v1/events | [Event contract](event-contract.md), receipt above |
| GET /api/v1/events?after=0&limit=50 | {items:[{sequence,event,classification,received_at}],next_cursor} |
| GET /api/v1/events/{event_id} | {sequence,event,classification,received_at}; 404 if absent |
| GET /api/v1/incidents?after=0&limit=50 | {items:[{sequence,...incident}],next_cursor}; includes suppress/review |
| GET /api/v1/incidents/{incident_id} | {sequence,...incident}; 404 if absent |
| GET /api/v1/dashboard/summary | All-time counts and observed basket exposure |
| GET /api/v1/financial/assumptions | Effective baseline assumptions |
| POST /api/v1/financial/estimate | Assumption overrides; deterministic result, no persistence/baseline update |

Lists: ascending server ingestion sequence, after exclusive ≥0, limit 1–200.
Save next_cursor only after a whole page is processed. Empty output has items []
and the input cursor. No deletion/update/incident resolution endpoint in Stage 2.
Stage 4 polling consumers must deduplicate delivery by incident_id.

Summary after three Stage 1 examples:

```json
{"counts":{"events":3,"succeeded":1,"failed":2,"systemic":1,"user":1,"unknown":1},"currency":"TRY","observed_at_risk_minor":409800,"projection_totals_additive":false}
```

Success has unknown/no_error classification but **no incident or review request**.
Classification counts cover all events. Exposure is unique systemic failed basket
value, not actual lost revenue. Projection totals may overlap and must not be summed.
No measured uptime, MTTD/MTTR or SLA achievement; health is service/storage status only.

## HTTP errors

| Status | Meaning |
| --- | --- |
| 400 | Untrusted host |
| 403 | Browser Origin differs from local HTTP host |
| 404 | Resource missing |
| 409 | ID already used with different sanitized content |
| 413 | More than 16 KiB received body, including chunked |
| 415 | POST Content-Type not application/json |
| 422 | Bad JSON/schema/range/unknown fields/catalog mismatch |
| 503 | Storage unavailable; retry retaining ID |

Error object has detail. Validation adds errors:[{type:"..."}], omitting input,
locations and messages that could include personal data. Provider errors are saved
as unknown/review, without raw exception or confident guess. Browser timeout 5 sec,
no automatic retry. The local server must stay on 127.0.0.1.

Implementation references: [FastAPI tests](https://fastapi.tiangolo.com/tutorial/testing/),
[lifespan tests](https://fastapi.tiangolo.com/advanced/testing-events/),
[Pydantic strict mode](https://docs.pydantic.dev/latest/concepts/strict_mode/).
