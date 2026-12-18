classDiagram
    direction TB
    class app {
        +Set managedElements
        +Settings config
        +int worker_count
        +List workers
        +load_config(path)
        +start_workers()
        +settings_for(target)
    }
    class rapp_mgr {
        +Map subscription_registry
        +create_subscription(spec)
        +resolve_callback(key)
        +cancel_subscription(local_id)
    }
    class Subscription {
        +local_id
        +callback_key
        +smo_job_id
        +schema_id
        +processing_route
        +state
    }
    class r1_adapter {
        +receive_callback(key, payload)
    }
    class WorkerQueue {
        +enqueue(subscription, event)
        +claim_next_report(worker_id)
        +consume_config_updates(target)
        +complete(report_id)
        +retry_or_fail(report_id)
    }
    class Report {
        +report_id
        +subscription_id
        +target
        +received_sequence
        +measurement_time
        +status
    }
    class ReportWorker {
        +run()
        +process_one(report)
    }
    class DataProcessor {
        +NetworkDB networkDB
        +validate(report, schema_id)
        +store_record(report)
        +prepare_input(report)
    }
    class NetworkDB {
        +CellDB cellDB
    }
    class CellDB {
        +store_record(target, record)
        +apply_config_update(target, update)
        +read_config(target)
    }
    class model {
        +DecisionEngine engine
        +evaluate(input, current_config)
    }
    class DecisionEngine {
        <<interface>>
        +recommend(input, current_config)
    }
    class AlgorithmEngine {
        +algorithm_name
        +recommend(input, current_config)
    }
    class ModelEngine {
        +model_version
        +recommend(input, current_config)
    }
    class actuator {
        +consume_pending_config(target)
        +revalidate(recommendation, current_config)
        +apply_if_current(recommendation)
    }
    class R1Client {
        +create_data_job(spec, callback_url)
        +cancel_data_job(job_id)
        +read_configuration(target)
        +write_configuration(change)
    }
    app "1" *-- "1..*" ReportWorker : creates from config
    app --> rapp_mgr : supplies settings
    rapp_mgr "1" o-- "0..*" Subscription : registry entries
    rapp_mgr --> R1Client : manages remote jobs
    r1_adapter --> rapp_mgr : identifies subscription
    r1_adapter --> WorkerQueue : queues event
    WorkerQueue --> Report : tracks
    Report --> Subscription : belongs to
    ReportWorker --> WorkerQueue : claims and completes reports
    ReportWorker --> DataProcessor : dispatches by route
    DataProcessor --> NetworkDB : persists store-only data
    NetworkDB *-- CellDB : contains
    DataProcessor --> model : optimization input only
    model --> DecisionEngine : selects one
    AlgorithmEngine ..|> DecisionEngine
    ModelEngine ..|> DecisionEngine
    model --> actuator : submits recommendation
    actuator --> WorkerQueue : consumes target config events first
    actuator --> CellDB : refreshes and checks target state
    actuator --> R1Client : submits approved write
    style app fill:#102440,stroke:#60a5fa,color:#dbeafe
    style rapp_mgr fill:#102440,stroke:#60a5fa,color:#dbeafe
    style Subscription fill:#102440,stroke:#60a5fa,color:#dbeafe
    style r1_adapter fill:#102440,stroke:#60a5fa,color:#dbeafe
    style WorkerQueue fill:#102440,stroke:#60a5fa,color:#dbeafe
    style Report fill:#102440,stroke:#60a5fa,color:#dbeafe
    style ReportWorker fill:#102440,stroke:#60a5fa,color:#dbeafe
    style DataProcessor fill:#102440,stroke:#60a5fa,color:#dbeafe
    style NetworkDB fill:#102440,stroke:#60a5fa,color:#dbeafe
    style CellDB fill:#102440,stroke:#60a5fa,color:#dbeafe
    style model fill:#102440,stroke:#60a5fa,color:#dbeafe
    style DecisionEngine fill:#102440,stroke:#60a5fa,color:#dbeafe
    style AlgorithmEngine fill:#102440,stroke:#60a5fa,color:#dbeafe
    style ModelEngine fill:#102440,stroke:#60a5fa,color:#dbeafe
    style actuator fill:#102440,stroke:#60a5fa,color:#dbeafe
    style R1Client fill:#102440,stroke:#60a5fa,color:#dbeafe
