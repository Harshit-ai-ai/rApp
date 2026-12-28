from dataclasses import asdict
from time import time

from .actuator import Actuator
from .rollback import RollbackEngine
from .window import MonitoringWindow
from .identifiers import PARAM


class MonitoringEngine:
    def __init__(self, settings, clock=time):
        self.cfg = settings
        self.clock = clock
        self.actuator = Actuator(settings["initialOffset"])
        self.rollback = RollbackEngine(self.actuator)
        self.windows = {}
        self.history = []
        self.pm = {}
        self.cm_sequence = {}
        self.alarms = {}
        self.alarm_times = {}
        self.changed_at = {}

    def expire(self):
        for w in self.windows.values():
            if w.status == "ACTIVE" and self.clock() >= w.end:
                enough = len(w.samples) >= self.cfg["minSamples"]
                w.status = "RETAINED" if enough else "INCONCLUSIVE"
                w.reason = "Window ended" if enough else "Insufficient PM samples, review required"

    def apply(self, target, offset, expected_revision):
        self.expire()
        old = self.windows.get(target)
        if old and old.status in ("ACTIVE", "RESTORE_FAILED", "INCONCLUSIVE"):
            raise ValueError("Target under observation or awaiting review")
        if self.alarms.get(target):
            raise ValueError("Relevant alarm already active")
        current = self.actuator.read(target)
        if current[1] != expected_revision or current[0] == offset:
            raise ValueError("Stale recommendation or unchanged value")
        baseline = self.pm.get(target)
        if not baseline or self.clock() - baseline[0] > self.cfg["baselineMaxAgeSeconds"]:
            raise ValueError("Send a recent valid PM baseline first")
        if baseline[2] != current[1]:
            raise ValueError("New PM baseline needed after configuration change")
        value, revision = self.actuator.write(target, current, offset)
        start = self.clock()
        w = MonitoringWindow(target, current[0], value, revision, baseline[1],
                             start, start + self.cfg["windowSeconds"])
        self.changed_at[target] = start
        self.windows[target] = w
        self.history.append(w)
        return asdict(w)

    def observe(self, kind, target, timestamp, data):
        self.expire()
        w = self.windows.get(target)
        active = w and w.status == "ACTIVE" and w.start <= timestamp < w.end
        if timestamp > self.clock():
            return
        if kind == "cm":
            sequence, value = data
            if sequence <= self.cm_sequence.get(target, -1):
                return
            self.cm_sequence[target] = sequence
            if timestamp < self.changed_at.get(target, -1):
                return
            current = self.actuator.read(target)
            if current[0] != value:
                self.actuator.write(target, current, value)
                self.changed_at[target] = timestamp
                if active:
                    w.status, w.reason = "SUPERSEDED", "External CM change"
        elif kind == "fm":
            alarm_id, raised = data
            key = (target, alarm_id)
            if timestamp <= self.alarm_times.get(key, -1):
                return
            self.alarm_times[key] = timestamp
            alarms = self.alarms.setdefault(target, set())
            if not raised:
                alarms.discard(alarm_id)
            elif alarm_id not in alarms:
                alarms.add(alarm_id)
                if active:
                    self.restore(w, "Relevant critical alarm")
        else:
            start, rate = data
            if start < self.changed_at.get(target, -1):
                return
            if timestamp > self.pm.get(target, (-1,))[0]:
                self.pm[target] = (timestamp, rate, self.actuator.read(target)[1])
            if active and start >= w.start and timestamp not in w.samples:
                w.samples[timestamp] = rate
                if len(w.samples) >= self.cfg["minSamples"]:
                    mean = sum(w.samples.values()) / len(w.samples)
                    if w.baseline - mean >= self.cfg["dropPercentagePoints"]:
                        self.restore(w, "RRC success rate degraded")

    def snapshot(self, target):
        self.expire()
        value, revision = self.actuator.read(target)
        return {"target": target, PARAM: value, "revision": revision,
                "latest_pm": self.pm.get(target),
                "alarms": sorted(self.alarms.get(target, set())),
                "changes": [asdict(w) for w in self.history if w.target == target]}

    def restore(self, window, reason):
        self.rollback.rollback(window, reason)
        if window.status == "ROLLED_BACK":
            self.changed_at[window.target] = self.clock()
