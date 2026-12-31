from .action_demo import outcome
from src.action_registry import Outcome
import unittest
from src.main import read_config
from src.engines import MonitoringEngine
from .demo import scenario


class Tests(unittest.TestCase):
    def setUp(self):
        self.now = 100
        self.e = MonitoringEngine(read_config()["monitoring"], lambda: self.now)
        self.e.observe("pm", "A", 99, (1, 99))
        self.e.apply("A", 3, 0)
        self.e.outcome(Outcome(**outcome(list(self.e.actions.records.values())[-1])))
        self.now = 150

    def test_http(self):
        for mode, expected in {"pm": ("ROLLED_BACK", 0), "fm": ("ROLLED_BACK", 0),
                               "healthy": ("COMMITTED", 3), "cm": ("SUPERSEDED", 7),
                               "missing": ("INCONCLUSIVE", 3)}.items():
            with self.subTest(mode=mode):
                self.assertEqual(scenario(mode), expected)

    def test_duplicate_and_stale(self):
        for _ in range(3):
            self.e.observe("pm", "A", 120, (110, 20))
        self.e.observe("pm", "A", 130, (98, 20))
        self.e.observe("fm", "A", 95, ("x", True))
        self.assertEqual(len(self.e.windows["A"].samples), 1)
        self.assertEqual(self.e.windows["A"].status, "ACTIVE")

    def test_revision_guard(self):
        self.e.actuator.write("A", (3, 1), 9)
        self.e.observe("fm", "A", 120, ("x", True))
        self.assertEqual(self.e.actuator.read("A"), (9, 2))
        self.assertEqual(self.e.windows["A"].status, "SUPERSEDED")

    def test_two_cells(self):
        self.e.observe("pm", "B", 145, (110, 99))
        with self.assertRaises(ValueError):
            self.e.apply("B", 4, 5)
        self.e.apply("B", 4, 0)
        self.e.outcome(Outcome(**outcome(list(self.e.actions.records.values())[-1])))
        self.e.observe("fm", "A", 149, ("x", True))
        self.e.outcome(Outcome(**outcome(list(self.e.actions.records.values())[-1])))
        self.assertEqual(self.e.windows["B"].status, "ACTIVE")
        self.assertEqual(self.e.windows["A"].status, "ROLLED_BACK")
