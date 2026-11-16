# Stage 4 Handoff: n8n Incident Routing, Alerts & Notification Tracking

## Overview
This workflow (`workflows/stage4-incident-routing-alerts.json`) connects directly to the FastAPI backend (`GET /api/v1/incidents`) to poll, deduplicate, classify, and route checkout incidents, dispatch cost-tagged priority alerts to a test destination, and assign explicit notification statuses (`sent`, `suppressed`, `review_queued`).

## Workflow Architecture
1. **Schedule Trigger:** Polls the incident feed at configured intervals.
2. **HTTP Request (`GET /api/v1/incidents`):** Consumes existing incident payloads using cursor pagination (`after` and `limit=50`) with automatic retry-on-fail resilience.
3. **Deduplication (`Code in JavaScript`):** Persists `next_cursor` and seen `incident_id` keys in workflow static data (`$getWorkflowStaticData('global')`) to prevent duplicate notifications across polling cycles.
4. **3-Way Routing (`Switch`):**
   - `priority`: Systemic critical failures routed to **Send Priority Alert** (`POST` webhook payload tagged with `is_synthetic_event`, `is_financial_projection`, and backend `financial_estimate.total_loss_minor`) followed by **Mark Alert Sent** (`notification_status = "sent"`).
   - `suppress`: User-side failures routed to **Suppress User Error** (`notification_status = "suppressed"`), preventing critical infrastructure alert fatigue.
   - `review`: Low-confidence or unknown classifications routed to **Route to Manual Review** (`notification_status = "review_queued"`).

## Notification Status Persistence & Current Limitation
- Each workflow branch explicitly computes and outputs `notification_status` (`sent`, `suppressed`, or `review_queued`) alongside the incident metadata.
- **Current Limitation:** Because the current FastAPI backend exposes read/ingest endpoints (`GET /api/v1/incidents`, `POST /api/v1/events`) without a `PATCH` endpoint to mutate incident records, `notification_status` is maintained within n8n execution outputs and static deduplication state rather than persisted back into the backend database. Once a backend update endpoint is exposed, a single trailing `HTTP Request` node can persist these statuses directly for dashboard consumption.

## Planned Notification Channels Configuration
The exported workflow verifies end-to-end alert delivery using a credential-free HTTP webhook test destination (`https://webhook.site/YOUR_WEBHOOK_ID`). To connect production channels in n8n without modifying the routing logic, attach or replace **Send Priority Alert** with credentialed nodes:
- **Slack:** Native **Slack** node (`Send a Message`) using n8n `Slack OAuth2 / Webhook` credentials targeting `#ops-incidents`.
- **Email:** **Send Email (SMTP)** node configured with `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, and `SMTP_PASS` via n8n Credentials.
- **SMS:** **Twilio** node (`Send an SMS`) configured with `TWILIO_ACCOUNT_SID` and `TWILIO_AUTH_TOKEN` via n8n Credentials.

## Environment & Reproduction Steps
1. Start the FastAPI backend locally at `http://127.0.0.1:8000`.
2. Start n8n locally (`npx n8n`) and open `http://localhost:5678`.
3. Import `workflows/stage4-incident-routing-alerts.json`.
4. Open **Send Priority Alert** and replace `https://webhook.site/YOUR_WEBHOOK_ID` with your active test webhook URL.
5. Click **Execute** (or **Publish**) to run the workflow and verify alert delivery.
