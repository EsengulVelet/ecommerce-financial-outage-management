# Financial model — stage2-v1

Owner: Bilgehan Yıldırım. **Synthetic scenario projection**, not a measured loss,
charge, calibrated prediction or financial advice. Inputs are illustrative; business
interview findings were not provided and are not invented. Backend owns all formulas.

## Formula and units

```text
lost_orders = visits_per_minute × duration_minutes × affected_fraction
              × (baseline_conversion − incident_conversion)
revenue_loss_minor = lost_orders × aov_minor
sla_penalty_minor = max(0, duration_minutes − sla_grace_minutes)
                    × sla_penalty_minor_per_minute
total_loss_minor = round_half_up(revenue_loss_minor) + round_half_up(sla_penalty_minor)
```

Conversion ratios: 3% = 0.03. Lost orders may be fractional expected values.
Decimal arithmetic, each money component rounded once to kuruş, half up; total
is their sum. SLA excess minutes are continuous, not rounded up; the penalty is for
the incident, not multiplied by affected_fraction. Zero traffic may still incur SLA.

| Input | Default | Bounds/meaning |
| --- | --- | --- |
| currency | TRY | TRY only; no FX |
| aov_minor | 200000 | TRY 2,000/order; integer 0–100,000,000 |
| visits_per_minute | 100 | 0–1,000,000 visits/min |
| baseline_conversion | 0.03 | Ratio 0–1 |
| incident_conversion | 0 | Ratio 0–baseline |
| duration_minutes | 10 | Assumed 0–10080 min |
| affected_fraction | 1 | Affected share 0–1 |
| sla_grace_minutes | 5 | 0–10080 min |
| sla_penalty_minor_per_minute | 10000 | TRY 100/excess min; integer 0–100,000,000 |

Nonfinite, negative/out-of-range values rejected. Decimal inputs accept JSON numbers
or decimal strings; returned assumptions use decimal strings for reproducibility.
Every estimate includes model_version, currency, assumptions and is_projection:true.
Server baseline can be injected with create_app(assumptions=Assumptions(...));
the stateless estimate endpoint does not modify ingestion defaults.

## Reproduce

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/financial/estimate -Method Post -ContentType 'application/json' -Body '{}'
Invoke-RestMethod http://127.0.0.1:8000/api/v1/financial/estimate -Method Post -ContentType 'application/json' -Body '{"visits_per_minute":"300"}'
```

| Scenario | Override | Lost orders | Revenue minor | SLA minor | Total minor |
| --- | --- | --- | --- | --- | --- |
| Normal | none | 30 | 6000000 | 50000 | 6050000 = TRY 60,500 |
| Promotion | visits_per_minute=300 | 90 | 18000000 | 50000 | 18050000 = TRY 180,500 |
| Zero duration | duration_minutes=0 | 0 | 0 | 0 | 0 |
| No degradation/penalty | incident_conversion=0.03, penalty rate=0 | 0 | 0 | 0 | 0 |

Each systemic failed event snapshots the baseline projection. User/unknown estimates
are null; unknown means unestimated/review, not proven zero. Systemic basket amount
is separately observed_at_risk_minor; never add it to projected loss.
One incident per failed event, not outage aggregation: **never sum overlapping projections**.

No inferred outage duration, measured conversion drop, churn, margin, recovery or
contractual SLA engine exists here. Historical timestamps never imply days of loss;
10 minutes is an explicit scenario assumption. Before business use, collect normal
and promotional AOV/traffic, conversion windows, affected share, actual outage
duration and SLA terms, then document interview sources/calibration. Findings are
currently unavailable. Stage 5 must display assumptions and these limitations.
