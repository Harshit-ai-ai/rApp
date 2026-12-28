<<<<<<< HEAD
# Local rApp monitoring and rollback lab

Use Python 3.11 or 3.12 in a virtual environment. Run from this folder.

```sh
python -m pip install -r requirements.txt
python -m test.demo
python -m unittest test.test_engines
```

The demo uses a simulated clock and a fresh FastAPI app lifespan per case. No running server is needed. Expected results are healthy RETAINED 3, pm ROLLED_BACK 0, fm ROLLED_BACK 0, cm SUPERSEDED 7 and missing INCONCLUSIVE 3.

## Interactive use

Run `python -m uvicorn src.main:app` with a single process. Open http://127.0.0.1:8000/docs and inspect GET /ready. In another terminal run `python -m test.replay` for the historical fixtures. They demonstrate parsing only. For monitoring use fresh timezone-aware timestamps as in test/demo.py.

1. POST /callbacks/pm using test/sample_pm_report.json with the last completed interval. The baseline is the latest valid RRC connection establishment success percentage, successes divided by attempts times 100.
2. GET /state with target SubNetwork=DUMMY,ManagedElement=gnb99,NRCell=60. Copy the revision.
3. POST /changes with a simulated recommendation such as
   `{"target":"SubNetwork=DUMMY,ManagedElement=gnb99,NRCell=60","offset":3,"expected_revision":0}`.
4. Send subsequent callbacks and inspect /state for the history. Times in state use Unix seconds. The mock does not push reports automatically.

## Processing

src/main.py registers three subscriptions. Three configurable workers parse reports in src/processors.py. A single ordered executor commits results and handles reads, writes and expiry, so an earlier submitted CM callback is processed before a change. Callers must read the revision before deciding. A stale revision rejects the write. This demo accepts a recommendation directly and does not train a model.

src/engines.py tracks one active window per cell. The default hour allows three complete 900-second intervals with time for alignment. After at least three distinct in-window PM end times, a mean drop of 10 percentage points or more triggers rollback. A new configured critical alarm can trigger it sooner. CM uses the last offset in the sample list, maps NRCellCU to NRCell for this fixture and assumes increasing sequence numbers. A different offset supersedes the watch. Rollback checks the applied value and simulated revision first. Only cioRsrpOffsetSsb is modeled.

The timer runs even without callbacks. Late arrivals after expiry do not count. Insufficient samples leave the setting applied and block new changes pending manual review. This demo has no review workflow. Restarting resets all state. Use only on localhost. No authentication, persistent DB, real R1 writes or distributed coordination. Thresholds and alarm relevance are illustrative. Earlier design and plan files are reference material.
=======
# Three-cell local rApp lab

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

POST /model/predict accepts a JSON array of objects with target, endTime and counters, a dictionary keyed by the 20 names in src/model.py. Visit /model/docs. DataProcessor uses an in-process HTTPX ASGI call to that same endpoint. The test score is 0.6 x DL PRB utilization + 0.4 x UL PRB utilization. HIGH starts at 80 and MEDIUM at 50. All 20 are passed and checked. Only the two utilization fields drive the result. This synthetic model never writes network configuration. POST /changes accepts manual recommendations as before.

An active watch determines MONITORING per cell at routing time. Other cells use INFERENCE. Only complete valid PM rows go to the model, one output per cell per interval. FM/CM and PM all update monitoring state. Only simulated local state is used. The existing rollback and expiry logic remains in src/monitoring.py and src/rollback.py.
>>>>>>> e19bf14 (rapp skeleton including model)
