import json
import os
from copy import deepcopy
from typing import Optional, List, Dict, Any, Callable

CM_SUB_ID="sub-0001"

class MockCME:
    def __init__(self, db_file="./test/mockSDK/cm/mockCMDatabase.json"):
        with open(db_file, "r") as f:
            self.database = json.load(f)

    def get(self, dn, attributes=None):
        # Split DN into hierarchy
        dn_parts = dn.split(",")
        # Find matching managed object
        matches = []
        def search(node, current_path):
            for rdn, obj in node.items():
                new_path = current_path + [rdn]
                # Check whether requested DN matches this path
                if (
                    len(new_path) >= len(dn_parts)
                    and new_path[-len(dn_parts):] == dn_parts
                ):
                    matches.append((obj, new_path))
                # Continue searching children
                children = obj.get("children", {})
                if children:
                    search(children, new_path)
        search(self.database, [])
        if not matches:
            raise KeyError(f"Object not found: {dn}")

        if len(matches) > 1:
            raise ValueError(f"Ambiguous DN: {dn}")

        obj, full_path = matches[0]
        # Deep copy to protect original database
        result = deepcopy(obj)
        # Construct complete object instance DN
        result["objectInstance"] = ",".join(full_path)
        # Return selected attributes only
        if attributes is not None:
            result["attributes"] = {
                key: value
                for key, value in result.get("attributes", {}).items()
                if key in attributes
            }
        return result


    def subscribe(
        self,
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

    def unsubscribe(
        self,
        sub_id: str,
    ) -> {}:
        """
        Args:
            sub_id: str

        Returns:
                None
        """
        return None


read = MockCME()
