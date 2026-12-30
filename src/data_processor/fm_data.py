import pandas as pd

class FMData:

    COLUMNS = [
        "GNB",
        "Cell",
        "Timestamp",
        "specificProblem",
        "alarmId",
        "alarmType",
        "probableCause",
        "severity",
        "additionalText"
    ]

    def __init__(self):
        self.fm_records = []

    def add_row(self, gnb, cell, timestamp, alrams):
        row = {
            "GNB": gnb,
            "Cell": cell,
            "Timestamp": timestamp,
            "specificProblem": alarms.get("specificProblem"),
            "alarmId": alarms.get("alarmId"),
            "alarmType": alarms.get("alarmType"),
            "probableCause": alarms.get("probableCause"),
            "severity": alarms.get("perceivedSeverity"),
            "additionalText": alarms.get("additionalText"),
        }
        self.fm_records.append(row)

    def get_dataframe(self):
        return pd.DataFrame(self.fm_records, columns=self.COLUMNS)
