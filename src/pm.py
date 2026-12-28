from .identifiers import stamp
from .model import COUNTERS
import math


class PM:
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
            attempts, successes = (int(row[name]) for name in COUNTERS[:2])
            if attempts > 0 and 0 <= successes <= attempts:
                yield row["target"], end, (start, 100 * successes / attempts)
