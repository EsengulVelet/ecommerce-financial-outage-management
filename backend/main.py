import hashlib
import json
import mimetypes
import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .classifier import SklearnClassifier, classifier_input, classify_safely, masked_event
from .financial import Assumptions, estimate
from .models import Event
from .storage import Store

ROOT = Path(__file__).resolve().parents[1]
MAX_BODY = 16 * 1024
DEFAULT_HOSTS = ["127.0.0.1", "localhost", "testserver"]
# Some Windows registries map .mjs to text/plain, which browsers refuse for modules.
mimetypes.add_type("text/javascript", ".mjs")


def allowed_hosts():
    extra = [h.strip() for h in os.getenv("OUTAGE_ALLOWED_HOSTS", "").split(",") if h.strip()]
    return DEFAULT_HOSTS + [h for h in extra if h not in DEFAULT_HOSTS]


class NotificationUpdate(BaseModel):
    notification_status: Literal["sent", "suppressed", "review_queued"]


class LocalRequestGuard:
    """Bound bytes actually read, including chunked bodies, before JSON parsing."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        origin = headers.get(b"origin")
        host = headers.get(b"host", b"")
        if origin and origin != b"http://" + host:
            return await JSONResponse({"detail": "Same-origin requests only"}, 403)(scope, receive, send)
        if scope["method"] in ("POST", "PATCH"):
            if headers.get(b"content-type", b"").split(b";")[0].strip() != b"application/json":
                return await JSONResponse({"detail": "Use application/json"}, 415)(scope, receive, send)
            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                body.extend(message.get("body", b""))
                if len(body) > MAX_BODY:
                    return await JSONResponse({"detail": "Request too large"}, 413)(scope, receive, send)
                if not message.get("more_body", False):
                    break
            delivered = False
            async def replay():
                nonlocal delivered
                if delivered:
                    return await receive()
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await self.app(scope, replay, send)
        await self.app(scope, receive, send)


def create_app(db_path=None, classifier=None, assumptions=None):
    store = Store(str(db_path or os.getenv("OUTAGE_DB_PATH", ROOT / "backend/data/outage.sqlite3")))
    adapter = classifier if classifier is not None else SklearnClassifier()
    baseline = assumptions or Assumptions()

    @asynccontextmanager
    async def lifespan(app):
        store.initialize()
        yield

    app = FastAPI(title="E-Commerce Outage API", version="1.0.0", lifespan=lifespan)
    app.state.store = store
    app.add_middleware(LocalRequestGuard)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts())

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc):
        # Pydantic errors normally echo raw input. Do not return it or log it.
        return JSONResponse({"detail": "Invalid request; see /docs for the schema", "errors": [
            {"type": e["type"]} for e in exc.errors()
        ]}, status_code=422)

    @app.exception_handler(sqlite3.OperationalError)
    async def database_unavailable(request: Request, exc):
        return JSONResponse({"detail": "Storage unavailable; retry with the same event ID"}, 503)

    def receipt(row, duplicate):
        return {"accepted": True, "event_id": row["event_id"], "mode": "api", "duplicate": duplicate,
                "sequence": row["sequence"], "incident_id": f"inc_{row['event_id']}" if row["incident"] else None}

    @app.post("/api/v1/events", status_code=201)
    def ingest(event: Event):
        masked = masked_event(event)
        # Hash only sanitized semantics; no raw message, PII, or unsalted PII hash retained.
        fingerprint = hashlib.sha256(json.dumps(masked, sort_keys=True).encode()).hexdigest()
        existing = store.find(event.event_id)
        if existing:
            if existing["fingerprint"] != fingerprint:
                raise HTTPException(409, "Event ID already used for different content")
            return JSONResponse(receipt(existing, True), 200)
        classification = classify_safely(adapter, classifier_input(masked)).model_dump(mode="json")
        now = datetime.now(timezone.utc).isoformat()
        payload = {"event": masked, "classification": classification, "received_at": now}
        incident = None
        if event.status == "failed":
            category = classification["category"]
            incident = {"schema_version": "1.0", "incident_id": f"inc_{event.event_id}",
                        "event_id": event.event_id, "created_at": now, "occurred_at": masked["occurred_at"],
                        "status": "open", "synthetic": True, "classification": classification,
                        "route": {"systemic": "priority", "user": "suppress", "unknown": "review"}[category],
                        "currency": "TRY", "observed_at_risk_minor": event.amount_minor if category == "systemic" else 0,
                        "financial_estimate": estimate(baseline) if category == "systemic" else None,
                        "notification_status": "not_implemented"}
        try:
            store.insert(event.event_id, fingerprint, payload, incident, now)
        except sqlite3.IntegrityError:
            # Another request may have committed this ID while classification ran.
            existing = store.find(event.event_id)
            if existing is None or existing["fingerprint"] != fingerprint:
                raise HTTPException(409, "Event ID already used for different content")
            return JSONResponse(receipt(existing, True), 200)
        return receipt(store.find(event.event_id), False)

    @app.get("/api/v1/events")
    def events(after: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200)):
        rows = store.page(after, limit)
        return {"items": [{"sequence": r["sequence"], **json.loads(r["payload"])} for r in rows],
                "next_cursor": rows[-1]["sequence"] if rows else after}

    @app.get("/api/v1/events/{event_id}")
    def event_detail(event_id: str):
        row = store.find(event_id)
        if not row:
            raise HTTPException(404, "Event not found")
        return {"sequence": row["sequence"], **json.loads(row["payload"])}

    @app.get("/api/v1/incidents")
    def incidents(after: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200)):
        rows = store.page(after, limit, incidents=True)
        return {"items": [{"sequence": r["sequence"], **json.loads(r["incident"])} for r in rows],
                "next_cursor": rows[-1]["sequence"] if rows else after}

    @app.get("/api/v1/incidents/{incident_id}")
    def incident_detail(incident_id: str):
        row = store.find(incident_id.removeprefix("inc_")) if incident_id.startswith("inc_") else None
        if not row or not row["incident"]:
            raise HTTPException(404, "Incident not found")
        return {"sequence": row["sequence"], **json.loads(row["incident"])}

    @app.patch("/api/v1/incidents/{incident_id}/notification")
    def update_notification(incident_id: str, update: NotificationUpdate):
        if not incident_id.startswith("inc_"):
            raise HTTPException(404, "Incident not found")
        status = update.notification_status
        route = {"sent": "priority", "suppressed": "suppress", "review_queued": "review"}[status]
        if not store.update_notification(incident_id.removeprefix("inc_"), route, status):
            row = store.find(incident_id.removeprefix("inc_"))
            if not row or not row["incident"]:
                raise HTTPException(404, "Incident not found")
            raise HTTPException(409, "Notification status does not match the incident route")
        return {"incident_id": incident_id, "notification_status": status}

    @app.get("/api/v1/dashboard/summary")
    def summary():
        return store.summary()

    @app.get("/api/v1/financial/assumptions")
    def financial_assumptions():
        return baseline.model_dump(mode="json")

    @app.post("/api/v1/financial/estimate")
    def financial_estimate(values: Assumptions):
        return estimate(values)

    @app.get("/health")
    def health():
        with store.connect() as db:
            db.execute("SELECT 1 FROM events LIMIT 1").fetchone()
        return {"status": "ok", "storage": "sqlite", "schema_version": 1,
                "classifier": getattr(adapter, "provider", "custom"),
                "notifications": "not_implemented"}

    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse("/frontend/storefront/")

    app.mount("/frontend/storefront", StaticFiles(directory=ROOT / "frontend/storefront", html=True), name="storefront")
    app.mount("/frontend/dashboard", StaticFiles(directory=ROOT / "frontend/dashboard", html=True), name="dashboard")
    return app


app = create_app()
