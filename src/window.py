from dataclasses import dataclass, field
from uuid import uuid4


@dataclass
class MonitoringWindow:
    target: str
    previous: int
    applied: int
    revision: int
    baseline: float
    start: float
    end: float
    change_id: str = field(default_factory=lambda: uuid4().hex)
    samples: dict = field(default_factory=dict)
    status: str = "ACTIVE"
    reason: str = ""
