from datetime import datetime
from typing import List, Callable

ACTION_ID="9d2e6a41-7f3b-4c58-a0d1-3e5b8c7f1a26"

class MockCmeTarget:
    def request_action(
        self,
        changes: list,
        rationale: str,
        on_outcome: Callable[[str, str, str, str], None]
    ) -> str:
        """
        Submit a configuration change action.

        Args:
            changes (list): List of configuration changes.
            e.g. [("SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBCUCPFunction=1,NRCellCU=60,MeasEmbb=1", "a3OffsetRsrp", 4]
            rationale (str): Reason for requesting the changes.
            on_outcome (callable, optional): Callback function
                to handle the action outcome.

        Returns:
            str: Generated action ID.
        """

        return ACTION_ID

write = MockCmeTarget()
