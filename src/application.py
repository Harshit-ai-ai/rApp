"""Build one set of services per FastAPI lifespan."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import read_config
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
        adapter_type(app)
        return app

    @asynccontextmanager
    async def lifespan(self, app):
        cfg = read_config()
        count = cfg["threadConfiguration"]["numberOfWorkerThreads"]
        if type(count) is not int or count < 1:
            raise ValueError("numberOfWorkerThreads must be a positive integer")

        with ThreadPoolExecutor(count, thread_name_prefix="rapp-worker") as pool, \
                ThreadPoolExecutor(1, thread_name_prefix="rapp-state") as ordered:
            engine = MonitoringEngine(cfg["monitoring"])
            registry = SubscriptionRegistry()
            processor = DataProcessor(cfg)
            committer = ReportCommitter(engine, registry, processor)
            worker = self.worker_type(pool, ordered, processor, committer)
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
                timer.cancel()
                await asyncio.gather(timer, return_exceptions=True)
