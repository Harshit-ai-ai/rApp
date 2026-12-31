"""Build empty tables once at startup. Each report owns a separate copy."""
import pandas as pd

PM_META = ("target", "startTime", "endTime", "suspect")
FM_COLUMNS = ("href", "notificationId", "notificationType", "eventTime", "systemDN",
              "alarmId", "alarmType", "probableCause", "specificProblem",
              "perceivedSeverity", "additionalText")
CM_COLUMNS = ("target", "eventTime", "sequenceNo", "parameter", "value")


class FrameBuilder:
    def __init__(self, cfg):
        names = cfg["pmDataSubscription"]["counter_names"]
        if not isinstance(names, list) or not all(isinstance(n, str) and n.strip() for n in names):
            raise ValueError("Expected a list of PM counter names")
        columns = PM_META + tuple(names)
        if len(set(columns)) != len(columns):
            raise ValueError("Repeated or reserved PM column in configuration")
        self.templates = {
            kind: pd.DataFrame(columns=cols, dtype=object)
            for kind, cols in (("pm", columns), ("fm", FM_COLUMNS), ("cm", CM_COLUMNS))
        }

    def empty(self, kind):
        # New indexes and data for every worker, even for simultaneous PM reports.
        return pd.DataFrame(columns=self.templates[kind].columns.tolist(), dtype=object)


def append_row(frame, row):
    frame.loc[len(frame)] = pd.Series(row, index=frame.columns, dtype=object).where(lambda s: s.notna(), None)
