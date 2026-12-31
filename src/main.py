"""Run with python -m uvicorn src.main:app --reload."""
import logging
from .logger import log
import asyncio
from .action_registry import Outcome
from copy import deepcopy
from .model import model_api

from fastapi import HTTPException

from .application import Application
from .config import read_config  # Backward-compatible import for existing tests.
from .identifiers import cell
from .recommendation import Recommendation
from .transactions import DuplicateTransaction


class SubscriptionManager:
    """Coordinate incoming reports. Registries own the validation rules."""

    def __init__(self, registry, transactions, worker):
        self.registry = registry
        self.transactions = transactions
        self.worker = worker

    def receive(self, kind, payload):
        log("callback.received", kind=kind, job=payload.get("jobId", payload.get("subscriptionId")),
              transaction=payload.get("transactionId"), sequence=payload.get("sequenceNo"))
        job = self.registry.validate(kind, payload)
        log("job.validated", job=job, kind=kind)
        return self.transactions.dispatch(job, kind, payload, self.worker.submit)


class ReportWorker:
    """Share a parsing pool and apply results in ordered submission sequence."""

    def __init__(self, pool, ordered, processor, committer, frames):
        self.frames = frames
        self.pool = pool
        self.ordered = ordered
        self.processor = processor
        self.committer = committer

    def prepare(self, kind, payload):
        log("worker.started", kind=kind)
        frame = self.frames.empty(kind)
        log("frame.created", kind=kind, rows=len(frame), columns=len(frame.columns))
        events = self.processor.process(kind, payload, frame)
        log("frame.populated", kind=kind, rows=len(frame), columns=len(frame.columns))
        log("report.parsed", kind=kind, events=len(events))
        return payload, frame, events

    def submit(self, kind, payload):
        log("worker.submitted", kind=kind)
        parsed = self.pool.submit(self.prepare, kind, payload)
        return self.ordered.submit(self.committer.commit, kind, parsed)


class R1Adapter:
    """Expose the local mock HTTP endpoints."""

    def __init__(self, application):
        self.runtime = application.state
        application.get("/registry")(self.records)
        application.mount("/model", model_api)
        application.get("/ready")(self.ready)
        application.get("/actions")(self.actions)
        application.post("/callbacks/action")(self.outcome)
        application.post("/callbacks/{kind}")(self.callback)
        application.get("/state")(self.state)
        application.post("/changes")(self.change)

    def actions(self):
        return self.runtime.worker.ordered.submit(deepcopy, self.runtime.engine.actions.records).result()

    def outcome(self, payload: Outcome):
        try:
            return self.runtime.worker.ordered.submit(self.runtime.engine.outcome, payload).result()
        except (KeyError, ValueError) as exc:
            log("action.rejected", logging.WARNING, action=payload.actionId, reason=str(exc))
            raise HTTPException(404 if isinstance(exc, KeyError) else 409, str(exc)) from exc

    def records(self):
        return self.runtime.manager.registry.records()

    def ready(self):
        cfg = self.runtime.config
        return {
            "name": cfg["rAppConfiguration"]["rAppName"],
            "workers": cfg["threadConfiguration"]["numberOfWorkerThreads"],
            "subscriptions": self.runtime.manager.registry.snapshot(),
        }

    async def callback(self, kind: str, payload: dict):
        if kind not in {"pm", "fm", "cm"}:
            log("callback.unknown", logging.WARNING, kind=kind)
            raise HTTPException(404, "Unknown report type")
        try:
            future = self.runtime.manager.receive(kind, payload)
            return await asyncio.wrap_future(future)
        except DuplicateTransaction as exc:
            log("callback.duplicate", logging.WARNING, kind=kind, reason=str(exc))
            raise HTTPException(409, str(exc)) from exc
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError) as exc:
            log("callback.invalid", logging.WARNING, kind=kind, error=type(exc).__name__)
            raise HTTPException(422, str(exc)) from exc

    def state(self, target: str):
        return self.runtime.worker.ordered.submit(
            self.runtime.engine.snapshot, cell(target)
        ).result()

    def change(self, request: Recommendation):
        log("change.requested", target=request.target, revision=request.expected_revision, offset=request.offset)
        if set(self.runtime.manager.registry.snapshot().values()) != {"pm", "fm", "cm"}:
            raise HTTPException(409, "All three subscriptions must be enabled")
        try:
            return self.runtime.worker.ordered.submit(
                self.runtime.engine.apply, cell(request.target),
                request.offset, request.expected_revision
            ).result()
        except ValueError as exc:
            log("change.rejected", logging.WARNING, target=request.target, reason=str(exc))
            raise HTTPException(409, str(exc)) from exc


app = Application(SubscriptionManager, ReportWorker).build(R1Adapter)
