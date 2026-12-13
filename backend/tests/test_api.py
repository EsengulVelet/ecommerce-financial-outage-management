import copy
import json
import tempfile
import unittest
import unittest.mock
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient

from backend.classifier import Classification
from backend.main import ROOT, create_app
from backend.models import PRICES


def example(name="systemic-error"):
    return json.loads((ROOT / f"docs/contracts/examples/{name}.json").read_text())


class APITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "events.sqlite3"
        self.app = create_app(self.path)
        self.client = self.enterContext(TestClient(self.app))

    def post(self, event=None):
        return self.client.post("/api/v1/events", json=event or example())

    def test_all_stage1_examples_and_routes(self):
        for name, route in [("success", None), ("user-error", "suppress"), ("systemic-error", "priority")]:
            event = example(name)
            response = self.post(event)
            self.assertEqual(response.status_code, 201, response.text)
            receipt = response.json()
            self.assertTrue(receipt["accepted"])
            record = self.client.get(f"/api/v1/events/{event['event_id']}").json()
            self.assertFalse(record["classification"]["is_mock"])
            self.assertEqual(record["classification"]["provider"], "sklearn-logreg-v1")
            if route:
                incident = self.client.get(f"/api/v1/incidents/{receipt['incident_id']}").json()
                self.assertEqual(incident["route"], route)
                if route == "priority":
                    self.assertEqual(incident["financial_estimate"]["total_loss_minor"], 6050000)
                else:
                    self.assertIsNone(incident["financial_estimate"])
            else:
                self.assertIsNone(receipt["incident_id"])
        summary = self.client.get("/api/v1/dashboard/summary").json()
        self.assertEqual(summary["counts"]["events"], 3)
        self.assertEqual(summary["counts"]["failed"], 2)
        self.assertEqual(summary["observed_at_risk_minor"], example()["amount_minor"])
        self.assertEqual(len(self.client.get("/api/v1/incidents").json()["items"]), 2)

    def test_dedup_conflict_and_restart(self):
        original = self.post().json()
        duplicate = self.post()
        self.assertEqual(duplicate.status_code, 200)
        self.assertTrue(duplicate.json()["duplicate"])
        self.assertEqual(original["sequence"], duplicate.json()["sequence"])
        changed = example()
        changed["delivery_option"] = "pickup"
        self.assertEqual(self.post(changed).status_code, 409)
        with TestClient(create_app(self.path)) as restarted:
            self.assertEqual(restarted.get("/api/v1/dashboard/summary").json()["counts"]["events"], 1)
            self.assertTrue(restarted.post("/api/v1/events", json=example()).json()["duplicate"])

    def test_concurrent_retries_commit_one_record(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda _: self.post(), range(12)))
        self.assertEqual(sum(r.status_code == 201 for r in results), 1)
        self.assertTrue(all(r.status_code in (200, 201) for r in results))
        self.assertEqual(len(self.client.get("/api/v1/events").json()["items"]), 1)

    def test_validation_rejects_tampering_and_never_echoes_input(self):
        for change in [
            {"amount_minor": 1}, {"synthetic": False}, {"synthetic": 1}, {"currency": "USD"},
            {"amount_minor": "409800"}, {"occurred_at": "2026-01-01T12:00:00"},
            {"schema_version": "2"}, {"email": "secret@example.org"}, {"error": None},
            {"items": []}, {"scenario": "success"},
        ]:
            event = example()
            event.update(change)
            response = self.post(event)
            self.assertEqual(response.status_code, 422, change)
            self.assertNotIn("secret@example.org", response.text)
        for value in [True, 1.5, 0, 11]:
            event = example()
            event["items"][0]["quantity"] = value
            self.assertEqual(self.post(event).status_code, 422)
        for mutation in ["price", "duplicate"]:
            event = example()
            if mutation == "price":
                event["items"][0]["unit_price_minor"] = 1
            else:
                event["items"].append(copy.deepcopy(event["items"][0]))
            self.assertEqual(self.post(event).status_code, 422)

    def test_masking_before_classifier_storage_and_response(self):
        captured = []
        class Spy:
            def classify(self, event):
                captured.append(event.model_dump())
                return Classification(category="unknown", confidence=0, provider="spy", is_mock=True,
                                      reason_code="unrecognized_error")
        with TestClient(create_app(self.path, classifier=Spy())) as client:
            event = example()
            event["error"]["message"] = "secret@example.org 4111111111111111 PIN 1234"
            event["error"]["code"] = "PRIVATE_CUSTOMER_123"
            self.assertEqual(client.post("/api/v1/events", json=event).status_code, 201)
            output = client.get("/api/v1/events").text
            self.assertNotIn("secret@example.org", output)
            self.assertNotIn("4111111111111111", output)
            self.assertNotIn("PRIVATE_CUSTOMER_123", output)
            self.assertNotIn("scenario", captured[0])
            self.assertNotIn("event_id", captured[0])
            self.assertEqual(captured[0]["error_code"], "UNKNOWN_ERROR")
        with self.app.state.store.connect() as db:
            row = db.execute("SELECT payload FROM events").fetchone()[0]
            self.assertNotIn("secret@example.org", row)
            self.assertNotIn("4111111111111111", row)

    def test_classifier_failure_or_invalid_output_routes_to_review(self):
        for mode in ["throw", "invalid"]:
            class Broken:
                def classify(self, event):
                    if mode == "throw":
                        raise RuntimeError("secret-provider-key")
                    return {"category": "systemic", "confidence": 9}
            event = example()
            event["event_id"] = mode
            with TestClient(create_app(self.path, classifier=Broken())) as client:
                self.assertEqual(client.post("/api/v1/events", json=event).status_code, 201)
                incident = client.get(f"/api/v1/incidents/inc_{mode}").json()
                self.assertEqual(incident["route"], "review")
                self.assertEqual(incident["classification"]["reason_code"], "classifier_failure")
                self.assertIsNone(incident["financial_estimate"])
                self.assertNotIn("secret-provider-key", json.dumps(incident))

    def test_unknown_code_does_not_use_ground_truth(self):
        event = example()
        event["error"]["code"] = "UNRECOGNIZED"
        receipt = self.post(event).json()
        incident = self.client.get(f"/api/v1/incidents/{receipt['incident_id']}").json()
        self.assertEqual(incident["classification"]["category"], "unknown")
        self.assertEqual(incident["route"], "review")

    def test_model_abstains_on_conflicting_safe_signals(self):
        event = example()
        event["event_id"] = "ambiguous-http-code"
        event["error"]["code"] = "GATEWAY_TIMEOUT"
        event["error"]["http_status"] = 401
        response = self.post(event)
        self.assertEqual(response.status_code, 201)
        record = self.client.get("/api/v1/events/ambiguous-http-code").json()
        self.assertEqual(record["classification"]["category"], "unknown")
        self.assertEqual(record["classification"]["reason_code"], "ambiguous_result")
        incident = self.client.get("/api/v1/incidents/inc_ambiguous-http-code").json()
        self.assertEqual(incident["route"], "review")
        self.assertIsNone(incident["financial_estimate"])

    def test_health_reports_active_model(self):
        self.assertEqual(self.client.get("/health").json()["classifier"], "sklearn-logreg-v1")

    def test_financial_samples_and_boundaries(self):
        default = self.client.get("/api/v1/financial/assumptions").json()
        result = self.client.post("/api/v1/financial/estimate", json=default).json()
        self.assertEqual(result["revenue_loss_minor"], 6000000)
        self.assertEqual(result["sla_penalty_minor"], 50000)
        self.assertEqual(result["total_loss_minor"], 6050000)
        self.assertEqual(self.client.post("/api/v1/financial/estimate", json={"visits_per_minute": "300"}).json()["total_loss_minor"], 18050000)
        self.assertEqual(self.client.post("/api/v1/financial/estimate", json={"duration_minutes": "0"}).json()["total_loss_minor"], 0)
        self.assertEqual(self.client.post("/api/v1/financial/estimate", json={"incident_conversion": "0.03", "sla_penalty_minor_per_minute": 0}).json()["total_loss_minor"], 0)
        half = {"aov_minor": 1, "visits_per_minute": "1", "duration_minutes": "1", "baseline_conversion": "0.5", "sla_penalty_minor_per_minute": 0}
        self.assertEqual(self.client.post("/api/v1/financial/estimate", json=half).json()["total_loss_minor"], 1)
        for bad in [{"baseline_conversion": "NaN"}, {"visits_per_minute": -1}, {"incident_conversion": "0.1"}, {"duration_minutes": "Infinity"}, {"aov_minor": True}]:
            self.assertEqual(self.client.post("/api/v1/financial/estimate", json=bad).status_code, 422)

    def test_pagination_health_and_empty_states(self):
        self.assertEqual(self.client.get("/api/v1/events").json(), {"items": [], "next_cursor": 0})
        self.assertEqual(self.client.get("/health").json()["status"], "ok")
        for name in ["success", "user-error", "systemic-error"]:
            self.post(example(name))
        page1 = self.client.get("/api/v1/events?limit=2").json()
        page2 = self.client.get(f"/api/v1/events?after={page1['next_cursor']}").json()
        self.assertEqual(len(page1["items"]), 2)
        self.assertEqual(len(page2["items"]), 1)
        self.assertEqual(self.client.get("/api/v1/events?limit=201").status_code, 422)
        self.assertEqual(self.client.get("/api/v1/events/no-such-id").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/incidents/not-an-incident").status_code, 404)
        self.assertIn('app.mjs', self.client.get("/frontend/storefront/").text)
        self.assertEqual(self.client.get("/.git/config").status_code, 404)

    def test_request_limits_origin_and_content_type(self):
        self.assertEqual(self.client.post("/api/v1/events", content="x" * 17000, headers={"content-type": "application/json"}).status_code, 413)
        self.assertEqual(self.client.post("/api/v1/events", content="{}").status_code, 415)
        self.assertEqual(self.client.post("/api/v1/events", json=example(), headers={"origin": "https://other.test"}).status_code, 403)
        self.assertEqual(self.client.post("/api/v1/events", json=example(), headers={"origin": "http://testserver"}).status_code, 201)
        self.assertEqual(self.client.get("/health", headers={"host": "attacker.test"}).status_code, 400)
        self.assertEqual(self.client.post("/api/v1/events", content='{"secret@example.org":', headers={"content-type": "application/json"}).status_code, 422)

    def test_server_and_storefront_catalogs_match(self):
        script = "import {products} from './frontend/storefront/domain.mjs'; console.log(JSON.stringify(Object.fromEntries(products.map(p=>[p.id,p.priceMinor]))));"
        output = subprocess.check_output(["node", "--input-type=module", "-e", script], cwd=ROOT, text=True)
        self.assertEqual(json.loads(output), PRICES)

    def test_storage_failure_is_not_acknowledged(self):
        with self.app.state.store.connect() as db:
            db.execute("DROP TABLE events")
        self.assertEqual(self.client.get("/health").status_code, 503)
        response = self.post()
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("accepted", response.json())

    def test_chunked_request_is_bounded(self):
        def chunks():
            for _ in range(20):
                yield b"x" * 1000
        response = self.client.post("/api/v1/events", content=chunks(), headers={"content-type": "application/json"})
        self.assertEqual(response.status_code, 413)


    def test_extra_allowed_hosts_come_from_environment(self):
        self.assertEqual(self.client.get("/health", headers={"host": "host.docker.internal"}).status_code, 400)
        with unittest.mock.patch.dict("os.environ", {"OUTAGE_ALLOWED_HOSTS": " host.docker.internal , localhost "}):
            app = create_app(Path(self.temp.name) / "hosts.sqlite3")
        with TestClient(app) as client:
            self.assertEqual(client.get("/health", headers={"host": "host.docker.internal"}).status_code, 200)
            self.assertEqual(client.get("/health", headers={"host": "evil.example"}).status_code, 400)

    def test_module_scripts_use_javascript_mime_type(self):
        response = self.client.get("/frontend/storefront/app.mjs")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["content-type"].startswith("text/javascript"))


if __name__ == "__main__":
    unittest.main()
