# E-Commerce & Financial Outage Management

An incident response platform designed to connect technical outages in e-commerce systems with their financial impact. The project combines real-time telemetry, AI-assisted error classification, financial risk modeling, and automated response workflows.

> **Project status:** Planning and initial repository setup. The architecture, integrations, and performance figures below describe the proposed system and its targets; they are not yet implemented or validated.

## Overview

Checkout failures, broken routes, server errors, and payment gateway timeouts can cause lost revenue and customer churn. Conventional infrastructure monitoring identifies technical failures but often lacks the business context needed to prioritize them.

This project aims to distinguish systemic technical failures from user-side mistakes, estimate the financial exposure of incidents, and deliver cost-aware alerts to engineering and business stakeholders.

## Planned capabilities

- **Event ingestion:** Receive transaction, login, and checkout events through webhook pipelines.
- **AI-assisted classification:** Separate systemic failures from user-side errors, such as incorrect PINs or insufficient balances, using structured classification results.
- **Financial impact estimation:** Model losses using average order value (AOV), conversion-rate changes, traffic, and SLA breach penalties.
- **Workflow orchestration:** Use n8n to route incidents, calculate impact, and trigger priority alerts through email, Slack, and SMS.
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
     n8n Orchestration & Financial Risk Logic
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

| Team member | GitHub | Primary responsibility |
| --- | --- | --- |
| Esengül Velet | [@EsengulVelet](https://github.com/EsengulVelet) | Workflow automation and orchestration: webhook pipelines, n8n workflows, conditional routing, and email/Slack/SMS alert dispatch. |
| Bilgehan Yıldırım | [@BilgehanYldrm](https://github.com/BilgehanYldrm) | Backend engineering and financial risk analysis: API logic, AOV/conversion/SLA loss models in consultation with finance faculty, and ISO 22301-related documentation. |
| Alperen Senyücel | [@alperensnycl](https://github.com/alperensnycl) | AI / LLM engineering: prompt design, OpenAI API integration, and structured classification of systemic and user-side errors. |
| Melike Abdurrahmanoğlu | [@melike125-png](https://github.com/melike125-png) | Executive dashboard: financial loss visualization, system health interface, and SLA metrics using Streamlit / Grafana. |
| Elif Dönmez | [@elifdnmzz](https://github.com/elifdnmzz) | E-commerce web portal: interactive storefront, checkout simulator, and error-triggering control panel. |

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

## Planned development phases

1. **Requirements and research:** Define incident scenarios, evaluation criteria, financial assumptions, and privacy requirements.
2. **Test portal and ingestion:** Build the checkout simulator and webhook ingestion pipeline.
3. **Classification and risk modeling:** Implement error classification and calibrate financial loss estimates.
4. **Orchestration and alerts:** Develop n8n workflows and notification integrations.
5. **Dashboard and integration:** Connect incident data, financial estimates, and operational metrics.
6. **Evaluation and reporting:** Validate performance targets and document architecture, classification results, workflows, interview findings, and interdisciplinary contributions.

## Working together

- Track work through GitHub Issues and describe expected outcomes.
- Use descriptive feature branches and submit pull requests for review.
- Include verification steps and relevant documentation with each change.
- Keep API keys, passwords, real payment information, and personal data out of the repository.
- Use synthetic or anonymized events for development and demonstrations.

## Getting started

The repository currently contains project documentation. Setup commands, environment variable examples, service configuration, and runnable demos will be added as implementation progresses.

## Academic context

Prepared for the Faculty of Engineering, Department of Computer Engineering, 2026–2027 Fall Semester multidisciplinary integrated project, based on the team's project proposal.
