# Incident lifecycle

![Lifecycle](../architecture/incident-workflow.png)

1. A metric crosses its alarm threshold.
2. The alarm enters `ALARM`.
3. EventBridge invokes the Collector.
4. The Collector ignores other states, takes `InstanceId` from the metric dimensions and skips a repeat of the same alarm and instance within 10 minutes.
5. It writes a `Detected` item and starts the workflow.
6. The Evidence Collector reads CPU, disk, memory and app health, and runs `systemctl is-active`, `df -h /` and `free -m`.
7. The Diagnosis Engine applies the rules shown above, first match wins.
8. The workflow recovers or finalizes.

The rules do not look at which alarm fired. A CPU alarm while the service is stopped still leads to recovery.

## Statuses

`Detected` → `Resolved`, `RecoveryNotRequired` or `RecoveryFailed`. `WorkflowStartFailed` means Step Functions could not be started.
