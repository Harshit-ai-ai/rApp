# Tables and per-cell decisions

Run `python -m test.preview_frames | less -S` from the project root to inspect the sample tables offline. Scroll sideways with arrow keys and press q to leave. For reports already received by a running server, use `python -m test.show_frames | less -S`.

1. Application startup creates FrameBuilder and RappEngine once. The PM column order follows pmDataSubscription.counter_names in config/sys_config.txt. FM and CM use fmDataSubscription.columns and cmDataSubscription.columns in the same config file. Restart after editing. Each notification creates one FM row. Each changed attribute creates one CM row. Optional columns use matching FM notification keys or CM top-level keys, such as subscriptionId. Missing optional values are empty. Keep the required routing fields listed in src/frames.py.
2. ReportWorker.prepare gets a private empty table. DataProcessor.process calls PM, FM or CM to insert rows and extract events. PM rejects duplicate and unconfigured counters. Missing values remain empty and incomplete model inputs skip inference. Extra FM fields remain in the raw registry record.
3. ReportCommitter passes processed data to RappEngine.route on the ordered executor. RappEngine.mode checks each cell separately. Pending actions suppress inference. Active windows receive monitoring events. Only eligible PM rows in inference mode reach the dummy model. Alarm state, CM changes and PM baselines remain current outside a window.
4. The registry retains the raw report, table records, events and routing results. GET /actions and GET /state expose action and monitoring history as before.

Run `python -m unittest discover -s test -t . -v` to check the full suite. See test/test_routing.py for the independent worker, column order, unknown counter and pending cell tests.
