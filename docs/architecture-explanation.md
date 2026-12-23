# Architecture explanation

![Architecture](../architecture/roottrace-architecture.png)

## Data passed between steps

| Step | Input | Output placed at |
|---|---|---|
| Collector → workflow | the incident item | `$` |
| CollectEvidence | `InstanceId`, `IncidentId`, `AlarmName` | `$.collection.evidence` |
| DiagnoseIncident | `IncidentId`, `evidence` | `$.analysis.diagnosis` |
| RecoveryDecision | `incidentType`, `confidence`, `ssmEvidence.status` | branch |
| RecoverApplication | `action`, `instanceId`, `IncidentId`, `AlarmName` | `$.recovery.recovery` |
| FinalizeNoRecovery | `Cause` = probable cause, `Reason` = recommended action | task output |
| FinalizeFailure | `Error` = `$.error.Cause` | task output |

Lambdas do not call each other; Step Functions calls them. The Evidence Collector has two modes, chosen by `action`.

## Reliability state machine

Retries `Lambda.ServiceException`, `Lambda.AWSLambdaException`, `Lambda.SdkClientException` and `Lambda.TooManyRequestsException` after 2, 4 and 8 seconds. Other errors fail at once. It has no `Catch`. No file named "V2" was supplied; this describes `reliability-workflow-template.asl.json`. If your account has a newer version, export it and compare.
