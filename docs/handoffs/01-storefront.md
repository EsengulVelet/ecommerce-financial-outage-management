# Stage 1 handoff — Storefront foundation

**Owner:** Esengül Velet  
**Next owner:** Bilgehan Yıldırım  
**Branch:** `feat/01-storefront-foundation`  
**Status:** Merged into main on 2026-10-29 with repository owner approval. Bilgehan may start Stage 2 from updated main.

## Delivered

- Responsive storefront with four synthetic products and category filters.
- Cart with quantity controls, removal, integer-money totals, and empty state.
- Checkout with delivery choice and three controlled payment outcomes.
- Success confirmation and protection against repeating a completed simulation.
- User/system failures preserve the cart for another attempt.
- Synthetic event inspector and JSON download.
- A single mock `submitEvent(event)` function for backend integration.
- Draft event contract, three JSON examples, setup and verification documentation.

## Run and verify

From the repository root:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
# Open http://127.0.0.1:8000/frontend/storefront/
```

With Node.js 20+:

```sh
node --test frontend/storefront/domain.test.mjs
node --check frontend/storefront/app.mjs
```

The five automated tests passed during preparation. They cover cart validation and exact amounts, scenario outputs, immutable event snapshots, absence of payment credential fields, and mock acknowledgement of failed payments. JavaScript syntax checking passed.

Browser checks completed: cart addition and quantity increase, product removal and empty-cart payment blocking, Audio filtering, all three outcome screens, retained cart after payment failure, successful-order lock, new-order reset, and JSON download. At 390px width, the success flow and visual layout were checked with no horizontal page overflow. The mock failure/retry UI is implemented but a real network delivery failure cannot be exercised until an API transport exists. Backend and end-to-end performance targets have not been measured.

## Bilgehan’s starting points

1. Review `docs/contracts/event-contract.md` and the JSON examples; finalize the ingestion contract.
2. Add backend validation and server-owned product prices. Never trust client amounts.
3. Replace `frontend/storefront/transport.mjs` with an API transport preserving `submitEvent(event)` and its receipt shape.
4. Define API URL/configuration, timeout handling, CORS, durable acknowledgement, and event ID deduplication.
5. Keep payment outcome separate from ingestion acknowledgement: a failed payment is still a valid event to store.
6. Add database storage, masking, financial estimates, dashboard endpoints, and the classifier integration seam.
7. Keep the synthetic `scenario` label out of future model input; it is evaluation ground truth.

## Known boundaries

No backend, persistence, real payments, AI inference, financial loss estimate, or external notifications are implemented. The cart and latest event reset on reload. There is no authentication or production deployment. No personal or card information is collected. The Stage 1 event schema is a draft; coordinated changes may be required in Stage 2.

## Acceptance checklist for the next owner

- [ ] Run the documented setup on your machine.
- [ ] Demonstrate the success, user-error, and systemic-error scenarios.
- [ ] Inspect/download the generated events and review the contract.
- [ ] Confirm there are no blocking issues in the delivered storefront.
- [x] Repository owner authorized merging PR #1 and starting Stage 2.
- [ ] After merge, create `feat/02-backend-financial-model` from updated `main`.

The merge was approved by the repository owner. Bilgehan's local setup and acceptance checks above remain to be performed.

## Start Stage 2

From your existing repository checkout, with a clean working tree:

```sh
git switch main
git pull --ff-only origin main
git switch -c feat/02-backend-financial-model
```

Start with the contract and the mock transport integration points described above.
