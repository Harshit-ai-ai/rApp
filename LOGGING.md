# rApp logging

From the project root with the existing Python environment activated:

    python -m uvicorn src.main:app --reload

In a second terminal in the same directory:

    tail -F logs/rapp.log

Send reports from another activated terminal with python -m test.replay. The supplied strict ID policy rejects repeats. To see monitoring and rollback with a simulated clock, run python -m test.demo separately. Tests and demo runs initialize their own app. To isolate them, set RAPP_LOG_DIR=logs/demo before the command. Run python -m unittest discover -s test -t . for tests.

The dedicated rapp logger writes one JSON object per line to stderr and logs/rapp.log. Timestamps are UTC. Each HTTP response includes X-Request-ID. Copy the value into grep -F 'id-here' logs/rapp.log to trace that request across worker threads. Use change to trace a configuration change across requests. Startup and background operations may have no request ID.

RAPP_LOG_LEVEL accepts DEBUG, INFO (default), WARNING or ERROR. RAPP_LOG_DIR overrides the folder. Logging falls back to console if opening the file fails. Rotation keeps five backups of approximately 5 MiB each plus the active file. Use one Uvicorn process per directory. For a shared deployment restrict filesystem access and review retention. Logs contain network and delivery identifiers and selected measurements. This code omits full request bodies and headers. Uvicorn's own access log is separate.

## Adding an event inside src/

    from .logger import log
    log("report.accepted", kind=kind, target=target)

Use logging.WARNING or logging.ERROR as the second argument when needed. Avoid payloads, tokens, secrets and arbitrary exception text.

## Event map

- application.py and scheduler.py handle startup, worker settings, readiness, timer startup, failure and shutdown.
- main.py, registry.py and transactions.py trace callbacks, ID checks, duplicates, dispatch, DataFrame shape, parsed event counts and storage.
- data_processor.py and model.py trace cell modes, model requests and predictions.
- monitoring.py and actuator.py trace KPI measurements, relevant FM and CM events, writes, window outcomes and rollback.
- logger.py supplies formatting, request IDs, executor context and HTTP status and duration. The periodic timer only logs meaningful outcomes by default.
