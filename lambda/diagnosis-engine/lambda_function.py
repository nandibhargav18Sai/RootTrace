import os

TARGET_INSTANCE_ID = os.environ.get("TARGET_INSTANCE_ID")


def lambda_handler(event, context):
    print("RootTrace Diagnosis Engine Started")
    evidence = event.get("evidence", event)
    instance_id = evidence.get("instanceId", event.get("InstanceId", "Unknown"))

    if not TARGET_INSTANCE_ID:
        raise ValueError("TARGET_INSTANCE_ID environment variable is missing.")
    if instance_id != TARGET_INSTANCE_ID:
        raise ValueError(f"Unauthorized instance: {instance_id}")

    metrics = evidence.get("metrics", {})
    ssm = evidence.get("ssmEvidence", {})
    cpu = metrics.get("cpuPercent")
    disk = metrics.get("diskUsedPercent")
    memory = metrics.get("memoryUsedPercent")
    app_health = metrics.get("appHealth")
    ssm_output = str(ssm.get("output", "")).lower()
    ssm_success = ssm.get("status") == "Success"
    service_inactive = (
        "inactive" in ssm_output.splitlines()
        or "active: inactive" in ssm_output
        or "activestate=inactive" in ssm_output
    )

    cause = "Unknown"
    reason = "Available evidence does not match a known incident rule."
    confidence = "Low"
    recommended_action = "Manual investigation required."
    incident_type = "Unknown"

    if app_health is not None and app_health < 1 and ssm_success and service_inactive:
        cause = "FastAPI application service is stopped."
        reason = (
            f"CloudWatch reports application health as {app_health}, below "
            "the healthy value of 1, and SSM confirms roottrace-app is inactive."
        )
        confidence = "High"
        recommended_action = "Consider a controlled application restart."
        incident_type = "ApplicationFailure"
    elif cpu is not None and cpu > 80:
        cause = "High CPU utilization detected."
        reason = f"EC2 CPU utilization is {cpu}% (threshold: 80%)."
        confidence = "High"
        recommended_action = "Investigate CPU-consuming processes before action."
        incident_type = "HighCPU"
    elif disk is not None and disk >= 80:
        cause = "High disk utilization detected."
        reason = f"Root disk usage is {disk}% (threshold: 80%)."
        confidence = "High"
        recommended_action = "Investigate large files and logs before cleanup."
        incident_type = "HighDisk"
    elif memory is not None and memory >= 80:
        cause = "High memory utilization detected."
        reason = f"Memory usage is {memory}% (threshold: 80%)."
        confidence = "High"
        recommended_action = "Investigate memory-consuming processes."
        incident_type = "HighMemory"
    elif app_health is not None and app_health < 1:
        cause = "Application health check failed."
        reason = (
            f"CloudWatch reports application health as {app_health}, "
            "but SSM evidence is insufficient to confirm the cause."
        )
        confidence = "Medium"
        recommended_action = "Collect more service evidence."
        incident_type = "ApplicationFailure"

    result = {
        "incidentId": event.get("IncidentId", "Unknown"),
        "instanceId": instance_id,
        "incidentType": incident_type,
        "probableCause": cause,
        "reason": reason,
        "confidence": confidence,
        "recommendedAction": recommended_action,
        "evidence": evidence
    }
    print("Diagnosis Result:", result)
    return result
