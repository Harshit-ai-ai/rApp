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
