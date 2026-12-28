<<<<<<< HEAD
from datetime import datetime
from .engines import PARAM


def stamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not dt.tzinfo:
        raise ValueError("Timezone required")
    return dt.timestamp()


def cell(name):
    return name.lstrip("/").replace(",NRCellCU=", ",NRCell=")


class PM:
    def parse(self, report):
        for period in report["rops"]:
            start, end = stamp(period["startTime"]), stamp(period["endTime"])
            for element in period["managedElements"]:
                if element.get("suspect") or start >= end:
                    continue
                for obj in element["counterInfo"]:
                    values = {c["counterName"]: int(c["value"]) for c in obj["counters"]}
                    attempts = values.get("RRC.ConnEstabAtt.Tot", 0)
                    successes = values.get("RRC.ConnEstabSucc.Tot", -1)
                    if attempts > 0 and 0 <= successes <= attempts:
                        yield cell(obj["objectInstance"]), end, (start, 100 * successes / attempts)


class FM:
    def parse(self, report):
        for alarm in report["notifications"]:
            clear = alarm["notificationType"] == "notifyClearedAlarm" or alarm.get("perceivedSeverity") == "CLEARED"
            if clear or (alarm.get("perceivedSeverity") == "CRITICAL" and
                         alarm.get("specificProblem") in self.problems):
                yield cell(alarm["href"]), stamp(alarm["eventTime"]), (str(alarm["alarmId"]), not clear)


class CM:
    def parse(self, report):
        # Fixture convention: last occurrence contains the current value.
        values = [int(v[PARAM]) for v in report["attributeListValueChanges"] if PARAM in v]
        if values:
            yield cell(report["href"]), stamp(report["eventTime"]), (int(report["sequenceNo"]), values[-1])
=======
"""Compatibility imports for the original module."""
from .pm import PM
from .fm import FM
from .cm import CM
from .identifiers import cell, stamp

__all__ = ["PM", "FM", "CM", "cell", "stamp"]
>>>>>>> e19bf14 (rapp skeleton including model)
