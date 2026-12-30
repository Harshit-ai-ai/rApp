from datetime import datetime
from typing import List, Callable

ACTION_ID="9d2e6a41-7f3b-4c58-a0d1-3e5b8c7f1a26"

class MockCmeTarget:
    def request_action(
        self,
        changes: list,
        rationale: str,
        on_outcome: Callable
    ) -> str:
        """
        Submit a configuration change action.

        Args:
            changes (list): List of configuration changes.
            rationale (str): Reason for requesting the changes.
            on_outcome (callable, optional): Callback function
                to handle the action outcome.

        Returns:
            str: Generated action ID.
        """

        # Prepare the request body
        response = {
            "actionId": ACTION_ID,
            "status": "PENDING_APPROVAL",
            "acceptedAt": datetime.now().astimezone().isoformat()
        }
        return response

write = MockCmeTarget()
