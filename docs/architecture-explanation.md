# Architecture explanation

![Architecture](../architecture/roottrace-architecture.png)

## Data passed between steps

| Step | Input | Output placed at |
|---|---|---|
| Collector → workflow | the incident item | `$` |
| CollectEvidence | `InstanceId`, `IncidentId`, `AlarmName` | `$.collection.evidence` |
| DiagnoseIncident | `IncidentId`, `evidence` | `$.analysis.diagnosis` |
| SafetyDecision | `incidentType`, `confidence`, `ssmEvidence.status` | branch |
| RecoverApplication | `action`, `instanceId`, `IncidentId`, `AlarmName` | `$.recovery.recovery` |
| RecoveryNotRequired (Pass) | `Cause` = probable cause, `Reason` = recommended action | `$` |
| RecoveryFailed, DiagnosisFailed, EvidenceCollectionFailed (Pass) | `Error` = `$.error.Cause` | `$` |
| StartReliabilityWorkflow | `$` | starts the reliability state machine |

Lambdas do not call each other; Step Functions calls them. The Evidence Collector has two modes, chosen by `action`.

## Reliability state machine

Retries `Lambda.ServiceException`, `Lambda.AWSLambdaException`, `Lambda.SdkClientException` and `Lambda.TooManyRequestsException` after 2, 4 and 8 seconds. Other errors fail at once. It has no `Catch`. The incident workflow starts it asynchronously and does not wait for its result, so a reliability execution failure does not fail the incident execution. Check the reliability execution history if an incident record or notification is missing.

## Template provenance

The incident template uses the state names and transitions visible in the deployed workflow graph. Its state settings and integration parameters are reconstructed from the available Lambda code and project files; the template is not an export from AWS and has not been deployed or live-tested. Compare it with the current AWS definition before deployment.
