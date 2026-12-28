# Report intake
~~~mermaid
sequenceDiagram
    participant S as Mock SMO / sender
    participant A as Adapter and manager
    participant R as Registry
    participant W as ReportWorker
    participant D as DataProcessor
    A->>S: Create separate PM, FM and CM subscriptions
    S-->>A: Return IDs and metadata
    A->>R: Save each complete registration response
    S->>A: POST report JSON to callback
    A->>R: Check job type and reserve delivery IDs
    alt Invalid or duplicate
        A-->>S: 422 invalid or 409 duplicate
    else Accepted
        A->>W: Submit report
        W->>W: Convert JSON into pandas DataFrame
        W->>D: Parse typed rows
        D->>D: Route each cell in submission order
        D-->>W: Processed events and predictions
        W->>R: Save original JSON, rows, events and results
        A-->>S: 200 with report summary and results
    end
~~~

## Per-cell routing inside ordered processing

~~~mermaid
sequenceDiagram
    participant D as DataProcessor
    participant E as MonitoringEngine
    participant M as Dummy API
    participant R as RollbackEngine
    loop Each valid event
        D->>E: Check target window and update state
        alt Monitoring mode
            E->>E: Evaluate PM, FM or CM
            opt Failure and unchanged revision
                E->>R: Request guarded restoration
            end
        else Inference mode and complete PM row
            D->>D: Collect 20 counters for this cell
        else FM, CM or incomplete PM
            D->>D: Keep event without prediction
        end
    end
    opt Eligible PM rows
        D->>M: POST /model/predict batch
        M-->>D: One simulated prediction per cell and interval
    end
~~~
