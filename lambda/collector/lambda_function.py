import json
import os
import boto3
import uuid
from datetime import datetime, timezone, timedelta
from boto3.dynamodb.conditions import Attr

REGION = os.environ.get("AWS_REGION", "ap-southeast-2")
TABLE_NAME = os.environ.get("TABLE_NAME", "RootTrace-Incidents")
STATE_MACHINE_ARN = os.environ.get("STATE_MACHINE_ARN")
DEDUPLICATION_WINDOW_MINUTES = int(os.environ.get("DEDUPLICATION_WINDOW_MINUTES", "10"))

dynamodb = boto3.resource("dynamodb", region_name=REGION)
table = dynamodb.Table(TABLE_NAME)
stepfunctions = boto3.client("stepfunctions", region_name=REGION)


def find_recent_incident(alarm_name, instance_id):
    cutoff_time = (
        datetime.now(timezone.utc)
        - timedelta(minutes=DEDUPLICATION_WINDOW_MINUTES)
    ).isoformat()
    scan_kwargs = {
        "FilterExpression": (
            Attr("AlarmName").eq(alarm_name)
            & Attr("InstanceId").eq(instance_id)
            & Attr("Timestamp").gte(cutoff_time)
            & Attr("Status").eq("Detected")
        ),
        "ProjectionExpression": "IncidentId, #status, #timestamp",
        "ExpressionAttributeNames": {
            "#status": "Status", "#timestamp": "Timestamp"
        }
    }
    while True:
        response = table.scan(**scan_kwargs)
        items = response.get("Items", [])
        if items:
            return items[0]
        last_key = response.get("LastEvaluatedKey")
        if not last_key:
            break
        scan_kwargs["ExclusiveStartKey"] = last_key
    return None


def lambda_handler(event, context):
    print("RootTrace Collector Started")
    print("Received Event:", json.dumps(event, default=str))
    detail = event.get("detail", {})
    alarm_name = detail.get("alarmName", "Unknown")
    state = detail.get("state", {}).get("value", "Unknown")
    if state != "ALARM":
        return {"statusCode": 200, "message": "Event ignored", "alarmState": state}

    instance_id = "Unknown"
    for metric in detail.get("configuration", {}).get("metrics", []):
        metric_stat = metric.get("metricStat", {})
        dimensions = metric_stat.get("metric", {}).get("dimensions", {})
        if "InstanceId" in dimensions:
            instance_id = dimensions["InstanceId"]
            break
    if instance_id == "Unknown":
        return {"statusCode": 400, "message": "InstanceId not found"}
    existing_incident = find_recent_incident(alarm_name, instance_id)
    if existing_incident:
        existing_id = existing_incident["IncidentId"]
        print("Duplicate alarm detected. Skipping incident:", existing_id)
        return {
            "statusCode": 200,
            "message": "Duplicate incident skipped",
            "incidentId": existing_id
        }

    incident_id = "INC-" + str(uuid.uuid4())
    incident = {
        "IncidentId": incident_id,
        "AlarmName": alarm_name,
        "AlarmState": state,
        "InstanceId": instance_id,
        "Status": "Detected",
        "Cause": "Not investigated yet",
        "Action": "Pending",
        "Timestamp": datetime.now(timezone.utc).isoformat()
    }
    table.put_item(Item=incident)
    print("Incident saved successfully:", incident_id)

    if not STATE_MACHINE_ARN:
        raise ValueError("STATE_MACHINE_ARN environment variable is missing.")
    try:
        execution = stepfunctions.start_execution(
            stateMachineArn=STATE_MACHINE_ARN,
            input=json.dumps(incident)
        )
        print("Step Functions execution started:", execution["executionArn"])
    except Exception as error:
        print("Step Functions execution failed:", str(error))
        table.update_item(
            Key={"IncidentId": incident_id},
            UpdateExpression="SET #status = :status, #action = :action",
            ExpressionAttributeNames={"#status": "Status", "#action": "Action"},
            ExpressionAttributeValues={
                ":status": "WorkflowStartFailed",
                ":action": "Step Functions execution could not be started."
            }
        )
        raise

    return {
        "statusCode": 200,
        "message": "RootTrace incident saved successfully",
        "incidentId": incident_id
    }
