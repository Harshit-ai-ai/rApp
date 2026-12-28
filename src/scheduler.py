import asyncio


class DeadlineScheduler:
    def __init__(self, worker, engine):
        self.worker = worker
        self.engine = engine

    async def run(self):
        while True:
            await asyncio.sleep(0.5)
            await asyncio.wrap_future(self.worker.ordered.submit(self.engine.expire))
