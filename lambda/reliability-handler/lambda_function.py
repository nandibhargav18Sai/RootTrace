import json
import os
import boto3
from datetime import datetime, timezone

REGION = os.environ.get("AWS_REGION", "ap-southeast-2")
TABLE_NAME = os.environ.get("TABLE_NAME", "RootTrace-Incidents")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN")

dynamodb = boto3.resource("dynamodb", region_name=REGION)
sns = boto3.client("sns", region_name=REGION)
table = dynamodb.Table(TABLE_NAME)


def lambda_handler(event, context):
    print("RootTrace Reliability Handler started")
    print("Input:", json.dumps(event, default=str))
    incident_id = event.get("IncidentId")
    action = event.get("action")
    alarm_name = event.get("AlarmName", "Unknown")
    instance_id = event.get("InstanceId", "Unknown")
    if not incident_id:
        raise ValueError("IncidentId is required.")

    if action == "RecoveryFailed":
        status = "RecoveryFailed"
        cause = event.get("Cause", "Application recovery attempt failed.")
        description = event.get("Error", "Manual investigation is required.")
    elif action == "RecoveryNotRequired":
        status = "RecoveryNotRequired"
        cause = event.get("Cause", "Recovery safety conditions were not satisfied.")
        description = event.get("Reason", "Automatic recovery was not approved.")
    else:
        raise ValueError("Unsupported action: " + str(action))

    timestamp = datetime.now(timezone.utc).isoformat()
    table.update_item(
        Key={"IncidentId": incident_id},
        UpdateExpression=(
            "SET #status = :status, #cause = :cause, "
            "#action = :action, #resolvedAt = :resolvedAt"
        ),
        ConditionExpression="attribute_exists(IncidentId)",
        ExpressionAttributeNames={
            "#status": "Status", "#cause": "Cause",
            "#action": "Action", "#resolvedAt": "ResolvedAt"
        },
        ExpressionAttributeValues={
            ":status": status, ":cause": cause,
            ":action": description, ":resolvedAt": timestamp
        }
    )

    message = {
        "Project": "RootTrace", "IncidentId": incident_id,
        "AlarmName": alarm_name, "InstanceId": instance_id,
        "Status": status, "Cause": cause,
        "Action": description, "Timestamp": timestamp
    }
    notification_status = "Skipped"
    if SNS_TOPIC_ARN:
        try:
            response = sns.publish(
                TopicArn=SNS_TOPIC_ARN,
                Subject="RootTrace: " + status,
                Message=json.dumps(message, indent=2)
            )
            notification_status = "Sent"
            print("SNS notification sent:", response["MessageId"])
        except Exception as error:
            notification_status = "Failed"
            print("SNS notification failed:", str(error))
    else:
        print("SNS_TOPIC_ARN not configured; notification skipped.")

    return {
        "IncidentId": incident_id,
        "Status": status,
        "NotificationStatus": notification_status,
        "Timestamp": timestamp
    }
