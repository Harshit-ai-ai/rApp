import logging
from .logger import log
from threading import Lock
from uuid import UUID


class DuplicateTransaction(Exception):
    pass


class TransactionRegistry:
    def __init__(self, enabled=True, strict_jobs=False):
        self.enabled = enabled
        self.strict_jobs = strict_jobs
        self._seen = set()
        self._lock = Lock()

    def dispatch(self, job, kind, payload, submit):
        keys = set()
        if self.strict_jobs and kind != "cm":
            keys.add(("jobId", job))
        if self.enabled:
            raw = payload.get("transactionId")
            if kind != "cm" or "transactionId" in payload:
                if not isinstance(raw, str) or not raw or str(UUID(raw)) != raw.lower():
                    raise ValueError("Expected a hyphenated UUID transactionId")
                keys.add(("transactionId", raw.lower()))
            if kind == "cm":
                keys.add(("sequenceNo", job, payload["href"], int(payload["sequenceNo"])))
                if "notificationId" in payload:
                    keys.add(("notificationId", job, payload["href"], str(payload["notificationId"])))
        with self._lock:
            conflicts = keys & self._seen
            if conflicts:
                raise DuplicateTransaction("Duplicate " + ", ".join(sorted(k[0] for k in conflicts)))
            self._seen.update(keys)

        log("delivery.accepted", job=job, checks=len(keys))

        def release_on_failure(future):
            if future.cancelled() or future.exception() is not None:
                with self._lock:
                    self._seen.difference_update(keys)
                log("delivery.released", logging.WARNING, job=job)

        try:
            task = submit(kind, payload)
        except Exception:
            with self._lock:
                self._seen.difference_update(keys)
            raise
        task.add_done_callback(release_on_failure)
        return task
