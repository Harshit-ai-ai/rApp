from .model import COUNTERS, ModelClient
from .identifiers import cell
from .identifiers import stamp
from .pm import PM
from .fm import FM
from .cm import CM


class DataProcessor:
    def __init__(self, cfg):
        fm = FM()
        fm.problems = cfg["fmDataSubscription"]["alarm_names"]
        self.parsers = {"fm": fm, "cm": CM(), "pm": PM()}

        self.model = ModelClient()

    def parse(self, kind, frame):
        return list(self.parsers[kind].parse(frame))

    @staticmethod
    def mode(engine, target):
        watch = engine.windows.get(target)
        return "MONITORING" if watch and watch.status == "ACTIVE" else "INFERENCE"

    def route(self, engine, kind, events, rows):
        """Run on the ordered executor so earlier changes are visible."""
        engine.expire()
        modes, batch = {}, []
        if kind == "fm":
            for row in rows:
                target = cell(row["href"])
                modes[target] = self.mode(engine, target)
        elif kind == "cm" or kind == "pm":
            for row in rows:
                target = row["target"]
                modes[target] = self.mode(engine, target)
        valid = {(target, ts) for target, ts, data in events}
        for target, timestamp, data in events:
            modes.setdefault(target, self.mode(engine, target))
            engine.observe(kind, target, timestamp, data)
        if kind == "pm":
            for row in rows:
                target = row["target"]
                if (target, stamp(row["endTime"])) not in valid or row["suspect"]:
                    continue
                if modes[target] == "INFERENCE" and all(row.get(k) is not None for k in COUNTERS):
                    batch.append(dict(target=target, endTime=row["endTime"],
                                      counters={k: row[k] for k in COUNTERS}))
        predictions = self.model.predict(batch) if batch else []
        return modes, predictions
