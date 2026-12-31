import logging
from .logger import log
import asyncio


class DeadlineScheduler:
    def __init__(self, worker, engine):
        self.worker = worker
        self.engine = engine

    async def run(self):
        log("scheduler.started", interval_seconds=0.5)
        while True:
            await asyncio.sleep(0.5)
            try:
                await asyncio.wrap_future(self.worker.ordered.submit(self.engine.expire))
            except Exception as exc:
                log("scheduler.failed", logging.ERROR, error=type(exc).__name__)
                raise
