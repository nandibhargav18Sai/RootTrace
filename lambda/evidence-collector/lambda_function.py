import json
import time
import os
import boto3
from datetime import datetime, timedelta, timezone

REGION = os.environ.get("AWS_REGION", "ap-southeast-2")
INSTANCE_ID = os.environ.get("TARGET_INSTANCE_ID")
TABLE_NAME = os.environ.get("TABLE_NAME", "RootTrace-Incidents")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN")

cloudwatch = boto3.client("cloudwatch", region_name=REGION)
ssm = boto3.client("ssm", region_name=REGION)
dynamodb = boto3.resource("dynamodb", region_name=REGION)
sns = boto3.client("sns", region_name=REGION)
table = dynamodb.Table(TABLE_NAME)


def validate_configuration():
    if not INSTANCE_ID:
        raise ValueError("TARGET_INSTANCE_ID environment variable is missing.")


def validate_instance(instance_id):
    validate_configuration()
    if instance_id != INSTANCE_ID:
        raise ValueError(f"Unauthorized instance: {instance_id}")


def update_incident(incident_id, recovery_result):
    if not incident_id:
        raise ValueError("IncidentId is required for DynamoDB update.")
    resolved_at = datetime.now(timezone.utc).isoformat()
    response = table.update_item(
        Key={"IncidentId": incident_id},
        UpdateExpression=(
            "SET #status = :status, #cause = :cause, #action = :action, "
            "#confidence = :confidence, #resolvedAt = :resolvedAt, "
            "#commandId = :commandId"
        ),
        ConditionExpression="attribute_exists(IncidentId)",
        ExpressionAttributeNames={
            "#status": "Status", "#cause": "Cause", "#action": "Action",
            "#confidence": "Confidence", "#resolvedAt": "ResolvedAt",
            "#commandId": "RecoveryCommandId"
        },
        ExpressionAttributeValues={
            ":status": "Resolved",
            ":cause": "FastAPI application service was stopped.",
            ":action": "Application is running and health check passed.",
            ":confidence": "High",
            ":resolvedAt": resolved_at,
            ":commandId": recovery_result["commandId"]
        },
        ReturnValues="ALL_NEW"
    )
    print("DynamoDB incident updated:", incident_id)
    return response["Attributes"]


def send_recovery_notification(incident_id, recovery_result, alarm_name, resolved_at):
    if not SNS_TOPIC_ARN:
        print("SNS_TOPIC_ARN not configured; skipping recovery notification.")
        return "Skipped"
    message = {
        "Project": "RootTrace",
        "Notification": "Application recovery successful",
        "IncidentId": incident_id,
        "AlarmName": alarm_name or "Unknown",
        "InstanceId": recovery_result["instanceId"],
        "Cause": "FastAPI application service was stopped.",
        "Action": "Application is running and health check passed.",
        "HealthCheck": "Passed",
        "Status": "Resolved",
        "RecoveryCommandId": recovery_result["commandId"],
        "ResolvedAt": resolved_at
    }
    try:
        response = sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject="RootTrace: Incident Recovered",
            Message=json.dumps(message, indent=2)
        )
        print("SNS recovery notification sent. MessageId:", response["MessageId"])
        return "Sent"
    except Exception as error:
        print("SNS notification failed:", str(error))
        return "Failed"


def get_metric(namespace, metric_name, dimensions):
    end_time = datetime.now(timezone.utc)
    response = cloudwatch.get_metric_statistics(
        Namespace=namespace,
        MetricName=metric_name,
        Dimensions=dimensions,
        StartTime=end_time - timedelta(minutes=15),
        EndTime=end_time,
        Period=300,
        Statistics=["Average"]
    )
    datapoints = response.get("Datapoints", [])
    if not datapoints:
        return None
    latest = max(datapoints, key=lambda point: point["Timestamp"])
    return round(latest["Average"], 2)


def get_ssm_evidence():
    commands = [
        "systemctl is-active roottrace-app || true",
        "df -h /",
        "free -m"
    ]
    response = ssm.send_command(
        InstanceIds=[INSTANCE_ID],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": commands},
        TimeoutSeconds=30
    )
    command_id = response["Command"]["CommandId"]
    terminal_states = [
        "Success", "Failed", "Cancelled", "TimedOut", "Undeliverable",
        "Terminated", "DeliveryTimedOut", "ExecutionTimedOut"
    ]
    for _ in range(20):
        try:
            result = ssm.get_command_invocation(
                CommandId=command_id, InstanceId=INSTANCE_ID
            )
            status = result["Status"]
            if status in terminal_states:
                return {
                    "status": status,
                    "output": result.get("StandardOutputContent", ""),
                    "error": result.get("StandardErrorContent", "")
                }
        except ssm.exceptions.InvocationDoesNotExist:
            pass
        time.sleep(2)
    return {
        "status": "Pending",
        "output": "",
        "error": "SSM command did not finish within the waiting period."
    }


def recover_application(instance_id, incident_id, alarm_name):
    validate_instance(instance_id)
    if not incident_id:
        raise ValueError("Recovery denied: IncidentId is missing.")
    command = (
        "set -e; "
        "if systemctl is-active --quiet roottrace-app; then "
        "echo 'Application already active; verifying health.'; "
        "else echo 'Application inactive; starting service.'; "
        "sudo systemctl start roottrace-app; fi; "
        "sleep 2; systemctl is-active --quiet roottrace-app; "
        "curl -fsS --max-time 5 http://127.0.0.1:8000/health"
    )
    response = ssm.send_command(
        InstanceIds=[INSTANCE_ID],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": [command]},
        TimeoutSeconds=30
    )
    command_id = response["Command"]["CommandId"]
    terminal_failures = [
        "Failed", "Cancelled", "TimedOut", "Undeliverable", "Terminated",
        "DeliveryTimedOut", "ExecutionTimedOut"
    ]
    for _ in range(15):
        try:
            result = ssm.get_command_invocation(
                CommandId=command_id, InstanceId=INSTANCE_ID
            )
            status = result["Status"]
            if status == "Success":
                recovery_result = {
                    "decision": "RECOVERED",
                    "instanceId": INSTANCE_ID,
                    "commandId": command_id,
                    "status": status,
                    "output": result.get("StandardOutputContent", "")
                }
                updated_item = update_incident(incident_id, recovery_result)
                recovery_result["incidentStatus"] = updated_item["Status"]
                recovery_result["resolvedAt"] = updated_item["ResolvedAt"]
                recovery_result["notificationStatus"] = send_recovery_notification(
                    incident_id, recovery_result, alarm_name,
                    updated_item["ResolvedAt"]
                )
                return recovery_result
            if status in terminal_failures:
                raise RuntimeError(
                    "Recovery failed: " + status + ". " +
                    result.get("StandardErrorContent", "")
                )
        except ssm.exceptions.InvocationDoesNotExist:
            pass
        time.sleep(3)
    raise TimeoutError("Recovery did not finish within the polling limit.")


def lambda_handler(event, context):
    validate_configuration()
    print("RootTrace Evidence Collector Started")
    print("Input:", json.dumps(event, default=str))
    if event.get("action") == "RecoverApplication":
        return recover_application(
            event.get("instanceId", ""),
            event.get("IncidentId", ""),
            event.get("AlarmName", "Unknown")
        )
    incoming_instance = event.get("InstanceId")
    if incoming_instance:
        validate_instance(incoming_instance)
    evidence = {
        "instanceId": INSTANCE_ID,
        "collectedAt": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "cpuPercent": get_metric(
                "AWS/EC2", "CPUUtilization",
                [{"Name": "InstanceId", "Value": INSTANCE_ID}]
            ),
            "diskUsedPercent": get_metric(
                "RootTrace/EC2", "disk_used_percent",
                [
                    {"Name": "InstanceId", "Value": INSTANCE_ID},
                    {"Name": "device", "Value": "nvme0n1p1"},
                    {"Name": "fstype", "Value": "xfs"},
                    {"Name": "path", "Value": "/"}
                ]
            ),
            "memoryUsedPercent": get_metric(
                "RootTrace/EC2", "mem_used_percent",
                [{"Name": "InstanceId", "Value": INSTANCE_ID}]
            ),
            "appHealth": get_metric(
                "RootTrace/AppHealth", "AppHealth",
                [{"Name": "InstanceId", "Value": INSTANCE_ID}]
            )
        },
        "ssmEvidence": get_ssm_evidence()
    }
    print("Evidence collected:", json.dumps(evidence, default=str))
    return {"statusCode": 200, "evidence": evidence}
