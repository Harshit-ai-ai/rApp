from unittest import TestCase
from src.config import read_config
from src.frames import FrameBuilder
from src.data_processor import DataProcessor
from .demo import sample


class ConfigColumns(TestCase):
    def test_order_and_optional_values(self):
        for kind, extra, count in (("fm", "customAlarm", 1), ("cm", "subscriptionId", 2)):
            with self.subTest(kind=kind):
                cfg = read_config()
                columns = cfg[kind+"DataSubscription"]["columns"]
                columns.reverse()
                columns.insert(0, extra)
                builder = FrameBuilder(cfg)
                frame = builder.empty(kind)
                self.assertTrue(frame.empty)
                self.assertEqual(list(frame), columns)
                payload = sample(kind)
                if kind == "fm":
                    payload["notifications"][0][extra] = "example"
                DataProcessor().process(kind, payload, frame)
                self.assertEqual(list(frame), columns)
                expected = "example" if kind == "fm" else payload[extra]
                self.assertEqual(frame[extra].tolist(), [expected] * count)
                self.assertTrue(builder.empty(kind).empty)

    def test_invalid_schemas(self):
        for kind in ("fm", "cm"):
            for invalid in (None, ["eventTime"], ["eventTime", "eventTime"], [""]):
                with self.subTest(kind=kind, columns=invalid):
                    cfg = read_config()
                    cfg[kind+"DataSubscription"]["columns"] = invalid
                    with self.assertRaises(ValueError):
                        FrameBuilder(cfg)
