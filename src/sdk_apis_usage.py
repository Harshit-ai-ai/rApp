from test.mockSDK import sdk

#################################################
# SDK: CM APIs
#################################################
def on_cm(notification):
    print("CM Notification received:", notification)

#API1:sdk.cm.read.get
response = sdk.cm.read.get("SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBCUCPFunction=1,NRCellCU=60")
response = sdk.cm.read.get("SubNetwork=SMO-RAN,ManagedElement=gnb-9")

#API2:sdk.cm.read.subscribe
response = sdk.cm.read.subscribe(
    "SubNetwork=SMO-RAN",
    ["notifyMOIAttributeValueChanges"],
    "BASE_SUBTREE",
    on_cm
)

#API3:sdk.cm.read.unsubscribe
sub_id=response["subscriptionId"]
sdk.cm.read.unsubscribe(sub_id)


def on_outcome(action_id, status, reason, results):
    if status == "PARTIALLY_APPLIED":
        failed = [r for r in results if r["status"] == "FAILED"]
    elif status == "REJECTED":
        print("operator said no:", reason)

#API4:sdk.cm.write.request_action
action_id = sdk.cm.write.request_action(
    changes=[("SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBCUCPFunction=1,NRCellCU=60,NRIntraNBRCell=61",
              "cioRsrpOffsetSsb", 3)],
    rationale="MRO: reduce too-late handovers on 60->61",
    on_outcome=on_outcome)
print(action_id)

#################################################
# SDK: FM APIs
#################################################
def on_alarms(notification):
    print("FM Notification received:", notification)

#API5:sdk.data.fm.create_job
alarm_job = sdk.data.fm.create_job(
    object_instances=[
        "SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBDUFunction=1,NRCellDU=60",
        "SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBDUFunction=1,NRCellDU=61"],
    perceived_severity=["CRITICAL", "MAJOR"],
    alarm_names=["GNB_AMF_INTF_DOWN", "COM_ALARM_AMF_COMM_DOWN"],
    on_records=on_alarms)
#print(alarm_job)

#API6:sdk.data.fm.get_active_alarms
active = sdk.data.fm.get_active_alarms(
    object_instances=["SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBDUFunction=1,NRCellDU=60"])
#print(active)

#API7:sdk.data.fm.delete_job
sdk.data.fm.delete_job(alarm_job)

#################################################
# SDK: PM APIs
#################################################
def on_pm(notification):
    print("PM Notification received:", notification)

#API8:sdk.data.pm.create_job
job_id = sdk.data.pm.create_job(
    counters=["RES.PRBUtilDL.Avg", "MAC.ActiveUECount.Avg",
              "RRC.ConnEstabAtt.Tot", "RRC.ConnEstabSucc.Tot"],
    object_instances=[
        "SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBDUFunction=1,NRCellDU=60",
        "SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBCUCPFunction=1,NRCellCU=60"],
    granularity_seconds=900,
    reporting_seconds=900,
    window_start="2026-12-14T12:00:00+05:30",
    on_records=on_pm,
    mode="CONTINUOUS")
#print(job_id)

#API9:sdk.data.pm.delete_job
sdk.data.pm.delete_job(job_id)
