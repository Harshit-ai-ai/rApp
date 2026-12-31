from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from src.main import app, read_config
from src.registry import SubscriptionRegistry
from .demo import sample, TARGET, iso


class Pipeline(TestCase):
    def test_registry_and_frame(self):
        with TestClient(app) as client:
            for kind in ("pm", "fm", "cm"):
                payload = sample(kind)
                payload["extra"] = {"nested": [42]}
                url = "/callbacks/" + kind
                result = client.post(url, json=payload).json()
                self.assertEqual(client.post(url, json=payload).status_code, 409)
                job = payload.get("jobId") or payload["subscriptionId"]
                item = client.get("/registry").json()[job]
                self.assertTrue(item["registration"])
                saved = item["reports"][0]
                self.assertEqual(saved["raw"], payload)
                self.assertEqual(saved["result"], result)
                self.assertEqual(len(saved["events"]), result["events_parsed"])
                if kind == "pm":
                    self.assertEqual(result["frame_shape"], [3, 24])
                    self.assertEqual(result["items_processed"], 60)
                    self.assertEqual([x["load"] for x in result["predictions"]], ["LOW","MEDIUM","HIGH"])
                    self.assertEqual(len({x["target"] for x in result["predictions"]}), 3)

    def test_job_and_transaction_independent(self):
        registry = SubscriptionRegistry()
        registry.add("a", "pm")
        with self.assertRaises(ValueError):
            registry.add("a", "pm")
        cfg = dict(read_config(), rejectRepeatedJobId=True)
        with patch("src.application.read_config", return_value=cfg), TestClient(app) as client:
            pm = sample("pm")
            self.assertEqual(client.post("/callbacks/pm", json=pm).status_code, 200)
            fm = dict(sample("fm"), transactionId=pm["transactionId"])
            self.assertEqual(client.post("/callbacks/fm", json=fm).status_code, 409)
            pm["transactionId"] = str(uuid4())
            self.assertEqual(client.post("/callbacks/pm", json=pm).status_code, 409)

    def test_mixed_modes(self):
        cfg = dict(read_config(), rejectRepeatedJobId=False)
        with patch("src.application.read_config", return_value=cfg), TestClient(app) as client:
            now = 1800000000
            app.state.engine.clock = lambda: now
            report = sample("pm")
            def deliver():
                report["transactionId"] = str(uuid4())
                report["rops"][0].update(startTime=iso(now-900), endTime=iso(now))
                return client.post("/callbacks/pm", json=report).json()
            self.assertEqual(len(deliver()["predictions"]), 3)
            client.post("/changes", json=dict(target=TARGET, offset=3, expected_revision=0)).raise_for_status()
            from .action_demo import outcome
            client.post("/callbacks/action", json=outcome(next(iter(client.get("/actions").json().values())))).raise_for_status()
            now += 900
            result = deliver()
            self.assertEqual(result["modes"][TARGET], "MONITORING")
            self.assertEqual(len(result["predictions"]), 2)
            self.assertNotIn(TARGET, [p["target"] for p in result["predictions"]])

    def test_concurrency_and_retry(self):
        with TestClient(app) as client, ThreadPoolExecutor(4) as pool:
            report = sample("pm")
            def send(_):
                return client.post("/callbacks/pm", json=report).status_code
            bad = dict(report, rops=None)
            self.assertEqual(client.post("/callbacks/pm", json=bad).status_code, 422)
            self.assertEqual(sorted(pool.map(send, range(4))), [200,409,409,409])
