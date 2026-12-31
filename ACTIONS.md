# Action callbacks for the local rApp
Run from the extracted rapp-repo folder in a fresh virtual environment.
Use one server process. State is in memory and resets on restart.

    python -m pip install -r requirements.txt
    python -m uvicorn src.main:app

In a second terminal with the same working directory and environment run

    python -m test.action_demo submit
    python -m test.action_demo state
    python -m test.action_demo applied
    python -m test.action_demo state
    curl http://127.0.0.1:8000/actions

Restart the server and repeat with failed instead of applied. The helper sends a fresh PM baseline and a manual offset 3 recommendation on submit. It copies the mentor fixture in memory and fills the actual ID, target and timestamp on delivery. The server never calls itself. For continuous monitoring set rejectRepeatedJobId to false in config/sys_config.txt before startup and use fresh transaction IDs. The default strict mode rejects a second PM delivery for the same job.

## Code map
- test/mockSMO.py adds CM.write_request_action with a fresh UUID. FM.get_active_alarms and CM.read_get are standalone static examples. The actuator holds simulated configuration.
- src/main.py registers POST /callbacks/action before the generic route and GET /actions. Both use the ordered executor to serialize updates with reports.
- src/monitoring.py apply checks the baseline, alarm state and revision. src/action_registry.py submit calls src/actuator.py request and stores the pending reply. resolve validates one result per action. Unknown ID returns 404, malformed payload 422, mismatches and replays 409.
- src/data_processor.py excludes pending cells from inference. src/monitoring.py outcome handles refusal or confirmed writes and opens the window at local confirmation. The remote eventTime is retained for auditing. An unexpected newer configuration is preserved. Check GET /actions for delivery status and GET /state?target=... for monitoring history.
- src/rollback.py requests a second action with the previous value. Only a second APPLIED callback confirms restoration. Failed restoration requires review. A healthy window ends COMMITTED. Insufficient samples remain INCONCLUSIVE.
- test/demo.py simulates time and sends confirmations. Run python -m test.demo without a server. test/test_actions.py covers negative cases. Run python -m unittest discover -s test -t . -v.
- requirements.txt explicitly requires Pydantic 2. The included actions.patch shows source and test edits relative to the logging archive. Full files already include those edits.

Local demo only. No authentication, durable records, automatic approval or timeout recovery. A missing callback leaves the cell pending. One parameter per request. PM/FM/CM callbacks and action callbacks are separate.
