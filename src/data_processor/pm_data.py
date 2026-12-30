import pandas as pd

class InferencePMData:

    COLUMNS = [
        "GNB",
        "Cell",
        "Timestamp",
        "RRC.ConnEstabAtt.Tot",
        "RRC.ConnEstabSucc.Tot"
    ]

    def __init__(self):
        self.pm_records = []

    def add_row(self, gnb, cell, timestamp, counters):
        row = {
            "GNB": gnb,
            "Cell": cell,
            "Timestamp": timestamp,
            "RRC.ConnEstabAtt.Tot": counters.get("RRC.ConnEstabAtt.Tot"),
            "RRC.ConnEstabSucc.Tot": counters.get("RRC.ConnEstabSucc.Tot")
        }
        self.pm_records.append(row)

    def get_dataframe(self):
        return pd.DataFrame(self.pm_records, columns=self.COLUMNS)


class MonitoringPMData:

    COLUMNS = [
        "GNB",
        "Cell",
        "Timestamp",
        "RRC.ConnEstabAtt.Tot",
        "RRC.ConnEstabSucc.Tot"
    ]

    def __init__(self):
        self.pm_records = []

    def add_row(self, gnb, cell, timestamp, counters):
        row = {
            "GNB": gnb,
            "Cell": cell,
            "Timestamp": timestamp,
            "RRC.ConnEstabAtt.Tot": counters.get("RRC.ConnEstabAtt.Tot"),
            "RRC.ConnEstabSucc.Tot": counters.get("RRC.ConnEstabSucc.Tot")
        }
        self.pm_records.append(row)

    def get_dataframe(self):
        return pd.DataFrame(self.pm_records, columns=self.COLUMNS)


pm = InferencePMData()

pm.add_row("gnb99", "60", "12:00", {"RRC.ConnEstabAtt.Tot": 1840})
pm.add_row("gnb99", "61", "12:00", {"RRC.ConnEstabAtt.Tot": 2000})

df = pm.get_dataframe()
print(df)
result = df[
    (df["GNB"] == "gnb99") &
    (df["Cell"] == "60") &
    (df["Timestamp"] == "12:00")
]

print(result["RRC.ConnEstabAtt.Tot"].values[0])
print(result["RRC.ConnEstabSucc.Tot"].values)
