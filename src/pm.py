from .identifiers import cell, stamp
from .frames import append_row
from .counters import COUNTERS
import math


class PM:
    def populate(self, payload, frame):
        for period in payload["rops"]:
            for element in period["managedElements"]:
                for obj in element["counterInfo"]:
                    row = dict(target=cell(obj["objectInstance"]), startTime=period["startTime"],
                               endTime=period["endTime"], suspect=element.get("suspect", False))
                    for counter in obj["counters"]:
                        name = counter["counterName"]
                        if name in row:
                            raise ValueError("Repeated or reserved PM column")
                        if name not in frame.columns:
                            raise ValueError("Counter outside the configured PM schema")
                        row[name] = counter["value"]
                    append_row(frame, row)


    def parse(self, frame):
        for row in frame.to_dict("records"):
            start, end = stamp(row["startTime"]), stamp(row["endTime"])
            if row["suspect"] or start >= end:
                continue
            for name in COUNTERS:
                if row.get(name) is not None and not math.isfinite(float(row[name])):
                    raise ValueError("Non-finite counter")
            for name in COUNTERS[2:4]:
                if row.get(name) is not None and not 0 <= float(row[name]) <= 100:
                    raise ValueError("Invalid PRB percentage")
            if any(row.get(k) is None for k in COUNTERS[:2]):
                continue
            attempts, successes = (int(row[name]) for name in COUNTERS[:2])
            if attempts > 0 and 0 <= successes <= attempts:
                yield row["target"], end, (start, 100 * successes / attempts)
