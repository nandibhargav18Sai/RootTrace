# Project overview

RootTrace shortens the path from alarm to explanation. "Correlation" here means combining four CloudWatch metrics with the live service state in ordered, deterministic rules. There is no machine learning.

| Component | Responsibility |
|---|---|
| `RootTrace-Collector` | Parse alarm event, deduplicate, store, start workflow |
| `RootTrace-Evidence-Collector` | Read metrics, run SSM evidence; on request, restart, verify, record and notify |
| `RootTrace-Diagnosis-Engine` | Apply rules; reject other instances |
| `RootTrace-Reliability-Handler` | Record failed or not-required recovery and notify |

| Service | Why it is used |
|---|---|
| EC2 | Runs the monitored application |
| CloudWatch | Metrics, alarms, Lambda logs |
| EventBridge | Routes alarm state changes |
| Lambda | Runs the logic |
| Step Functions | Orders the steps and catches errors |
| Systems Manager | Runs commands without SSH |
| DynamoDB | Incident records |
| SNS | Email |
| IAM | Scoped permissions |
