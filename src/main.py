"""Run with python -m uvicorn src.main:app --reload."""
import asyncio
from .frames import FrameBuilder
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
        job = self.registry.validate(kind, payload)
        return self.transactions.dispatch(job, kind, payload, self.worker.submit)


class ReportWorker:
    """Share a parsing pool and apply results in ordered submission sequence."""

    def __init__(self, pool, ordered, processor, committer):
        self.pool = pool
        self.ordered = ordered
        self.processor = processor
        self.committer = committer

    def prepare(self, kind, payload):
        frame = FrameBuilder.build(kind, payload)
        events = self.processor.parse(kind, frame)
        return payload, frame, events

    def submit(self, kind, payload):
        parsed = self.pool.submit(self.prepare, kind, payload)
        return self.ordered.submit(self.committer.commit, kind, parsed)


class R1Adapter:
    """Expose the local mock HTTP endpoints."""

    def __init__(self, application):
        self.runtime = application.state
        application.get("/registry")(self.records)
        application.mount("/model", model_api)
        application.get("/ready")(self.ready)
        application.post("/callbacks/{kind}")(self.callback)
        application.get("/state")(self.state)
        application.post("/changes")(self.change)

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
            raise HTTPException(404, "Unknown report type")
        try:
            future = self.runtime.manager.receive(kind, payload)
            return await asyncio.wrap_future(future)
        except DuplicateTransaction as exc:
            raise HTTPException(409, str(exc)) from exc
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError) as exc:
            raise HTTPException(422, str(exc)) from exc

    def state(self, target: str):
        return self.runtime.worker.ordered.submit(
            self.runtime.engine.snapshot, cell(target)
        ).result()

    def change(self, request: Recommendation):
        if set(self.runtime.manager.registry.snapshot().values()) != {"pm", "fm", "cm"}:
            raise HTTPException(409, "All three subscriptions must be enabled")
        try:
            return self.runtime.worker.ordered.submit(
                self.runtime.engine.apply, cell(request.target),
                request.offset, request.expected_revision
            ).result()
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc


app = Application(SubscriptionManager, ReportWorker).build(R1Adapter)
