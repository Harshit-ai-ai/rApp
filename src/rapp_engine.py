"""Per-cell decisions run serially after parallel report processing."""
import logging
from .identifiers import cell, stamp
from .model import COUNTERS, ModelClient
from .logger import log


class RappEngine:
    def __init__(self, monitoring, cfg):
        self.monitoring = monitoring
        self.model = ModelClient()
        self.problems = set(cfg["fmDataSubscription"]["alarm_names"])

    def mode(self, target):
        if target in self.monitoring.actions.pending:
            return "PENDING"
        watch = self.monitoring.windows.get(target)
        return "MONITORING" if watch and watch.status == "ACTIVE" else "INFERENCE"

    def route(self, kind, events, rows):
        self.monitoring.expire()
        targets = (cell(row["href"]) if kind == "fm" else row["target"] for row in rows)
        modes = {target: self.mode(target) for target in targets}
        for target, mode in modes.items():
            log("cell.route", target=target, mode=mode, kind=kind)

        for target, timestamp, data in events:
            if kind == "fm":
                clear = data["notificationType"] == "notifyClearedAlarm" or data["perceivedSeverity"] == "CLEARED"
                if not clear and (data["perceivedSeverity"] != "CRITICAL" or data["specificProblem"] not in self.problems):
                    continue
                data = (str(data["alarmId"]), not clear)
            if self.mode(target) == "MONITORING":
                self.monitoring.observe(kind, target, timestamp, data)
            else:
                # Keep state current even before a window opens or while waiting for approval.
                self.monitoring.update_state(kind, target, timestamp, data)

        batch = []
        if kind == "pm":
            valid = {(target, ts) for target, ts, _ in events}
            for row in rows:
                target = row["target"]
                if modes[target] != "INFERENCE" or self.mode(target) != "INFERENCE":
                    continue
                if row["suspect"] or (target, stamp(row["endTime"])) not in valid:
                    continue
                if all(row.get(k) is not None for k in COUNTERS):
                    batch.append(dict(target=target, endTime=row["endTime"],
                                      counters={k: row[k] for k in COUNTERS}))
        log("model.batch", logging.DEBUG, eligible=len(batch), kind=kind)
        return modes, self.model.predict(batch) if batch else []
