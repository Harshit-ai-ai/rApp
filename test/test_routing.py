from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient

from src.frames import FrameBuilder
from src.data_processor import DataProcessor
from src.main import app, read_config
from .demo import sample, TARGET, send


class RoutingTests(TestCase):
    def test_columns_first(self):
        cfg = read_config()
        cfg["pmDataSubscription"]["counter_names"].reverse()
        builder = FrameBuilder(cfg)
        for kind, width in (("pm", 24), ("fm", 11), ("cm", 5)):
            frame = builder.empty(kind)
            self.assertEqual(frame.shape, (0, width))
            columns = list(frame)
            DataProcessor().process(kind, sample(kind), frame)
            self.assertEqual(list(frame), columns)
            self.assertFalse(frame.empty)
            self.assertTrue(builder.templates[kind].empty)
            if kind == "pm":
                self.assertEqual(columns[4:], cfg["pmDataSubscription"]["counter_names"])
                self.assertEqual(frame.shape, (3, 24))
                self.assertEqual(frame.iloc[0]["RRC.ConnEstabAtt.Tot"], 1840)

    def test_independent_workers(self):
        builder = FrameBuilder(read_config())
        processor = DataProcessor()
        def populate(value):
            payload = sample("pm")
            payload["rops"][0]["managedElements"][0]["counterInfo"][0]["counters"][0]["value"] = value
            frame = builder.empty("pm")
            processor.process("pm", payload, frame)
            return frame.iloc[0]["RRC.ConnEstabAtt.Tot"]
        with ThreadPoolExecutor(3) as pool:
            self.assertEqual(list(pool.map(populate, [2000,3000,4000])), [2000,3000,4000])

    def test_unknown_counter(self):
        payload = sample("pm")
        payload["rops"][0]["managedElements"][0]["counterInfo"][0]["counters"][0]["counterName"] = "outside"
        with self.assertRaises(ValueError):
            DataProcessor().process("pm", payload, FrameBuilder(read_config()).empty("pm"))

    def test_pending_cell_skips_inference(self):
        cfg = dict(read_config(), rejectRepeatedJobId=False)
        with patch("src.application.read_config", return_value=cfg), TestClient(app) as client:
            app.state.engine.clock = lambda: 1800000000
            send(client, "pm", 1799999999)
            client.post("/changes", json=dict(target=TARGET, offset=3, expected_revision=0)).raise_for_status()
            result = client.post("/callbacks/pm", json=sample("pm")).raise_for_status().json()
            self.assertEqual(result["modes"][TARGET], "PENDING")
            self.assertEqual(len(result["predictions"]), 2)
            self.assertNotIn(TARGET, [p["target"] for p in result["predictions"]])
