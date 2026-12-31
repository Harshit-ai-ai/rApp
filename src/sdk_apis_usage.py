from mockSDK import sdk

#################################################
# SDK: CM APIs
#################################################
def on_cm(notification):
    print("CM Notification received:", notification)
        # Prepare the request body

#API1:sdk.cm.read.get
cell_response = sdk.cm.read.get("SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBCUCPFunction=1,NRCellCU=60")
gnb_response = sdk.cm.read.get("SubNetwork=SMO-RAN,ManagedElement=gnb-9")

print("********** sdk.cm.read.get *************")
print("Cell CM data:", cell_response)
print("")
print("GNB CM data:", gnb_response)
print("")

#API2:sdk.cm.read.subscribe
subscriptionId = sdk.cm.read.subscribe(
    "SubNetwork=SMO-RAN",
    ["notifyMOIAttributeValueChanges"],
    "BASE_SUBTREE",
    on_cm
)
print("********** sdk.cm.read.subscribe *************")
print("subscriptionId:", subscriptionId)
print("")

#API3:sdk.cm.read.unsubscribe
sdk.cm.read.unsubscribe(subscriptionId)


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
print("********** sdk.cm.write.request_action *******")
print(action_id)
print("")


#################################################
# SDK: FM APIs
#################################################
def on_alarms(data_job_id, records):
    print("FM Notification received:", data_job_id, records)

#API5:sdk.data.fm.create_job
alarm_job = sdk.data.fm.create_job(
    object_instances=[
        "SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBDUFunction=1,NRCellDU=60",
        "SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBDUFunction=1,NRCellDU=61"],
    perceived_severity=["CRITICAL", "MAJOR"],
    alarm_names=["GNB_AMF_INTF_DOWN", "COM_ALARM_AMF_COMM_DOWN"],
    on_records=on_alarms)
print("********** sdk.data.fm.create_job *******")
print(alarm_job)
print("")

#API6:sdk.data.fm.get_active_alarms
active_alarms = sdk.data.fm.get_active_alarms(
    object_instances=["SubNetwork=SMO-RAN,ManagedElement=gnb-9,GNBDUFunction=1,NRCellDU=60"])
print("********** sdk.data.fm.get_active_alarms *******")
print(active_alarms)
print("")

#API7:sdk.data.fm.delete_job
sdk.data.fm.delete_job(alarm_job)

#################################################
# SDK: PM APIs
#################################################
def on_pm(data_job_id, records):
    print("PM Notification received:", data_job_id, records)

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
print("********** sdk.data.pm.create_job **************")
print(job_id)
print("")

#API9:sdk.data.pm.delete_job
sdk.data.pm.delete_job(job_id)
