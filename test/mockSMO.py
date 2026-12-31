from uuid import uuid4
from datetime import datetime
from typing import List, Callable

PM_JOB_ID="7c9e6679-7425-40de-944b-e07fc1f90ae7"
FM_JOB_ID="3a8f5e21-9c47-4b0d-a1f2-6d7e8c9b0a12"
CM_SUB_ID="sub-0001"

class PM:
    @staticmethod
    def create_job(
        counters: List[str],
        object_instances: List[str],
        granularity_seconds: int,
        reporting_seconds: int,
        window_start: str,
        on_records: Callable,
        mode: str
    ) -> {}:
        """
        Creates a PM data collection job.
        Args:
            counters: List of PM counters to collect.
            object_instances: List of managed object instances. e.g. cells.
            granularity_seconds: Data collection granularity in seconds.
            reporting_seconds: Data reporting interval in seconds.
            window_start: Collection window start timestamp.
            on_records: Callback function invoked when PM records are available.
            mode: Collection mode (CONTINUOUS or onetime).
        Returns:
            {
                "dataJobId": str,       # Unique identifier assigned to the PM data job.
                "dataDeliveryMode": str, # Data delivery mode (e.g., CONTINUOUS).
                "status": str,           # Current job status (e.g., ACTIVE).
                "createdAt": str         # Job creation timestamp in ISO 8601 format.
            }
        """
        return {"dataJobId": PM_JOB_ID, "dataDeliveryMode": "CONTINUOUS",
                "status": "ACTIVE", "createdAt": datetime.now().astimezone().isoformat()}

class FM:
    @staticmethod
    def create_job(
        object_instances: List[str],
        perceived_severity: List[str],
        alarm_names: List[str],
        on_records: Callable
    ) -> {}:
        """
        Args:
            object_instances: List of managed object instances to monitor.
            perceived_severity: List of alarm severity levels to filter(e.g., CRITICAL, MAJOR, MINOR, WARNING).
            alarm_names: List of alarm names to filter.
            on_records: Callback function invoked when alarm records are received.
        Returns:
            {
                "dataJobId": str,       # Unique identifier assigned to the PM data job.
                "status": str,           # Current job status (e.g., ACTIVE).
                "createdAt": str         # Job creation timestamp in ISO 8601 format.
            }
        """
        return {"dataJobId": FM_JOB_ID,
                "status": "ACTIVE", "createdAt": datetime.now().astimezone().isoformat()}

    @staticmethod
    def get_active_alarms(object_instances, perceived_severity):
        records = {}
        if object_instances and "MAJOR" in perceived_severity:
            records["gnb-9-0007"] = dict(objectInstance=object_instances[0], notificationId=4711,
                alarmRaisedTime="2026-12-14T11:36:02+05:30", alarmType="COMMUNICATIONS_ALARM",
                probableCause="LOSS_OF_SIGNAL", specificProblem="GNB_AMF_INTF_DOWN", perceivedSeverity="MAJOR")
        return dict(numOfAlarmRecords=len(records), lastModification="2026-12-14T11:36:02+05:30",
                    alarmRecords=records)


class CM:
    @staticmethod
    def read_subscribe(
        sub_network: str,
        notification_type: List[str],
        scope: str,
        callback_uri: Callable
    ) -> {}:
        """
        Args:
            sub_network: Netwrok name
            notification_types: List of notification types to subscribe to.
            scope: Managed object scope for which CM notifications
            callback_uri: Callback function invoked when CM notifications

        Returns:
            {
                "subscriptionId": str,
                "parentDn": str,
                "scopeType": str,
                "notificationTypes": List[str]
            }
        """
        return {"subscriptionId": CM_SUB_ID, "parentDn": sub_network,
                "scopeType": scope, "notification_type": notification_type}


    @staticmethod
    def write_request_action(changes, rationale, on_outcome=None):
        """HTTP test driver delivers the eventual outcome separately."""
        if len(changes) != 1 or not rationale:
            raise ValueError("Expected one change and a rationale")
        return {"actionId": str(uuid4()), "status": "PENDING_APPROVAL",
                "acceptedAt": datetime.now().astimezone().isoformat()}

    @staticmethod
    def read_get(dn, attributes=None):
        values = dict(administrativeState="UNLOCKED", nCI="0x4001", mcc="311",
                      mnc="41", cellReservedForOperatorUse="NOT_RESERVED")
        return {"id": dn.split("=")[-1], "objectClass": "NRCell", "objectInstance": dn,
                "attributes": {k:v for k,v in values.items() if attributes is None or k in attributes}}
