from .frames import append_row
from .identifiers import cell, stamp


class FM:
    def populate(self, payload, frame):
        for alarm in payload["notifications"]:
            for key in ("href", "notificationType", "eventTime", "alarmId"):
                if alarm.get(key) is None:
                    raise ValueError(f"Missing FM field {key}")
            append_row(frame, alarm)

    def parse(self, frame):
        for alarm in frame.to_dict("records"):
            yield cell(alarm["href"]), stamp(alarm["eventTime"]), alarm
