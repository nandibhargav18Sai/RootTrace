# Incident lifecycle

![Lifecycle](../architecture/incident-workflow.png)

1. A metric crosses its alarm threshold.
2. The alarm enters `ALARM`.
3. EventBridge invokes the Collector.
4. The Collector ignores other states, takes `InstanceId` from the metric dimensions and checks for a recent `Detected` incident with the same alarm and instance within 10 minutes.
5. If no matching active incident is found, it writes a new `Detected` item and starts the incident workflow. If workflow startup fails, the item is changed to `WorkflowStartFailed`; that status no longer suppresses a retry.
6. The Evidence Collector reads CPU, disk, memory and app health, and runs `systemctl is-active`, `df -h /` and `free -m`.
7. The Diagnosis Engine applies the rules shown above, first match wins.
8. The workflow either invokes guarded recovery or starts the separate reliability state machine to record a no-recovery or failure outcome.

The deduplication filter now checks status as well as alarm, instance and timestamp. It still uses a scan followed by a write, so simultaneous events can race; a conditional write with a deterministic key remains a required hardening task.

The rules do not look at which alarm fired. A CPU alarm while the service is stopped can still lead to recovery if the diagnosis and safety conditions pass.

## Statuses

`Detected` → `Resolved`, `RecoveryNotRequired` or `RecoveryFailed`. `WorkflowStartFailed` means Step Functions could not be started. The reliability state machine runs asynchronously; check its execution history for finalization failures.
