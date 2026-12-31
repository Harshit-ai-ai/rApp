# Three-cell local rApp lab
See ROUTING.md for the current worker, table and routing flow. Older diagrams predate this revision.
See ACTIONS.md for the new asynchronous /changes workflow.

See [sequence diagrams](design/msg-sequence/report-flow.md) for the intake and per-cell paths. Older design files describe earlier proposals.

Use Python 3.11 or 3.12. From the project root run in a virtual environment:

    python -m pip install -r requirements.txt
    python -m unittest discover -s test -t .
    python -m test.demo
    python -m uvicorn src.main:app --reload

In another activated terminal with a fresh server:

    python -m test.replay
    python -m test.show_frames
    curl -s http://127.0.0.1:8000/registry | python -m json.tool

The replay submits all three fixtures once. PM has 3 cells x 20 synthetic counters, plus target, startTime, endTime and suspect columns. The other fixtures describe cell 60. FM can produce no monitoring events for a MAJOR alarm but is still archived. CM keeps all rows and uses the last matching offset. GET /ready lists IDs. GET /registry shows complete mock registration responses and accepted reports including raw JSON, tabular rows, parsed events and results. Data and duplicate keys live in RAM until restart. This demo has no retention bound, authentication or persistent storage. Run locally in one process.

## Duplicate policy

config/sys_config.txt defaults to validateTransactions=true and rejectRepeatedJobId=true. A PM/FM job can deliver only one accepted report in this strict test. A fresh transaction on that same job returns 409. A repeated transaction UUID across jobs also returns 409. CM uses a subscription ID with per-target sequence or notification ID checks. Invalid/missing job IDs or malformed transaction UUIDs return 422. Duplicate subscription registrations are rejected at startup.

For monitoring use rejectRepeatedJobId=false and restart. Keep validateTransactions=true and generate a fresh UUID for each new PM/FM delivery. Replaying unchanged fixtures conflicts. The demo and mixed-mode tests use the continuous setting in isolation. The configured one-hour watch requires three valid post-change samples. Use recent timestamps for a live baseline. The historical fixture demonstrates parsing and offline predictions only.

## Dummy inference

POST /model/predict accepts a JSON array of objects with target, endTime and counters, a dictionary keyed by the 20 names in src/counters.py. Visit /model/docs. RappEngine uses an in-process HTTPX ASGI call to that same endpoint. The test score is 0.6 x DL PRB utilization + 0.4 x UL PRB utilization. HIGH starts at 80 and MEDIUM at 50. All 20 are passed and checked. Only the two utilization fields drive the result. This synthetic model never writes network configuration. POST /changes accepts manual recommendations as before.

An active watch determines MONITORING per cell at routing time. Other cells use INFERENCE. Only complete valid PM rows go to the model, one output per cell per interval. FM/CM and PM all update monitoring state. Only simulated local state is used. The existing rollback and expiry logic remains in src/monitoring.py and src/rollback.py.
