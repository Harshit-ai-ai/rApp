import logging
from .logger import log
from copy import deepcopy
from threading import Lock


class SubscriptionRegistry:
    def __init__(self):
        self._jobs = {}
        self._entries = {}
        self._lock = Lock()

    def add(self, job_id, kind, reply=None):
        with self._lock:
            if job_id in self._jobs:
                raise ValueError("Duplicate registration ID")
            log("subscription.registered", job=job_id, kind=kind)
            self._jobs[job_id] = kind
            self._entries[job_id] = dict(kind=kind, registration=deepcopy(reply), reports=[])

    def snapshot(self):
        return self._jobs.copy()

    def records(self):
        with self._lock:
            return deepcopy(self._entries)

    def store(self, kind, payload, rows, events, result):
        job = self.validate(kind, payload)
        entry = deepcopy(dict(raw=payload, dataframe=rows, events=events, result=result))
        with self._lock:
            self._entries[job]["reports"].append(entry)
            log("registry.stored", job=job, kind=kind, reports=len(self._entries[job]["reports"]),
                  items=result["items_processed"], predictions=len(result["predictions"]))

    def validate(self, kind, payload):
        field = "subscriptionId" if kind == "cm" else "jobId"
        job = payload.get(field)
        if not isinstance(job, str) or self._jobs.get(job) != kind:
            log("job.rejected", logging.WARNING, job=job, kind=kind)
            raise ValueError(f"Unknown or mismatched {field} for {kind}")
        return job
