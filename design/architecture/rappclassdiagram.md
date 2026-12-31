classDiagram
direction TB
class ReportReceiver {
+receive(callback_key, payload)
}
class Initializer {
+initialize(settings)
}
class ReportWorker {
+run()
+process_one(report)
}
class ReportInbox {
+enqueue(subscription, payload)
+claim_next(worker_id)
+complete(report_id)
+retry_or_fail(report_id)
}
class SubscriptionManager {
+create_subscription(spec)
+resolve_callback(key)
+cancel_subscription(local_id)
}
class DataProcessor {
+validate(report)
+prepare_input(report)
}
class AlgorithmEngine {
+algorithm_name
+recommend(input, current_config)
}
class ModelEngine {
+model_version
+recommend(input, current_config)
}
class OptimizationService {
+evaluate(input)
}
class Subscription {
+local_id
+callback_key
+smo_job_id
+data_type
+state
}
class DecisionEngine {
<<interface>>
+recommend(input, current_config)
}
class ConfigurationController {
+read_current(target)
+apply_if_allowed(recommendation)
}
class Report {
+report_id
+subscription_id
+received_sequence
+measurement_time
+status
}
class R1Client {
+create_data_job(spec, callback_url)
+cancel_data_job(smo_job_id)
+read_configuration(target)
+write_configuration(change)
}
ReportReceiver --> ReportInbox : saves report
ReportReceiver --> SubscriptionManager : identifies job
Initializer --> SubscriptionManager : starts jobs
ReportWorker "1..*" --> "1" ReportInbox : claim work
ReportWorker --> DataProcessor : prepares input
ReportWorker --> OptimizationService : evaluates input
SubscriptionManager "1" --> "0..*" Subscription : manages
ReportInbox "1" --> "0..*" Report : tracks
Report "0..*" --> "1" Subscription : belongs to
SubscriptionManager --> R1Client : calls SMO
AlgorithmEngine ..|> DecisionEngine : implements
ModelEngine ..|> DecisionEngine : implements
OptimizationService --> DecisionEngine : requests recommendation
OptimizationService --> ConfigurationController : checks and applies
ConfigurationController --> R1Client : reads or writes
