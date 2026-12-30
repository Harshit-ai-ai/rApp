import pandas as pd

class CMData:

   INTIAL_SNAPSHOT_COLUMNS = [
        "GNB",
        "Cell",
        "Timestamp",
        "param1",
        "param2",
        "param3",
        "param4",
        "param5",
        "param6"
    ]

    CHANGE_HISTORY_COLUMNS = [
        "GNB",
        "Cell",
        "Timestamp",
        "NotificationId",
        "SubscriptionId",
        "Parameter",
        "oldValue",
        "newValue"
    ]

    def __init__(self):
        self.initial_snapshot = []
        self.cm_change_history = []

