# Storefront and checkout simulator

A dependency-free HTML/CSS/JavaScript implementation for Stage 1, owned by Esengül Velet. The interface and documentation are in English. All product illustrations are inline SVG; no external fonts, assets, or services are required.

## Run locally

Start the integrated FastAPI server from the repository root; see [backend setup](../../backend/README.md). Open **http://127.0.0.1:8000/frontend/storefront/**. The same origin serves the API; a plain static server cannot persist events. No frontend packages are needed. Stop with Ctrl+C.

## Checks

With Node.js 20 or newer:

```sh
node --test frontend/storefront/domain.test.mjs frontend/storefront/transport.test.mjs
node --check frontend/storefront/app.mjs
```

## Manual acceptance walkthrough

1. On a fresh load, verify the empty bag and disabled payment button.
2. Filter Audio and Workspace; return to All objects.
3. Add products, adjust quantities, and remove an item. Check the subtotal and total. Quantities are limited to 10 per product; reducing to zero removes an item.
4. Select “User error · Insufficient balance” and simulate payment. Verify a declined result, retained bag, and `INSUFFICIENT_FUNDS` in the event inspector.
5. Select “System error · Gateway timeout” and retry. Verify a service-unavailable result and `GATEWAY_TIMEOUT`.
6. Select “Successful payment” and simulate. Verify a confirmation, `error: null`, disabled repeat payment, and an available “Start another order” action.
7. Download JSON and compare it with the displayed event. Each payment attempt has a new event ID.
8. Start another order. Verify the empty bag. The inspector retains the last event until another attempt or page reload.
9. Repeat checkout at a narrow/mobile width and using keyboard controls.

## Implementation map

- `index.html`: semantic page and checkout form.
- `styles.css`: responsive layout, focus indicators, and reduced-motion support.
- `domain.mjs`: product catalog, integer-money calculation, and synthetic event creation.
- `app.mjs`: cart interactions, outcome display, event inspection, and JSON export.
- `transport.mjs`: same-origin API delivery, strict acknowledgement and a 5-second timeout.
- `domain.test.mjs`: money, validation, scenario and snapshot checks.
- `transport.test.mjs`: HTTP/network errors, malformed receipts, ID-preserving retries and timeout checks.

Cart and latest-event UI state reset on reload; API events persist in SQLite. The inspector displays the locally generated synthetic event; read APIs expose the masked stored copy. No real payment, account, AI inference or external notification exists.

Stage 2 manual delivery check: stop the backend and submit a payment. Delivery should fail with Retry event delivery available; the payment outcome remains unchanged. Restart the server and retry without reloading: the same event ID is persisted. Successful payment still locks the bag during delivery failure. There is no automatic retry or durable offline queue.

See [the event contract](../../docs/contracts/event-contract.md) and [Stage 1 handoff](../../docs/handoffs/01-storefront.md).
