from datetime import datetime
from functools import partial

from test.mockSMO import PM, FM, CM


class SubscriptionService:
    """Call the mock SMO and register each returned ID."""

    def __init__(self, registry):
        self.registry = registry

    def register_enabled(self, cfg, receive):
        network = cfg["networkConfiguration"]
        targets = network["cells"] or network["managedElement"]
        pm = cfg["pmDataSubscription"]
        if pm["enabled"]:
            reply = PM.create_job(pm["counter_names"], targets,
                                  int(pm["granularityPeriod"]), int(pm["reportingPeriod"]),
                                  datetime.now().astimezone().isoformat(),
                                  partial(receive, "pm"), pm["deliveryMode"])
            self.registry.add(reply["dataJobId"], "pm", reply)
        fm = cfg["fmDataSubscription"]
        if fm["enabled"]:
            reply = FM.create_job(targets, fm["perceivedSeverity"], fm["alarm_names"],
                                  partial(receive, "fm"))
            self.registry.add(reply["dataJobId"], "fm", reply)
        cm = cfg["cmDataSubscription"]
        if cm["enabled"]:
            reply = CM.read_subscribe(network["subNetwork"], [cm["notificationType"]],
                                      cm["scope"], partial(receive, "cm"))
            self.registry.add(reply["subscriptionId"], "cm", reply)
