# Security

## In place
- Instance ID allow-check in the Evidence Collector and Diagnosis Engine.
- Recovery command is fixed text; no event data is inserted into it.
- Configuration through environment variables; no credentials in code.

## Watch out for
- `AWS-RunShellScript` runs as root. IAM cannot limit which commands are sent.
- Anyone who can invoke the Evidence Collector with `action=RecoverApplication` can trigger a start and mark an existing incident resolved.
- The recovery path does not re-check the diagnosis inside the Lambda; the workflow's Choice state is that gate.
- Full events and evidence are logged. Set a log retention period.
- SNS messages contain the instance ID.

## Hardening ideas
Custom SSM document with the fixed command, KMS encryption for SNS and logs, IMDSv2 required, DynamoDB point-in-time recovery, alarms on Lambda and workflow failures.
