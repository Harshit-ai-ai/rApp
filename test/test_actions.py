import unittest
from time import time
from fastapi.testclient import TestClient
from src.main import app
from .demo import send, TARGET
from .action_demo import outcome


class ActionTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.now = time()
        app.state.engine.clock = lambda: self.now
        send(self.client, "pm", self.now-1)
        self.request = dict(target=TARGET, offset=3, expected_revision=0)
        self.action = self.client.post("/changes", json=self.request).raise_for_status().json()

    def state(self):
        return self.client.get("/state", params={"target":TARGET}).json()

    def post(self, payload):
        return self.client.post("/callbacks/action", json=payload)

    def test_refusal(self):
        self.assertEqual(self.state()["changes"], [])
        self.assertEqual(self.client.post("/changes", json=self.request).status_code, 409)
        payload = outcome(self.action, "FAILED")
        self.assertEqual(self.post(payload).json()["results"][0]["reason"], "NODE_REFUSED")
        self.assertEqual(self.state()["revision"], 0)
        self.assertEqual(self.state()["changes"], [])
        self.assertEqual(self.post(outcome(self.action)).status_code, 409)

    def test_validation(self):
        payload = outcome(self.action)
        self.assertEqual(self.post(dict(payload, actionId="unknown")).status_code, 404)
        self.assertEqual(self.post(dict(payload, results=[])).status_code, 422)
        for field in ("objectInstance", "attribute", "status"):
            bad = outcome(self.action)
            bad["results"][0][field] = "FAILED"
            self.assertEqual(self.post(bad).status_code, 409)
        self.post(payload).raise_for_status()
        self.assertEqual(self.post(payload).status_code, 409)
        self.assertEqual(self.state()["changes"][0]["status"], "ACTIVE")

    def test_rollback_refused(self):
        self.post(outcome(self.action)).raise_for_status()
        self.now += 10
        send(self.client, "fm", self.now-1)
        state = self.state()
        self.assertEqual(state["changes"][0]["status"], "ROLLBACK_PENDING")
        record = self.client.get("/actions").json()[state["pending_action"]]
        self.assertNotEqual(record["actionId"], self.action["actionId"])
        self.post(outcome(record, "FAILED")).raise_for_status()
        self.assertEqual(self.state()["changes"][0]["status"], "ROLLBACK_FAILED")
        self.assertEqual(self.state()["cioRsrpOffsetSsb"], 3)
