from datetime import datetime
from typing import List, Callable

FM_JOB_ID="3a8f5e21-9c47-4b0d-a1f2-6d7e8c9b0a12"

class MockFM:
    def create_job(
        self,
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

    
    def delete_job(
        self,
        alarm_job: str
    ) -> {}:
        """
        Args:
            alarm_job: str
        Returns:
            {
                # None
            }
        """
        return None


    def get_active_alarms(
        self,
        object_instances: List[str],
        perceived_severity: List[str] = None,
    ) -> {}:
        """
        Args:
            object_instances: List of managed object instances to monitor.
            perceived_severity: List of alarm severity levels to filter(e.g., CRITICAL, MAJOR, MINOR, WARNING).
        Returns:
            {
                # Return alarm records response
            }
        """
        response = {
            "numOfAlarmRecords": 1,
            "lastModification": "2026-12-14T11:36:02+05:30",
            "alarmRecords": {
                "gnb-9-0007": {
                    "objectInstance": object_instances[0],
                    "notificationId": 4711,
                    "alarmRaisedTime": "2026-12-14T11:36:02+05:30",
                    "alarmType": "COMMUNICATIONS_ALARM",
                    "probableCause": "LOSS_OF_SIGNAL",
                    "specificProblem": "GNB_AMF_INTF_DOWN",
                    "perceivedSeverity": "MAJOR"
                }
            }
        }
        return response

fm = MockFM()
