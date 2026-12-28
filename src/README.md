<<<<<<< HEAD
Contains source files
=======
# rApp source map

All paths below are relative to src/. Start with main.py and follow the bottom line into Application.build(). FastAPI calls Application.lifespan() at startup.

| Before | Now | Responsibility |
|---|---|---|
| main.py lifespan | application.py Application | Create both executors, connect objects and shut down |
| main.py read_config | config.py ConfigLoader | Read config/sys_config.txt |
| main.py SubscriptionManager.receive | main.py SubscriptionManager.receive | Coordinate validation and dispatch |
| main.py registry dictionary and ID checks | registry.py SubscriptionRegistry | Map remote IDs to PM, FM and CM |
| main.py register_enabled | subscription_service.py SubscriptionService | Call the three mock subscription APIs with manager.receive callbacks |
| Earlier optional transaction patch | transactions.py TransactionRegistry and DuplicateTransaction | PM/FM duplicate handling |
| main.py ready, callback, state, change | main.py R1Adapter | FastAPI endpoints |
| main.py pool submissions in receive | main.py ReportWorker | Schedule parsing and ordered commits |
| main.py process_report, parsers and parse | data_processor.py DataProcessor | Select parser and extract raw items |
| main.py commit | report_committer.py ReportCommitter | Send events to MonitoringEngine.observe |
| main.py deadlines | scheduler.py DeadlineScheduler | Schedule expiry every half second |
| main.py Recommendation | recommendation.py Recommendation | Validate change requests |
| processors.py PM | pm.py PM | Compute RRC success rate |
| processors.py FM | fm.py FM | Filter alarm events |
| processors.py CM | cm.py CM | Extract sequence and offset |
| processors.py stamp and cell, engines.py PARAM | identifiers.py | Shared helpers and parameter name |
| engines.py MonitoringEngine | monitoring.py MonitoringEngine | Evaluate reports and control changes |
| engines.py MonitoringWindow | window.py MonitoringWindow | One change and its samples |
| engines.py Actuator | actuator.py Actuator | Simulated conditional configuration writes |
| engines.py RollbackEngine | rollback.py RollbackEngine | Guard and verify restoration |

The old engines.py and processors.py modules re-export the moved classes. The mock PM, FM and CM subscription functions stay in test/mockSMO.py. The demo clock now uses app.state.engine. External code constructing SubscriptionManager directly must use its new arguments. app.state.manager.registry.snapshot() returns the ID mapping.

## Callbacks

R1Adapter.callback calls SubscriptionManager.receive. The subscription registry validates the ID before the transaction registry dispatches to ReportWorker.submit. Parsing can run concurrently. ReportCommitter.commit waits for each parsed result on a single ordered thread. MonitoringEngine.observe handles state updates.

## Running

From the root run `python -m unittest discover -s test -t .`, `python -m test.demo` or `python -m uvicorn src.main:app --reload`. Use one server process. The mock has no persistent storage.

See ../README.md for current settings. ReportWorker.prepare calls FrameBuilder in frames.py before DataProcessor.parse. DataProcessor.route handles cell modes and invokes ModelClient in model.py. ReportCommitter stores results in SubscriptionRegistry. GET /registry returns full accepted reports.
>>>>>>> e19bf14 (rapp skeleton including model)
