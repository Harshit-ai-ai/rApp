"""Live server helper. Use a fresh server for each independent scenario."""
from pathlib import Path
import json
import time
from uuid import uuid4
import httpx
from datetime import datetime, timezone

def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


def outcome(record, status="APPLIED"):
    path = Path(__file__).with_name(f"sample_action_{status.lower()}.json")
    payload = json.loads(path.read_text())
    payload.update(actionId=record["actionId"], eventTime=iso(time.time()))
    payload["results"][0]["objectInstance"] = record["target"]
    return payload


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["submit", "applied", "failed", "state"])
    step = parser.parse_args().step
    target = json.loads(Path(__file__).with_name("sample_action_applied.json").read_text())["results"][0]["objectInstance"]
    with httpx.Client(trust_env=False, base_url="http://127.0.0.1:8000", timeout=15) as client:
        def post(path, data):
            response = client.post(path, json=data)
            if response.is_error:
                raise SystemExit(response.text)
            print(json.dumps(response.json(), indent=2))

        state = client.get("/state", params={"target":target}).raise_for_status().json()
        if step == "submit":
            pm = json.loads(Path(__file__).with_name("sample_pm_report.json").read_text())
            now = time.time()
            period = pm["rops"][0]
            period.update(startTime=iso(now-901), endTime=iso(now-1))
            me = period["managedElements"][0]
            me["managedElement"] = "gnb-99"
            me["counterInfo"] = me["counterInfo"][:1]
            me["counterInfo"][0]["objectInstance"] = target
            pm.update(rops=[period], transactionId=str(uuid4()), generatedAt=iso(now))
            post("/callbacks/pm", pm)
            post("/changes", dict(target=target, offset=3, expected_revision=state["revision"]))
        elif step == "state":
            print(json.dumps(state, indent=2))
        else:
            if not state["pending_action"]:
                raise SystemExit("No pending action for this cell")
            post("/callbacks/action", outcome(dict(actionId=state["pending_action"], target=target), step.upper()))
