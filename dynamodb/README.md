# Incident table

Partition key `IncidentId` (String), no sort key.

| Attribute | Written by | Notes |
|---|---|---|
| `IncidentId`, `AlarmName`, `AlarmState`, `InstanceId`, `Timestamp` | Collector | `IncidentId` is `INC-<uuid>` |
| `Status` | all writers | `Detected`, `Resolved`, `RecoveryNotRequired`, `RecoveryFailed`, `WorkflowStartFailed` |
| `Cause`, `Action` | all writers | |
| `Confidence`, `RecoveryCommandId` | Evidence Collector | successful recovery only |
| `ResolvedAt` | Evidence Collector, Reliability Handler | also set on unresolved outcomes |

Collected evidence and the full diagnosis are not stored in the table; find them in Step Functions execution history and CloudWatch Logs.
