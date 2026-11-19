# Stage 5 Dashboard Handoff

The dashboard reads the payment summary, system health, and incidents from the existing FastAPI app. Open http://127.0.0.1:8000/frontend/dashboard/index.html after starting the backend. Estimated losses come from the backend and are displayed in the incident currency.

## Local demo

1. In PowerShell, from the project root, run `python -m venv .venv` and `.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt`.
2. Start the backend with `.\.venv\Scripts\python.exe -c "import mimetypes; import uvicorn; mimetypes.add_type('text/javascript', '.mjs'); uvicorn.run('backend.main:app', host='127.0.0.1', port=8000, access_log=False)"`. The explicit MIME type supports Windows environments that otherwise serve modules as plain text.
3. Start a local n8n instance and import `workflows/stage4-incident-routing-alerts.json`. Set **Send Priority Alert** to a test webhook you control and publish the workflow. The schedule polls every 10 seconds. n8n 2.35.7 was used in verification.
4. Open http://127.0.0.1:8000/frontend/storefront/. Add a product and simulate a payment. Refresh the dashboard after the workflow runs. Successful payments increment the summary. Failed payments also appear in the incident table.
5. To reproduce an ambiguous event, submit the systemic-error example to `POST /api/v1/events` with a fresh event ID and `error.http_status` set to `401`.

## Scheduled run results

Measured with a separate SQLite database and a loopback test receiver on 19 November 2026. Ingestion timings are client-observed HTTP round trips.

| Scenario | Ingestion | Result |
| --- | ---: | --- |
| User error | 53 ms | Suppressed |
| Successful payment | 32 ms | No incident created |
| Ambiguous error | 24 ms | Queued for review |
| System error | 37 ms | Sent, with an estimated loss in the payload |

The receiver recorded the system alert 2.72 seconds after the synthetic event timestamp. All four requests met the 500 ms local ingestion target, and the test alert met the 30-second target in this run. All 15 backend unit tests passed.

## Interfaces and limits

n8n writes the outcome using `PATCH /api/v1/incidents/{incident_id}/notification`. The dashboard reads that status from the incident list. Existing events show **Status unavailable** until a workflow processes them. Refresh the page to fetch current values. Use **Load more** to fetch additional incident pages. The local benchmark does not measure delivery to Slack, email, or SMS.
