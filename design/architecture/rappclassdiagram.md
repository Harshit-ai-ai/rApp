classDiagram
    direction TB

    class app {
        +Set managedElements
        +Settings config
        +int worker_count
        +List workers
        +int monitoring_window_seconds
        +int min_pm_samples
        +float performance_drop_threshold
        +int baseline_max_age
        +List critical_alarm_types
        +load_config(path)
        +start_workers()
        +settings_for(target)
        +initialize_monitoring()
        +check_expired_windows(now)
    }

    class rapp_mgr {
        +Map subscription_registry
        +subscribe_pm(spec)
        +subscribe_fm(spec)
        +subscribe_cm(spec)
        +create_subscription(spec)
        +resolve_callback(key)
        +get_subscription(local_id)
        +cancel_subscription(local_id)
    }

    class Subscription {
        +local_id
        +callback_key
        +smo_job_id
        +data_type
        +target_scope
        +schema_id
        +processing_route
        +state
    }

    class r1_adapter {
        +receive_callback(key, payload)
        +receive_pm_callback(payload)
        +receive_fm_callback(payload)
        +receive_cm_callback(payload)
    }

    class WorkerQueue {
        +enqueue(subscription, event)
        +claim_next_report(worker_id)
        +consume_config_updates(target)
        +has_pending_config(target)
        +complete(report_id)
        +retry_or_fail(report_id)
    }

    class Report {
        +report_id
        +subscription_id
        +target
        +data_type
        +received_sequence
        +measurement_time
        +payload
        +status
    }

    class ReportWorker {
        +worker_id
        +run()
        +process_one(report)
        +select_processor(data_type)
        +refresh_config(target)
        +forward_to_monitoring(report)
    }

    class DataProcessor {
        +NetworkDB networkDB
        +validate(report, schema_id)
        +parse(report)
        +process(report)
        +store_record(report)
        +prepare_input(report)
    }

    class PM {
        +target
        +measurement_time
        +measurement_interval
        +Map counters
        +Map kpi_values
        +parse(report)
        +extract_counters(report)
        +calculate_kpis()
        +get_baseline(target)
        +compare_performance(baseline)
        +prepare_input(report)
        +process(report)
    }

    class FM {
        +target
        +alarm_id
        +alarm_type
        +severity
        +probable_cause
        +event_time
        +alarm_state
        +parse(report)
        +extract_alarm(report)
        +check_severity()
        +update_alarm_state()
        +get_active_alarms(target)
        +process(report)
    }

    class CM {
        +target
        +config_version
        +change_time
        +Map changed_parameters
        +change_source
        +parse(report)
        +extract_changes(report)
        +update_cell_config(target)
        +get_current_config(target)
        +check_revision(target)
        +process(report)
    }

    class NetworkDB {
        +CellDB cellDB
    }

    class CellDB {
        +Map cell_configurations
        +Map performance_records
        +Map active_alarms
        +Map configuration_history
        +store_record(target, record)
        +store_pm_record(target, record)
        +store_fm_record(target, record)
        +apply_config_update(target, update)
        +read_config(target)
        +read_baseline(target)
        +get_active_alarms(target)
        +get_config_revision(target)
        +save_change(change_record)
        +read_change(change_id)
        +update_change_status(change_id, status)
    }

    class rappEngine {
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
        +save_previous_config(target)
        +apply_if_current(recommendation)
        +verify_configuration(target)
        +restore_if_current(change_record)
    }

    class ConfigChangeRecord {
        +change_id
        +target
        +previous_values
        +applied_values
        +previous_revision
        +applied_revision
        +baseline_metrics
        +applied_at
        +rollback_reason
        +restored_at
        +status
    }

    class MonitoringWindow {
        +window_id
        +change_id
        +target
        +start_time
        +end_time
        +duration_seconds
        +min_pm_samples
        +pm_sample_count
        +Map performance_samples
        +List detected_alarms
        +status
        +accepts(target, event_time)
        +add_sample(report)
        +has_sufficient_samples()
        +is_expired(now)
        +close(outcome)
    }

    class MonitoringEngine {
        +Map active_windows
        +int monitoring_window_seconds
        +int min_pm_samples
        +float performance_drop_threshold
        +List critical_alarm_types
        +start_watch(change_record)
        +observe(report)
        +evaluate_pm(report, baseline)
        +check_fm(alarm)
        +check_cm_revision(update)
        +check_deadline(change_id)
        +evaluate_rollback(change_id)
        +trigger_rollback(change_id, reason)
        +retain_configuration(change_id)
        +flag_inconclusive(change_id)
        +stop_watch(change_id)
    }

    class RollbackEngine {
        +get_previous_config(change_id)
        +validate_rollback(change_id)
        +check_current_revision(target)
        +rollback(change_id, reason)
        +verify_rollback(change_id)
        +record_rollback_status(change_id, status)
    }

    class R1Client {
        +create_data_job(spec, callback_url)
        +create_pm_job(spec, callback_url)
        +create_fm_job(spec, callback_url)
        +create_cm_subscription(spec, callback_url)
        +cancel_data_job(job_id)
        +cancel_cm_subscription(subscription_id)
        +read_configuration(target)
        +write_configuration(change, expected_revision)
    }

    app "1" *-- "1..*" ReportWorker : creates from config
    app --> rapp_mgr : supplies settings
    app --> MonitoringEngine : supplies monitoring settings
    app ..> MonitoringEngine : schedules deadline checks

    rapp_mgr "1" o-- "0..*" Subscription : registry entries
    rapp_mgr --> R1Client : manages separate PM FM CM subscriptions

    r1_adapter --> rapp_mgr : identifies subscription
    r1_adapter --> WorkerQueue : queues PM FM and CM events

    WorkerQueue --> Report : tracks
    Report --> Subscription : belongs to
    WorkerQueue --> ReportWorker : provides queued work

    ReportWorker ..> WorkerQueue : claims work and consumes target CM updates
    ReportWorker --> DataProcessor : validates and routes reports

    DataProcessor <|-- PM
    DataProcessor <|-- FM
    DataProcessor <|-- CM

    DataProcessor --> NetworkDB : stores records and updates cell state

    NetworkDB *-- CellDB : contains

    PM --> CellDB : stores counters and KPIs
    FM --> CellDB : stores and updates alarms
    CM --> CellDB : updates configuration

    ReportWorker --> CellDB : applies queued CM and reads current config

    ReportWorker --> rappEngine : passes prepared input and refreshed config

    rappEngine --> DecisionEngine : selects one engine

    AlgorithmEngine ..|> DecisionEngine
    ModelEngine ..|> DecisionEngine

    rappEngine --> actuator : submits recommendation

    actuator ..> WorkerQueue : rechecks pending target CM events before writes

    actuator --> CellDB : saves before and after values

    actuator --> R1Client : reads verifies and writes config

    actuator --> ConfigChangeRecord : creates configuration snapshot

    actuator --> MonitoringEngine : starts watch after confirmed optimization write

    ReportWorker --> MonitoringEngine : forwards processed PM FM and CM reports

    MonitoringEngine "1" *-- "0..*" MonitoringWindow : manages active windows

    MonitoringWindow --> ConfigChangeRecord : monitors specific change

    MonitoringEngine --> CellDB : reads baseline and records outcome

    MonitoringEngine --> RollbackEngine : requests rollback on failure criteria

    RollbackEngine --> CellDB : looks up saved change and current revision

    RollbackEngine ..> actuator : requests guarded restore

    CellDB "1" o-- "0..*" ConfigChangeRecord : stores change history

    style app fill:#102440,stroke:#60a5fa,color:#dbeafe
    style rapp_mgr fill:#102440,stroke:#60a5fa,color:#dbeafe
    style Subscription fill:#102440,stroke:#60a5fa,color:#dbeafe
    style r1_adapter fill:#102440,stroke:#60a5fa,color:#dbeafe
    style WorkerQueue fill:#102440,stroke:#60a5fa,color:#dbeafe
    style Report fill:#102440,stroke:#60a5fa,color:#dbeafe
    style ReportWorker fill:#102440,stroke:#60a5fa,color:#dbeafe
    style DataProcessor fill:#102440,stroke:#60a5fa,color:#dbeafe
    style PM fill:#102440,stroke:#60a5fa,color:#dbeafe
    style FM fill:#102440,stroke:#60a5fa,color:#dbeafe
    style CM fill:#102440,stroke:#60a5fa,color:#dbeafe
    style NetworkDB fill:#102440,stroke:#60a5fa,color:#dbeafe
    style CellDB fill:#102440,stroke:#60a5fa,color:#dbeafe
    style rappEngine fill:#102440,stroke:#60a5fa,color:#dbeafe
    style DecisionEngine fill:#102440,stroke:#60a5fa,color:#dbeafe
    style AlgorithmEngine fill:#102440,stroke:#60a5fa,color:#dbeafe
    style ModelEngine fill:#102440,stroke:#60a5fa,color:#dbeafe
    style actuator fill:#102440,stroke:#60a5fa,color:#dbeafe
    style ConfigChangeRecord fill:#102440,stroke:#60a5fa,color:#dbeafe
    style MonitoringWindow fill:#102440,stroke:#60a5fa,color:#dbeafe
    style MonitoringEngine fill:#102440,stroke:#60a5fa,color:#dbeafe
    style RollbackEngine fill:#102440,stroke:#60a5fa,color:#dbeafe
    style R1Client fill:#102440,stroke:#60a5fa,color:#dbeafe
