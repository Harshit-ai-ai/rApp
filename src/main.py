<<<<<<< HEAD
"""Start the local rApp with python -m uvicorn src.main:app."""
import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import datetime
from functools import partial
from pathlib import Path

from fastapi import FastAPI, HTTPException

from . import processors
from .engines import MonitoringEngine
from pydantic import BaseModel
from test.mockSMO import PM, FM, CM

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "sys_config.txt"


def read_config():
    try:
        with CONFIG_PATH.open(encoding="utf-8") as stream:
            return json.load(stream)["systemConfiguration"]
    except (OSError, ValueError, KeyError) as exc:
        raise RuntimeError(f"Cannot read {CONFIG_PATH}: {exc}") from exc


def process_report(kind, report):
    if kind == "pm":
        items = [
            counter
            for period in report["rops"]
            for element in period["managedElements"]
            for obj in element["counterInfo"]
            for counter in obj["counters"]
        ]
    elif kind == "fm":
        items = report["notifications"]
    else:
        items = report["attributeListValueChanges"]
    if not isinstance(items, list):
        raise ValueError("Expected a list of report items")
    return {"type": kind, "items_processed": len(items), "items": items}


class SubscriptionManager:
    def __init__(self, pool, ordered, cfg):
        self.ordered = ordered
        self.engine = MonitoringEngine(cfg["monitoring"])
        fm = processors.FM()
        fm.problems = cfg["fmDataSubscription"]["alarm_names"]
        self.parsers = {"fm": fm, "cm": processors.CM(), "pm": processors.PM()}
        self.pool = pool
        self.registry = {}

    def register_enabled(self, cfg):
        network = cfg["networkConfiguration"]
        targets = network["cells"] or network["managedElement"]
        pm = cfg["pmDataSubscription"]
        if pm["enabled"]:
            reply = PM.create_job(pm["counter_names"], targets,
                                  int(pm["granularityPeriod"]), int(pm["reportingPeriod"]),
                                  datetime.now().astimezone().isoformat(),
                                  partial(self.receive, "pm"), pm["deliveryMode"])
            self.registry[reply["dataJobId"]] = "pm"
        fm = cfg["fmDataSubscription"]
        if fm["enabled"]:
            reply = FM.create_job(targets, fm["perceivedSeverity"], fm["alarm_names"],
                                  partial(self.receive, "fm"))
            self.registry[reply["dataJobId"]] = "fm"
        cm = cfg["cmDataSubscription"]
        if cm["enabled"]:
            reply = CM.read_subscribe(network["subNetwork"], [cm["notificationType"]],
                                      cm["scope"], partial(self.receive, "cm"))
            self.registry[reply["subscriptionId"]] = "cm"

    def receive(self, kind, payload):
        id_field = "subscriptionId" if kind == "cm" else "jobId"
        job_id = payload.get(id_field)
        if not isinstance(job_id, str) or self.registry.get(job_id) != kind:
            raise ValueError(f"Unknown or mismatched {id_field} for {kind}")
        # Parse concurrently, then commit in submission order, including pending CM.
        return self.ordered.submit(self.commit, kind, self.pool.submit(self.parse, kind, payload))

    def parse(self, kind, payload):
        result = process_report(kind, payload)
        events = list(self.parsers[kind].parse(payload))
        return result, events

    def commit(self, kind, future):
        result, events = future.result()
        for target, timestamp, data in events:
            self.engine.observe(kind, target, timestamp, data)
        result["events_parsed"] = len(events)
        return result


async def deadlines(manager):
    while True:
        await asyncio.sleep(0.5)
        await asyncio.wrap_future(manager.ordered.submit(manager.engine.expire))


@asynccontextmanager
async def lifespan(application):
    cfg = read_config()
    count = cfg["threadConfiguration"]["numberOfWorkerThreads"]
    if type(count) is not int or count < 1:
        raise ValueError("numberOfWorkerThreads must be a positive integer")
    with ThreadPoolExecutor(max_workers=count, thread_name_prefix="rapp-worker") as pool, ThreadPoolExecutor(max_workers=1) as ordered:
        manager = SubscriptionManager(pool, ordered, cfg)
        manager.register_enabled(cfg)
        application.state.manager = manager
        application.state.config = cfg
        task = asyncio.create_task(deadlines(manager))
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


app = FastAPI(title="Local mock rApp", lifespan=lifespan)


@app.get("/ready")
def ready():
    cfg = app.state.config
    return {"name": cfg["rAppConfiguration"]["rAppName"],
            "workers": cfg["threadConfiguration"]["numberOfWorkerThreads"],
            "subscriptions": app.state.manager.registry}


@app.post("/callbacks/{kind}")
async def callback(kind: str, payload: dict):
    if kind not in {"pm", "fm", "cm"}:
        raise HTTPException(404, "Unknown report type")
    try:
        future = app.state.manager.receive(kind, payload)
        return await asyncio.wrap_future(future)
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError) as exc:
        raise HTTPException(422, str(exc)) from exc


class Recommendation(BaseModel):
    target: str
    offset: int
    expected_revision: int


@app.get("/state")
def state(target: str):
    manager = app.state.manager
    return manager.ordered.submit(manager.engine.snapshot, processors.cell(target)).result()


@app.post("/changes")
def change(request: Recommendation):
    manager = app.state.manager
    if set(manager.registry.values()) != {"pm", "fm", "cm"}:
        raise HTTPException(409, "All three subscriptions must be enabled")
    try:
        return manager.ordered.submit(manager.engine.apply, processors.cell(request.target),
                                      request.offset, request.expected_revision).result()
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
=======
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
>>>>>>> e19bf14 (rapp skeleton including model)
