![RootTrace](visuals/banner.png)

# RootTrace: AWS Incident Root-Cause Correlation Engine

RootTrace watches a FastAPI service on Amazon EC2. When a CloudWatch alarm fires, it gathers metrics and live system state, applies rule-based diagnosis, restarts the application only when it has confirmed the service is stopped, records the outcome in DynamoDB and emails it through SNS.

> Learning project. Test in a non-production account.

![Stages](visuals/project-overview.png)

## Problem

An alarm says that something is wrong, not why. An engineer still has to log in, check the service, disk and memory, decide what happened, act, verify and write it down.

## Objectives

- Turn alarms into incident records without manual steps.
- Collect evidence from CloudWatch and from the instance itself, without SSH.
- Produce an explainable diagnosis: cause, reason, confidence and next step.
- Automate one low-risk fix, and leave everything else to a person.

## Use case

A small team runs an API on a single EC2 instance. If someone stops the service or it goes down cleanly overnight, RootTrace starts it, checks `/health` and emails the result. For high CPU, disk or memory it records a diagnosis and notifies, but changes nothing.

## Features

![Features](visuals/features.png)

## Technology

![AWS services](visuals/technology-stack.png)

Python (boto3) Lambda functions, Amazon States Language, FastAPI, systemd.

## Architecture

![Architecture](architecture/roottrace-architecture.png)

EC2 and the CloudWatch Agent publish metrics. An alarm change goes through EventBridge to the **Collector**, which deduplicates, stores the incident and starts **Step Functions**. The workflow calls the **Evidence Collector**, then the **Diagnosis Engine**, then either the Evidence Collector again (recovery) or starts the separate reliability state machine, which invokes the **Reliability Handler**. Details: [architecture explanation](docs/architecture-explanation.md).

## Incident lifecycle

![Incident workflow](architecture/incident-workflow.png)

See [incident lifecycle](docs/incident-lifecycle.md).

## Automated recovery and safety conditions

![Recovery workflow](architecture/recovery-workflow.png)

A restart happens only if all of these hold:

1. `AppHealth` is below 1, the SSM evidence command succeeded and reported `inactive`.
2. The diagnosis is `ApplicationFailure` with `High` confidence.
3. The instance ID equals `TARGET_INSTANCE_ID`.
4. It is reported `Resolved` only if systemd says active **and** `/health` responds.

A service in the `failed` state is **not** restarted (see limitations).

## Reliability workflow

![Reliability workflow](architecture/reliability-workflow.png)

The incident workflow starts this separate state machine for no-recovery and failure outcomes. It retries the Reliability Handler on transient Lambda errors. The incident workflow does not wait for the reliability execution to finish; check its execution history if an incident record or email is missing. The template follows the state names and transitions visible in the deployed graph, but its state settings are reconstructed and have not been deployed or live-tested.

## Observability

![Monitoring](visuals/monitoring-observability.png)

## Repository layout

```text
RootTrace/
├── architecture/     diagrams (PNG, SVG) and editable sources
├── visuals/          banner and infographics
├── lambda/           four functions
├── step-functions/   two state machine templates
├── ec2/              service, health check, timer
├── cloudwatch/       agent config and alarm script
├── eventbridge/      rule pattern
├── dynamodb/  sns/  iam/  events/
├── tests/            offline tests
├── docs/             guides and reports
└── screenshots/      capture checklist
```

## Setup and deployment

You need an AWS account, AWS CLI v2, an EC2 instance running Amazon Linux 2023 and an email address. Follow the [AWS setup guide](docs/aws-setup-guide.md), then the [deployment guide](docs/deployment-guide.md). The default region is `ap-southeast-2`.

## Testing

```bash
pip install boto3
python -m unittest discover -s tests -v
```

16 offline tests run the real handlers against mocked AWS clients. They do not prove that a deployment works.

| Live scenario | Result reported by the author (no logs included) |
|---|---|
| Service stopped | Restarted, health verified, recovery email received |
| High CPU | `RecoveryNotRequired` |
| High disk, high memory | Alarms triggered with temporary test thresholds |
| Unauthorized instance | Rejected |

Procedures: [testing guide](docs/testing-guide.md). Review findings: [validation report](docs/validation-report.md).

## Security

Separate least-privilege role templates are in [`iam/`](iam/README.md). `ssm:SendCommand` with `AWS-RunShellScript` is powerful, so restrict who can change or invoke the Evidence Collector. More in [security](docs/security.md).

## Known limitations

- One target instance, one recoverable service.
- A `failed` (crashed) or hung service is diagnosed but not restarted.
- The Collector now treats only `Detected` incidents within the 10-minute window as duplicates. A conditional write is still needed to prevent simultaneous events from creating duplicate records.
- Evidence is not persisted to DynamoDB.
- Any finalization failure is labelled `RecoveryFailed`, even if no recovery was attempted.
- Original FastAPI code, agent config, timer and alarm settings are not in the repository; examples stand in for them.

## Future improvements

Recovery for the `failed` state (pending a safety decision), conditional writes for race-safe deduplication, stronger reliability-workflow failure handling, stored evidence, a `WorkflowFailed` status, infrastructure as code and CI.

## Cleanup

Follow the [cleanup guide](docs/cleanup-guide.md) to stop charges.

## Learning outcomes

Event-driven design, Step Functions error routing, remote operations with SSM, custom metrics, guarded automation, and checking documentation against code.

## License

[MIT](LICENSE)
