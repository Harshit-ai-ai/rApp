"""Build one set of services per FastAPI lifespan."""
import logging
from .logger import log
import asyncio
from .logger import ContextPool, configure, close, log_request
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import read_config
from .frames import FrameBuilder
from .rapp_engine import RappEngine
from .data_processor import DataProcessor
from .monitoring import MonitoringEngine
from .registry import SubscriptionRegistry
from .report_committer import ReportCommitter
from .scheduler import DeadlineScheduler
from .subscription_service import SubscriptionService
from .transactions import TransactionRegistry


class Application:
    def __init__(self, manager_type, worker_type):
        self.manager_type = manager_type
        self.worker_type = worker_type

    def build(self, adapter_type):
        app = FastAPI(title="Local mock rApp", lifespan=self.lifespan)
        app.middleware("http")(log_request)
        adapter_type(app)
        return app

    @asynccontextmanager
    async def lifespan(self, app):
        configure()
        log("app.starting")
        try:
            async with self.services(app):
                log("app.ready")
                yield
        except Exception as exc:
            log("app.failed", logging.ERROR, error=type(exc).__name__)
            raise
        finally:
            log("app.stopped")
            close()

    @asynccontextmanager
    async def services(self, app):
        cfg = read_config()
        count = cfg["threadConfiguration"]["numberOfWorkerThreads"]
        if type(count) is not int or count < 1:
            raise ValueError("numberOfWorkerThreads must be a positive integer")

        with ContextPool(count, thread_name_prefix="rapp-worker") as pool, \
                ContextPool(1, thread_name_prefix="rapp-state") as ordered:
            log("workers.configured", parsing_workers=count, ordered_workers=1,
                  transaction_checks=cfg.get("validateTransactions", True),
                  strict_jobs=cfg.get("rejectRepeatedJobId", False))
            engine = MonitoringEngine(cfg["monitoring"])
            registry = SubscriptionRegistry()
            frames = FrameBuilder(cfg)
            processor = DataProcessor()
            router = RappEngine(engine, cfg)
            app.state.rapp_engine = router
            committer = ReportCommitter(router, registry)
            worker = self.worker_type(pool, ordered, processor, committer, frames)
            transactions = TransactionRegistry(cfg.get("validateTransactions", True),
                                               cfg.get("rejectRepeatedJobId", False))
            manager = self.manager_type(registry, transactions, worker)
            SubscriptionService(registry).register_enabled(cfg, manager.receive)
            app.state.config = cfg
            app.state.manager = manager
            app.state.engine = engine
            app.state.worker = worker
            timer = asyncio.create_task(DeadlineScheduler(worker, engine).run())
            try:
                yield
            finally:
                log("app.stopping")
                timer.cancel()
                await asyncio.gather(timer, return_exceptions=True)
