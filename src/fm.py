from .identifiers import cell, stamp


class FM:
    def parse(self, frame):
        for alarm in frame.to_dict("records"):
            clear = alarm["notificationType"] == "notifyClearedAlarm" or alarm.get("perceivedSeverity") == "CLEARED"
            if clear or (alarm.get("perceivedSeverity") == "CRITICAL" and
                         alarm.get("specificProblem") in self.problems):
                yield cell(alarm["href"]), stamp(alarm["eventTime"]), (str(alarm["alarmId"]), not clear)
