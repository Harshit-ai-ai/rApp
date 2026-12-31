"""Build empty tables once at startup. Each report owns a separate copy."""
import pandas as pd

PM_META = ("target", "startTime", "endTime", "suspect")


def configured_columns(cfg, kind, required):
    path = f"{kind}DataSubscription"
    names = cfg[path].get("columns")
    if not isinstance(names, list) or not all(
        isinstance(n, str) and n and n.strip() == n for n in names
    ):
        raise ValueError(f"{path}.columns must be a list of non-empty column names")
    if len(names) != len(set(names)):
        raise ValueError(f"Duplicate column in {path}.columns")
    missing = required.difference(names)
    if missing:
        raise ValueError(f"{path}.columns missing required fields: {sorted(missing)}")
    return tuple(names)


class FrameBuilder:
    def __init__(self, cfg):
        names = cfg["pmDataSubscription"]["counter_names"]
        if not isinstance(names, list) or not all(isinstance(n, str) and n.strip() for n in names):
            raise ValueError("Expected a list of PM counter names")
        columns = PM_META + tuple(names)
        if len(set(columns)) != len(columns):
            raise ValueError("Repeated or reserved PM column in configuration")
        # These fields are consumed by parsers and routing. Config controls order and extras.
        fm = configured_columns(cfg, "fm", {
            "href", "notificationType", "eventTime", "alarmId", "perceivedSeverity", "specificProblem"
        })
        cm = configured_columns(cfg, "cm", {"target", "eventTime", "sequenceNo", "parameter", "value"})
        self.templates = {
            kind: pd.DataFrame(columns=cols, dtype=object)
            for kind, cols in (("pm", columns), ("fm", fm), ("cm", cm))
        }

    def empty(self, kind):
        # New indexes and data for every worker, even for simultaneous PM reports.
        return self.templates[kind].copy(deep=True)


def append_row(frame, row):
    frame.loc[len(frame)] = pd.Series(row, index=frame.columns, dtype=object).where(lambda s: s.notna(), None)
