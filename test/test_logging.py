import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient

from src.main import app
from .demo import sample, scenario


class LoggingTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "rapp.log"
        env = patch.dict(os.environ, RAPP_LOG_DIR=folder.name, RAPP_LOG_LEVEL="INFO")
        env.start()
        self.addCleanup(env.stop)

    def records(self):
        return [json.loads(line) for line in self.path.read_text().splitlines()]

    def test_correlation_and_privacy(self):
        with TestClient(app) as client:
            report = dict(sample("pm"), password="secret-marker")
            response = client.post("/callbacks/pm", json=report)
            self.assertEqual(response.status_code, 200)
            rid = response.headers["X-Request-ID"]
            self.assertEqual(client.post("/callbacks/pm", json=report).status_code, 409)
            self.assertEqual(client.post("/callbacks/pm", json={}).status_code, 422)
        records = self.records()
        events = {r["event"]: r for r in records if r["request_id"] == rid}
        self.assertTrue(events["frame.created"]["thread"].startswith("rapp-worker"))
        self.assertTrue(events["registry.stored"]["thread"].startswith("rapp-state"))
        self.assertEqual(events["model.prediction"]["load"], "HIGH")
        self.assertTrue({"callback.duplicate", "job.rejected", "app.stopped"} <=
                        {r["event"] for r in records})
        self.assertNotIn("secret-marker", self.path.read_text())

    def test_window_lifecycle(self):
        scenario("pm")
        scenario("healthy")
        records = self.records()
        self.assertEqual(sum(r["event"] == "app.ready" for r in records), 2)
        self.assertEqual({r["status"] for r in records if r["event"] == "rollback.result"}, {"ROLLED_BACK"})
        self.assertEqual({r["status"] for r in records if r["event"] == "window.expired"}, {"COMMITTED"})
