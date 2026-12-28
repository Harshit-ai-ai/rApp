from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.main import app, read_config
from .demo import sample


class RoutingTests(TestCase):
    def test_routes(self):
        with TestClient(app) as client:
            registry = client.get("/ready").json()["subscriptions"]
            self.assertEqual(set(registry.values()), {"pm", "fm", "cm"})
            for kind in registry.values():
                response = client.post("/callbacks/" + kind, json=sample(kind))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["type"], kind)
            self.assertEqual(client.post("/callbacks/pm", json=sample("fm")).status_code, 422)
            self.assertEqual(client.post("/callbacks/cm", json={}).status_code, 422)
            self.assertEqual(client.post("/callbacks/bad", json={}).status_code, 404)

    def test_transactions(self):
        cfg = dict(read_config(), validateTransactions=True)
        with patch("src.application.read_config", return_value=cfg), TestClient(app) as client:
            for kind in ("pm", "fm"):
                url = "/callbacks/" + kind
                report = sample(kind)
                invalid = dict(report, transactionId="INVALID")
                self.assertEqual(client.post(url, json=invalid).status_code, 422)
                self.assertEqual(client.post(url, json=report).status_code, 200)
                self.assertEqual(client.post(url, json=report).status_code, 409)
            self.assertEqual(client.post("/callbacks/cm", json=sample("cm")).status_code, 200)

    def test_transactions_disabled(self):
        cfg = dict(read_config(), validateTransactions=False, rejectRepeatedJobId=False)
        with patch("src.application.read_config", return_value=cfg), TestClient(app) as client:
            for _ in range(2):
                self.assertEqual(client.post("/callbacks/pm", json=sample("pm")).status_code, 200)
