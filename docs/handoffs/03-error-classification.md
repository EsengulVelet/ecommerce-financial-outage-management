# Stage 3 handoff — AI/ML error classification

**Owner:** Alperen Senyücel  
**Next owner:** Elif Dönmez  
**Branch:** `feat/03-error-classification`

## Delivered

- Replaced the default rule mock with a local scikit-learn LogisticRegression adapter.
- The adapter accepts only the existing masked `ClassifierInput`; it does not receive
  `scenario`, raw messages, event IDs, basket contents, or customer fields.
- It predicts `systemic` or `user` for recognized failures and abstains as `unknown`
  for redacted codes or confidence below 0.65. Model exceptions and invalid results
  continue to become `unknown` / `classifier_failure` through the safety wrapper.
- Existing ingestion persists the structured classification atomically with event
  and incident output. `/api/v1/incidents` remains the Stage 4 polling interface.
- `/health` identifies the active classifier as `sklearn-logreg-v1`.

## Run and configuration

Use Python 3.11+ and install `backend/requirements.txt`; no API key, network inference,
or model download is needed. Start the app as described in `backend/README.md`.
Local model inference is synchronous and deterministic for this small synthetic
training corpus.

## Synthetic evaluation

| Evaluation case | Expected | Predicted | Result |
| --- | --- | --- | --- |
| INSUFFICIENT_FUNDS / 402 | user | user | correct |
| INVALID_PIN / 401 | user | user | correct |
| GATEWAY_TIMEOUT / 504 | systemic | systemic | correct |
| INTERNAL_SERVER_ERROR / 500 | systemic | systemic | correct |
| SERVICE_UNAVAILABLE / 503 | systemic | systemic | correct |
| GATEWAY_TIMEOUT / 401 (conflicting signals) | systemic | unknown | abstention / error |
| UNKNOWN_ERROR / 503 | systemic | unknown | error |

Known-code fixture coverage: 5/5 (100%). Overall exact-label accuracy including
the two edge cases: 5/7 (71.4%); both edge cases abstained as unknown. The known
code rows overlap with the tiny synthetic training corpus, so this is a smoke
evaluation, not an independent validation set or evidence of production
performance. Do not use confidence as a calibrated probability.

## Elif integration

Poll `GET /api/v1/incidents?after=0&limit=50`; persist `next_cursor` and deduplicate
by `incident_id`. Route values stay `priority`, `suppress`, and `review`. The incident
contains the classification result, and only systemic results receive a backend
financial projection. For systemic alerts, mark the event visibly synthetic and
the financial amount projected. See `docs/contracts/incident-contract.md` for a
complete payload and semantics. No notifications are sent by this stage.

## Limitations

The training/evaluation examples are synthetic and very small. The safe feature
allowlist contains only the codes already accepted by Stage 2. Broader real-world
classification needs a reviewed, labeled dataset, independent validation, and
recalibration; no external data or service is used here.
