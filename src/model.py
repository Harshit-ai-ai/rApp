"""Local deterministic test endpoint. No training or configuration writes."""
import logging
from .logger import log
import asyncio
import math
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .counters import COUNTERS


class Features(BaseModel):
    target: str
    endTime: str
    counters: dict[str, float]


model_api = FastAPI()


@model_api.post("/predict")
async def predict(rows: list[Features]):
    log("model.request", rows=len(rows))
    predictions = []
    for row in rows:
        c = row.counters
        if set(c) != set(COUNTERS) or not all(map(math.isfinite, c.values())):
            raise HTTPException(422, "Expected all 20 finite mock counters")
        dl, ul = c["DL.PRB.UtilPct"], c["UL.PRB.UtilPct"]
        if not (0 <= dl <= 100 and 0 <= ul <= 100):
            raise HTTPException(422, "Invalid PRB percentage")
        score = round(0.6 * dl + 0.4 * ul, 2)
        predictions.append(dict(target=row.target, endTime=row.endTime, score=score,
                                load="HIGH" if score >= 80 else "MEDIUM" if score >= 50 else "LOW"))
    for prediction in predictions:
        log("model.prediction", **prediction)
    return predictions


class ModelClient:
    def predict(self, rows):
        # The ordered executor runs in a thread without an asyncio event loop.
        return asyncio.run(self._post(rows))

    async def _post(self, rows):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=model_api),
                                     base_url="http://local-model") as client:
            response = await client.post("/predict", json=rows)
            if response.status_code == 422:
                raise ValueError(response.text)
            response.raise_for_status()
            return response.json()
