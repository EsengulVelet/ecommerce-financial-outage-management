"""SQLite v1, one atomic transaction per event + incident + classification."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path


class Store:
    def __init__(self, path: str):
        self.path = path

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def initialize(self):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise RuntimeError("Unsupported database schema version")
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT UNIQUE NOT NULL,
                fingerprint TEXT NOT NULL,
                payload TEXT NOT NULL,
                incident TEXT,
                received_at TEXT NOT NULL)""")
            db.execute("PRAGMA user_version=1")

    def find(self, event_id):
        with self.connect() as db:
            return db.execute("SELECT * FROM events WHERE event_id=?", (event_id,)).fetchone()

    def insert(self, event_id, fingerprint, payload, incident, received_at):
        with self.connect() as db:
            db.execute("INSERT INTO events(event_id,fingerprint,payload,incident,received_at) VALUES(?,?,?,?,?)",
                       (event_id, fingerprint, json.dumps(payload), json.dumps(incident) if incident else None, received_at))

    def page(self, after, limit, incidents=False):
        with self.connect() as db:
            condition = "AND incident IS NOT NULL" if incidents else ""
            return db.execute(f"SELECT * FROM events WHERE sequence>? {condition} ORDER BY sequence LIMIT ?",
                              (after, limit)).fetchall()

    def update_notification(self, event_id, route, status):
        with self.connect() as db:
            result = db.execute(
                """UPDATE events SET incident=json_set(incident, '$.notification_status', ?)
                   WHERE event_id=? AND json_extract(incident, '$.route')=?""",
                (status, event_id, route),
            )
            return result.rowcount == 1

    def summary(self):
        with self.connect() as db:
            counts = {"events": 0, "succeeded": 0, "failed": 0, "systemic": 0, "user": 0, "unknown": 0}
            exposure = 0
            for row in db.execute("SELECT payload, incident FROM events"):
                payload = json.loads(row["payload"])
                counts["events"] += 1
                counts[payload["event"]["status"]] += 1
                counts[payload["classification"]["category"]] += 1
                if row["incident"]:
                    exposure += json.loads(row["incident"])["observed_at_risk_minor"]
            return {"counts": counts, "currency": "TRY", "observed_at_risk_minor": exposure,
                    "projection_totals_additive": False}
