# E-Commerce & Financial Outage Management

An incident response platform designed to connect technical outages in e-commerce systems with their financial impact. The project combines real-time telemetry, AI-assisted error classification, financial risk modeling, and automated response workflows.

> **Project status:** All five stages (storefront, backend and financial model, local error classifier, n8n incident routing, executive dashboard with notification status write-back) are merged into `main`. Financial figures are illustrative projections; performance figures below remain targets unless a handoff note records a measured result.

## Overview

Checkout failures, broken routes, server errors, and payment gateway timeouts can cause lost revenue and customer churn. Conventional infrastructure monitoring identifies technical failures but often lacks the business context needed to prioritize them.

This project aims to distinguish systemic technical failures from user-side mistakes, estimate the financial exposure of incidents, and deliver cost-aware alerts to engineering and business stakeholders.

## Planned capabilities

- **Event ingestion:** Receive transaction, login, and checkout events through webhook pipelines.
- **AI-assisted classification:** Separate systemic failures from user-side errors, such as incorrect PINs or insufficient balances, using structured classification results.
- **Financial impact estimation:** Model losses using average order value (AOV), conversion-rate changes, traffic, and SLA breach penalties.
- **Workflow orchestration:** Use n8n to route incidents, consume backend financial estimates, and trigger priority alerts through email, Slack, and SMS.
- **Executive dashboard:** Display estimated financial exposure, system health, SLA metrics, and business continuity indicators.
- **E-commerce test portal:** Simulate checkout flows and deliberately trigger errors for evaluation.

## Proposed architecture

```text
Mock E-Commerce Portal / Event Simulator
                  |
                  v
       Webhook Ingestion — FastAPI
                  |
                  v
     Sensitive Data Masking / Anonymization
                  |
                  v
       AI / ML Error Classification
                  |
                  v
     Backend Financial Estimation
                  |
                  v
       n8n Routing & Notifications
                  |
          +-------+--------+
          |                |
          v                v
  PostgreSQL /       Priority Notifications
    Supabase         Email / Slack / SMS
          |
          v
 Executive Dashboard
 Streamlit / Grafana
```

Redis is proposed for queueing or buffering where required. Final component choices and interfaces will be determined during implementation.

## Proposed technology stack

| Area | Proposed tools |
| --- | --- |
| Backend and ingestion | Python 3.10+, FastAPI, webhooks |
| E-commerce test portal | HTML5, CSS3, JavaScript ES6+ |
| Classification | OpenAI API with structured JSON outputs and/or scikit-learn |
| Workflow orchestration | Self-hosted n8n with Docker |
| Storage and buffering | PostgreSQL / Supabase, Redis |
| Executive dashboard | Streamlit / Grafana |
| Notifications | SMTP, Slack webhooks, Twilio SMS |

## Team and responsibilities

Implementation proceeds sequentially: **Esengül → Bilgehan → Alperen → Elif → Melike**. The assignments below reflect the current development plan.

| Stage | Team member | GitHub | Responsibility |
| --- | --- | --- | --- |
| 1 | Esengül Velet | [@EsengulVelet](https://github.com/EsengulVelet) | Storefront foundation, checkout simulator, synthetic event examples, and initial project structure. |
| 2 | Bilgehan Yıldırım | [@BilgehanYldrm](https://github.com/BilgehanYldrm) | Backend APIs, database, data masking, financial risk model, and storefront integration. |
| 3 | Alperen Senyücel | [@alperensnycl](https://github.com/alperensnycl) | AI / ML error classification and integration with the backend. |
| 4 | Elif Dönmez | [@elifdnmzz](https://github.com/elifdnmzz) | n8n workflow orchestration, incident routing, and notifications. |
| 5 | Melike Abdurrahmanoğlu | [@melike125-png](https://github.com/melike125-png) | Executive dashboard, final integration, and end-to-end verification. |

## Performance and evaluation targets

| Metric | Proposed target |
| --- | --- |
| Webhook ingestion latency | Below 500 ms |
| Cost-tagged alert generation | Within 30 seconds of incident onset |
| Detection and resolution | Evaluate mean time to detect (MTTD) and mean time to resolve (MTTR) |
| Classification quality | Measure classification accuracy and false alarms for user-side failures |
| Financial calibration | Evaluate assumptions under normal traffic and promotional traffic spikes |

These targets will be assessed with simulated events and documented evaluation scenarios.

## Research and business alignment

The project combines computer engineering with finance and business administration through:

- Research into event stream processing, low-latency telemetry, and AI-assisted root-cause classification.
- Review of outage loss estimation methods and the financial effects of detection and resolution time.
- Semi-structured interviews with business/finance faculty and e-commerce operations specialists to calibrate downtime tolerance, AOV assumptions, and SLA penalty models.
- Review of ISO 22301 business continuity practices and relevant PCI DSS, KVKK, and GDPR requirements.

Sensitive personal and payment data must be masked before AI inference. These standards and regulations are research and design considerations; this repository does not assert certification or verified compliance.

## Sequential development roadmap

Only one implementation stage is active at a time. Each owner delivers a working increment, documents it, and hands it over before the next owner starts development. Branch names and folders below are planned conventions; this roadmap does not imply that they already exist.

### Stage 1 — Storefront foundation and checkout simulator

**Owner:** Esengül Velet  
**Branch:** `feat/01-storefront-foundation`  
**Primary folders:** `frontend/storefront/`, `docs/contracts/`, `docs/handoffs/`

Build the web foundation before introducing backend and automation dependencies.

**Tasks**
- Establish the project folder structure and document local setup.
- Implement a product list, shopping cart, checkout form, and transaction result screens.
- Provide controlled scenarios for successful payment, user-side failure, and systemic failure.
- Use synthetic data and simulated payments.
- Define initial event examples with event ID, timestamp, operation type, error code, amount, and currency.
- Centralize event submission in one function so the backend can replace the mock implementation without rewriting the UI.

**Handoff acceptance**
- A teammate can run the storefront by following the setup instructions.
- All three scenarios can be demonstrated without external payment services.
- Synthetic event examples and the event submission interface are documented.

### Stage 2 — Backend, storage, and financial model

**Owner:** Bilgehan Yıldırım  
**Branch:** `feat/02-bilgehan-backend-financial-model`
**Primary folders:** `backend/`, `docs/contracts/`, `docs/handoffs/`

Connect the working storefront to a persistent backend and establish stable interfaces for subsequent stages.

**Tasks**
- Finalize the event contract in `docs/contracts/event-contract.md` using Stage 1 examples.
- Implement FastAPI ingestion, input validation, database storage, and masking of sensitive data before classification.
- Connect the storefront event submission function to the API.
- Implement the financial estimate in the backend and document AOV, traffic, conversion, and SLA assumptions.
- Expose the data endpoints needed by the eventual dashboard.
- Define a replaceable classifier interface with explicitly marked mock responses.
- Define the incident output interface that Stage 4 will consume.

**Handoff acceptance**
- Storefront events reach the API and are persisted.
- Financial estimates are reproducible with documented sample inputs.
- API requests, responses, configuration, and database setup are documented.
- Alperen can replace the mock classifier through the documented interface.

### Stage 3 — Error classification and integration

**Owner:** Alperen Senyücel  
**Branch:** `feat/03-error-classification`  
**Primary folders:** `backend/classifier.py`, backend integration points, `docs/handoffs/`

Replace mock classification with a working AI / ML component.

**Tasks**
- Classify masked events as `systemic`, `user`, or `unknown`.
- Integrate the classifier with the backend and persist its structured output.
- Handle inference failures and ambiguous events without forcing a confident classification.
- Evaluate representative synthetic scenarios and record classification errors.
- Make completed incident results available through the incident output interface for automation.

**Handoff acceptance**
- The storefront-to-backend-to-classifier chain works with synthetic events.
- Classification results are stored and available through documented interfaces.
- Systemic, user-side, ambiguous, and inference-failure scenarios have documented outcomes.
- Elif has sample incident payloads containing classification and financial estimates.

### Stage 4 — Workflow orchestration and notifications

**Owner:** Elif Dönmez  
**Branch:** `feat/04-workflow-alerts`  
**Primary folders:** `workflows/`, integration points, `docs/handoffs/`

Connect n8n to the existing incident outputs instead of building workflows around assumed payloads.

**Tasks**
- Connect the backend incident output to n8n.
- Route systemic failures to priority notifications using backend financial estimates.
- Suppress critical infrastructure alerts for user-side failures.
- Route unknown classifications to an explicit review path.
- Implement and verify a notification through a test destination; document configuration for the planned channels.
- Export n8n workflows into the repository and expose notification status for dashboard use.

**Handoff acceptance**
- A systemic test event produces a cost-tagged test notification.
- User-side failures do not trigger critical infrastructure alerts.
- Unknown events follow the documented review path.
- Workflow imports, environment configuration, and notification status are documented.
- Credentials are excluded from exported workflows and repository files.

### Stage 5 — Executive dashboard and final verification

**Owner:** Melike Abdurrahmanoğlu  
**Branch:** `feat/05-dashboard-integration`  
**Primary folders:** `dashboard/`, `docs/handoffs/`, final setup and demo documentation

Build the dashboard on the completed APIs and verify the complete system.

**Tasks**
- Display incidents, classifications, estimated financial loss, system health, and notification status from the backend.
- Show financial estimates supplied by the backend rather than duplicating the formula.
- Provide useful empty, loading, and API-error states.
- Run success, user-error, systemic-error, and unknown-event scenarios end to end.
- Measure the proposed ingestion and alert latency targets and record actual results.
- Consolidate setup instructions, demo steps, known limitations, and final verification results.

**Handoff acceptance**
- A storefront event can be traced through storage, classification, automation, and dashboard display.
- The complete system can be started using the documented instructions.
- Measured results and remaining limitations are recorded; unverified targets are not presented as achievements.

## Handoff and branch rules

1. **One active implementation branch:** the next stage starts only after the previous delivery has been accepted and merged.
2. **Start from current main:** each owner creates their branch from the updated `main`, never from an unmerged teammate branch.
3. **Deliver a working increment:** include setup instructions, configuration examples, verification steps, and known limitations.
4. **Record the handoff:** use `docs/handoffs/01-storefront.md` through `05-dashboard.md`. Each note lists completed work, interfaces, checks, and remaining issues.
5. **Validate before acceptance:** the next owner runs the delivered version as a handoff check before starting new development. The current owner fixes blocking defects in their delivery.
6. **Merge and transfer ownership:** once accepted, merge the PR into `main` and close the completed branch. The previous owner leaves active development; the next owner takes responsibility for subsequent integration changes.
7. **Keep shared contracts stable:** document API or event schema changes and update affected consumers together. The backend remains the single source of financial calculations.
8. **Review every PR:** obtain at least one teammate review and verify the affected scenarios before merging. These are team working rules; this README does not configure GitHub enforcement.
9. **Protect configuration:** commit examples with placeholders, keep secrets out of Git, and use synthetic or anonymized data.

A handoff note should answer: **How do I run it? What works? Which interfaces do I use? What was checked? What remains?**

Sequential development reduces simultaneous file conflicts but does not eliminate integration defects. Acceptance checks at each handoff keep incomplete work from silently moving to the next stage.

## Research and reporting responsibilities

Each owner records technical decisions, validation results, and their contribution during their stage. Bilgehan documents financial assumptions and business/finance interview findings as available. The final documentation consolidates these records, workflow diagrams, classification evaluation, and performance measurements.

## Getting started

### Stage 2 integrated storefront and backend

Python 3.11+, from the repository root (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open **http://127.0.0.1:8000/frontend/storefront/** and API docs **http://127.0.0.1:8000/docs**. FastAPI serves both UI and API; the old static-only server cannot persist events. SQLite is initialized automatically and retained across restarts. On macOS/Linux substitute `.venv/bin/python`.

Run the automated checks with Node.js 20+:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v
node --test frontend/storefront/domain.test.mjs frontend/storefront/transport.test.mjs
node --check frontend/storefront/app.mjs
```

- [Storefront setup and manual checks](frontend/storefront/README.md)
- [Backend setup, configuration and database](backend/README.md)
- [Finalized event contract and examples](docs/contracts/event-contract.md)
- [API requests and responses](docs/contracts/api-contract.md)
- [Financial assumptions and reproducible examples](docs/contracts/financial-model.md)
- [Classifier seam and incident output](docs/contracts/incident-contract.md)
- [Stage 1 handoff to Bilgehan](docs/handoffs/01-storefront.md)
- [Stage 2 handoff to Alperen](docs/handoffs/02-backend.md)
- [Stage 3 handoff to Elif](docs/handoffs/03-error-classification.md)
- [Stage 4 handoff to Melike](docs/handoffs/04-workflows.md)
- [Stage 5 dashboard handoff](docs/handoffs/05-dashboard.md)

Current flow: storefront → FastAPI validation → masking → local classification → financial projection → atomic SQLite commit → event/incident read APIs → n8n polling and routing (`workflows/stage4-incident-routing-alerts.json`) → notification status written back → dashboard at `/frontend/dashboard/`. The single `submitEvent(event)` function delivers to the API. There are no real payments; alerts go only to a test webhook you configure. SQLite is the implemented store; PostgreSQL/Supabase and Redis remain future work.

**Known limitations**

- The classifier is a logistic-regression model fitted on a small, fixed set of synthetic examples (one row pattern per allowlisted error code). In practice it behaves like a rule table with a confidence threshold that abstains on unknown codes or mismatched HTTP statuses. Reported accuracy on these synthetic scenarios should not be read as evidence of generalization.
- Each systemic incident carries the same baseline projection (`GET /api/v1/financial/assumptions`): the estimate does not yet depend on the incident's measured duration or traffic. Do not sum projections across incidents.
- The API accepts only loopback host names by default. If n8n runs in Docker and calls the host (for example `host.docker.internal`), add that name to `OUTAGE_ALLOWED_HOSTS`; see [backend/README.md](backend/README.md#configuration-and-storage).

## Academic context

Prepared for the Faculty of Engineering, Department of Computer Engineering, 2026–2027 Fall Semester multidisciplinary integrated project, based on the team's project proposal.
