from .action_registry import ActionRegistry
import logging
from .logger import log
from dataclasses import asdict
from time import time

from .actuator import Actuator
from .rollback import RollbackEngine
from .window import MonitoringWindow
from .identifiers import PARAM


class MonitoringEngine:
    def __init__(self, settings, clock=time):
        self.cfg = settings
        log("monitor.initialized", seconds=settings["windowSeconds"], minimum=settings["minSamples"],
              threshold=settings["dropPercentagePoints"])
        self.clock = clock
        self.actuator = Actuator(settings["initialOffset"])
        self.actions = ActionRegistry(self.actuator)
        self.rollback = RollbackEngine(self.actuator, self.actions)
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
                w.status = "COMMITTED" if enough else "INCONCLUSIVE"
                w.reason = "Window ended" if enough else "Insufficient PM samples, review required"

                log("window.expired", logging.INFO if enough else logging.WARNING,
                      target=w.target, change=w.change_id, status=w.status, samples=len(w.samples))

    def apply(self, target, offset, expected_revision):
        self.expire()
        old = self.windows.get(target)
        if old and old.status in ("ACTIVE", "ROLLBACK_FAILED", "ROLLBACK_PENDING", "INCONCLUSIVE"):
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
        return self.actions.submit(target, current, offset, baseline[1], "Optimization")

    def outcome(self, outcome):
        record = self.actions.resolve(outcome)
        target = record["target"]
        expected = (record["previous"], record["expected_revision"])
        rollback = record["action_type"] == "ROLLBACK"
        if outcome.status == "FAILED":
            if rollback:
                w = self.windows[target]
                w.status = "ROLLBACK_FAILED"
                w.reason = outcome.results[0].reason or "Restoration refused"
                log("rollback.result", logging.ERROR, target=target, status=w.status)
            return dict(record)
        current = self.actuator.read(target)
        offset = record["requested"]
        if current == expected:
            value, revision = self.actuator.write(target, expected, offset)
        elif current == (offset, expected[1] + 1):
            # CM notification for the requested value arrived before the callback.
            value, revision = current
        else:
            record["local_status"] = "SUPERSEDED"
            if rollback:
                self.windows[target].status = "SUPERSEDED"
            log("action.superseded", logging.WARNING, target=target)
            return dict(record)
        start = self.clock()
        self.changed_at[target] = start
        if rollback:
            self.windows[target].status = "ROLLED_BACK"
            log("rollback.result", target=target, status="ROLLED_BACK")
            return dict(record)
        w = MonitoringWindow(target, expected[0], value, revision, record["baseline"],
                             start, start + self.cfg["windowSeconds"], change_id=record["change_id"])
        self.windows[target] = w
        self.history.append(w)
        log("window.opened", target=target, change=w.change_id, baseline=w.baseline,
              revision=revision, start=w.start, end=w.end)
        if self.alarms.get(target):
            self.restore(w, "Alarm active at confirmation")
        return dict(record)

    def observe(self, kind, target, timestamp, data):
        self._record(kind, target, timestamp, data, monitor=True)

    def update_state(self, kind, target, timestamp, data):
        """Maintain baselines, alarm and CM state without evaluating a window."""
        self._record(kind, target, timestamp, data, monitor=False)

    def _record(self, kind, target, timestamp, data, monitor):
        self.expire()
        w = self.windows.get(target)
        active = monitor and w and w.status == "ACTIVE" and w.start <= timestamp < w.end
        log("event.observed", logging.DEBUG, kind=kind, target=target, timestamp=timestamp)
        if timestamp > self.clock():
            return
        if kind == "cm":
            sequence, value = data
            log("cm.received", target=target, sequence=sequence, value=value)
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
                    log("window.superseded", logging.WARNING, target=target, change=w.change_id)
                    w.status, w.reason = "SUPERSEDED", "External CM change"
        elif kind == "fm":
            alarm_id, raised = data
            log("fm.received", target=target, alarm=alarm_id, raised=raised)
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
            log("pm.measured", target=target, rrc_success=round(rate, 3))
            if start < self.changed_at.get(target, -1):
                return
            if timestamp > self.pm.get(target, (-1,))[0]:
                self.pm[target] = (timestamp, rate, self.actuator.read(target)[1])
            if active and start >= w.start and timestamp not in w.samples:
                w.samples[timestamp] = rate
                log("window.sample", target=target, change=w.change_id, samples=len(w.samples), rate=rate)
                if len(w.samples) >= self.cfg["minSamples"]:
                    mean = sum(w.samples.values()) / len(w.samples)
                    log("window.evaluated", target=target, change=w.change_id, baseline=w.baseline, mean=mean)
                    if w.baseline - mean >= self.cfg["dropPercentagePoints"]:
                        self.restore(w, "RRC success rate degraded")

    def snapshot(self, target):
        self.expire()
        value, revision = self.actuator.read(target)
        return {"target": target, PARAM: value, "revision": revision,
                "pending_action": self.actions.pending.get(target),
                "latest_pm": self.pm.get(target),
                "alarms": sorted(self.alarms.get(target, set())),
                "changes": [asdict(w) for w in self.history if w.target == target]}

    def restore(self, window, reason):
        log("rollback.requested", logging.WARNING, target=window.target, change=window.change_id, reason=reason)
        self.rollback.rollback(window, reason)
