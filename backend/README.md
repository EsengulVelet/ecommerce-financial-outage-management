# Backend

FastAPI + Pydantic + SQLite. Python **3.11+**; Node **20+** for JavaScript checks.
All payments/incidents are synthetic. The default classifier is a local scikit-learn
LogisticRegression model trained from synthetic allowlisted examples; it needs no
API key or external model download. Install dependencies from `backend/requirements.txt`.

## Run from repository root

PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

macOS/Linux: use `.venv/bin/python` instead.
Open <http://127.0.0.1:8000/frontend/storefront/> and <http://127.0.0.1:8000/docs>.
Use FastAPI instead of `python -m http.server`: frontend and API share an origin.
No frontend packages, payment service or database server required. Ctrl+C stops it.

## Configuration and storage

Optional OS variable `OUTAGE_DB_PATH`, default absolute
`backend/data/outage.sqlite3` under this checkout. Relative configured paths resolve
against the process working directory. PowerShell override:
`$env:OUTAGE_DB_PATH = 'C:/path/to/demo.sqlite3'`.
Example: `backend/.env.example`; .env files are **not** auto-loaded.

Optional OS variable `OUTAGE_ALLOWED_HOSTS` adds comma-separated host names to the
default allowlist (`127.0.0.1`, `localhost`, `testserver`). Use it only for local
integrations such as n8n in Docker: `$env:OUTAGE_ALLOWED_HOSTS = 'host.docker.internal'`,
and start uvicorn with `--host 0.0.0.0` only on a trusted machine, since there is no authentication.

`.mjs` files are served as `text/javascript` regardless of the Windows registry,
so the plain uvicorn command works on Windows too.

Startup creates directories and schema v1 (`PRAGMA user_version=1`).
The events table holds a monotonic sequence, unique ID, sanitized-content hash,
masked event/classification JSON, incident JSON and receipt timestamp. One transaction
commits all results before acknowledgement; WAL mode, parameterized queries and a
10-second database lock timeout are used. Operational storage failures return 503.
Retry with the same ID. Restarts retain records. Stop the server before a database
backup; for a fresh demo, use a new database path. Runtime files are Git-ignored.

SQLite is a reproducible local choice. PostgreSQL/Supabase/Redis remain deployment
options, not implemented components. Persistence is isolated in `storage.py`.

## Local security and privacy boundary

No authentication for this single-user loopback demo; bind to **127.0.0.1**.
No credentials in browser code. Allowed hosts: localhost/127.0.0.1 plus TestClient's
testserver, extended only by `OUTAGE_ALLOWED_HOSTS`. Browser Origin must exactly match the HTTP host, no CORS grants.
POST requires JSON, maximum **16 KiB** of received bytes, including chunked bodies.
Browser timeout: 5 seconds, manual retry only; the timed-out request may have committed.

Unknown fields, including customer/card objects, are rejected without echoing values.
Free-text error messages become `[REDACTED]`; unrecognized error codes become
`UNKNOWN_ERROR` **before storage and inference**. No raw body/message or provider
exception is logged. Use `--no-access-log`. The classifier gets only operation,
status, safe code and gateway HTTP status, never scenario labels, IDs, cart or raw text.
IDs and product choices must remain synthetic. This is an allowlist design, not a
general PII detector or certification. Deployment needs authentication, rate limits,
HTTPS, request timeouts, retention and explicit data review outside this local scope.

## Checks

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v
node --test frontend/storefront/domain.test.mjs frontend/storefront/transport.test.mjs
node --check frontend/storefront/app.mjs
```

Tests use temporary databases, not the demo database. httpx is a testing dependency.
See contracts for [events](../docs/contracts/event-contract.md),
[API](../docs/contracts/api-contract.md), [financial assumptions](../docs/contracts/financial-model.md)
and [classifier/incident interfaces](../docs/contracts/incident-contract.md).
