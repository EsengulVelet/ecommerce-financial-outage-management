# Storefront and checkout simulator

A dependency-free HTML/CSS/JavaScript implementation for Stage 1, owned by Esengül Velet. The interface and documentation are in English. All product illustrations are inline SVG; no external fonts, assets, or services are required.

## Run locally

From the repository root, with Python 3 installed:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open **http://127.0.0.1:8000/frontend/storefront/** in a modern browser. Use an HTTP server instead of opening `index.html` directly because the application uses JavaScript modules. Stop the server with Ctrl+C.

## Checks

With Node.js 20 or newer:

```sh
node --test frontend/storefront/domain.test.mjs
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
- `transport.mjs`: the single asynchronous event submission function to replace in Stage 2.
- `domain.test.mjs`: money, validation, scenario, snapshot, and mock receipt checks.

Cart and event state live only in page memory and reset on reload. The mock accepts events locally and sends no backend request. No real payment, account, personal data collection, API, database, AI classification, financial loss model, or notification service is implemented here.

See [the event contract](../../docs/contracts/event-contract.md) and [Stage 1 handoff](../../docs/handoffs/01-storefront.md).
