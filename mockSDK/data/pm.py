from datetime import datetime
from typing import List, Callable, Optional

PM_JOB_ID="3a8f5e21-9c47-4b0d-a1f2-6d7e8c9b0a12"

class MockPM:
    def create_job(
        self,
        counters: List[str],
        object_instances: List[str],
        granularity_seconds: int,
        reporting_seconds: int,
        window_start: str,
        on_records: Callable[[str, str], None],
        mode: str,
        window_stop: Optional[str] = None
    ) -> {}:
        """
        Creates a PM data collection job.
        Args:
            counters: List of PM counters to collect.
            object_instances: List of managed object instances. e.g. cells.
            granularity_seconds: Data collection granularity in seconds.
            reporting_seconds: Data reporting interval in seconds.
            window_start: Collection window start timestamp.
            window_start: Collection window stop timestamp.
            on_records: Callback function invoked when PM records are available.
            mode: Collection mode (CONTINUOUS or onetime).
        Returns:
            dataJobId       # Unique identifier assigned to the PM data job.
        """
        return PM_JOB_ID

    def delete_job(
        self,
        data_job_id: str
    ) -> {}:
        """
        Args:
            data_job_id: str
        Returns:
            None
        """
        return None


pm = MockPM()
