"""Run with python -m test.demo. Uses the FastAPI app in process."""
import json
from datetime import datetime, timezone
from pathlib import Path
from fastapi.testclient import TestClient
from src.main import app

TARGET = "SubNetwork=DUMMY,ManagedElement=gnb99,NRCell=60"


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


def sample(kind):
    return json.loads(Path(__file__).with_name(f"sample_{kind}_report.json").read_text())


def send(client, kind, t, rate=99):
    report = sample(kind)
    if kind == "pm":
        period = report["rops"][0]
        period.update(startTime=iso(t-900), endTime=iso(t))
        counters = period["managedElements"][0]["counterInfo"][0]["counters"]
        counters[0]["value"], counters[1]["value"] = 100, rate
    elif kind == "fm":
        report["notifications"][0].update(eventTime=iso(t), perceivedSeverity="CRITICAL")
    else:
        report.update(eventTime=iso(t), attributeListValueChanges=[{"cioRsrpOffsetSsb": 7}])
    response = client.post("/callbacks/" + kind, json=report)
    response.raise_for_status()


def scenario(mode):
    with TestClient(app) as client:
        engine = app.state.manager.engine
        now = 1800000000
        engine.clock = lambda: now
        send(client, "pm", now-1)
        response = client.post("/changes", json=dict(target=TARGET, offset=3, expected_revision=0))
        response.raise_for_status()
        if mode in ("fm", "cm"):
            now += 10
            send(client, mode, now)
        if mode != "missing":
            for _ in range(3):
                now += 900
                send(client, "pm", now, 98 if mode == "healthy" else 70)
        now += 3600
        result = client.get("/state", params={"target": TARGET}).json()
        return result["changes"][0]["status"], result["cioRsrpOffsetSsb"]


if __name__ == "__main__":
    for case in ("healthy", "pm", "fm", "cm", "missing"):
        print(case, *scenario(case))
