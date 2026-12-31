"""Access only from the ordered state executor."""
from copy import deepcopy
from typing import Literal
from uuid import uuid4
from pydantic import BaseModel, Field, AwareDatetime
from .identifiers import PARAM, cell
from .logger import log

Status = Literal["APPLIED", "FAILED"]


class Result(BaseModel):
    objectInstance: str
    attribute: str
    status: Status
    reason: str | None = None
    detail: str | None = None


class Outcome(BaseModel):
    actionId: str
    status: Status
    eventTime: AwareDatetime
    results: list[Result] = Field(min_length=1, max_length=1)


class ActionRegistry:
    def __init__(self, actuator):
        self.actuator = actuator
        self.records = {}
        self.pending = {}

    def submit(self, target, expected, value, baseline, reason, window=None):
        if target in self.pending:
            raise ValueError("Action already pending for this cell")
        reply = self.actuator.request(target, expected, value, reason)
        key = reply["actionId"]
        if not key or key in self.records or reply["status"] != "PENDING_APPROVAL":
            raise ValueError("Invalid SMO acknowledgement")
        record = dict(reply, target=target, attribute=PARAM, previous=expected[0],
                      expected_revision=expected[1], requested=value, baseline=baseline,
                      action_type="ROLLBACK" if window else "OPTIMIZATION",
                      change_id=window.change_id if window else uuid4().hex, rationale=reason)
        self.records[key] = record
        self.pending[target] = key
        log("action.pending", action=key, target=target, kind=record["action_type"])
        return deepcopy(record)

    def resolve(self, outcome):
        record = self.records.get(outcome.actionId)
        if record is None:
            raise KeyError("Unknown actionId")
        target = record["target"]
        if self.pending.get(target) != outcome.actionId:
            raise ValueError("Action already finalized")
        result = outcome.results[0]
        if (cell(result.objectInstance), result.attribute, result.status) != (target, PARAM, outcome.status):
            raise ValueError("Target, attribute or status mismatch")
        del self.pending[target]
        record.update(outcome.model_dump(mode="json"))
        log("action.outcome", action=outcome.actionId, target=target, status=outcome.status)
        return record
