# Validation report (24 December 2026)

## Scope and evidence

This branch combines the existing GitHub project with selected documentation and workflow corrections from the Claude ZIP. The screen recording was used to compare the visible deployed workflow graph. The graph includes a separate reliability workflow start. The Claude ZIP does not contain replacement Lambda source files.

## Changes made in this branch

| Area | Change |
|---|---|
| Incident workflow | Replaced the older GitHub incident template with the selected Claude template structure: CollectEvidence, DiagnoseIncident, SafetyDecision, RecoverApplication and StartReliabilityWorkflow. |
| Collector deduplication | Only recent `Detected` incidents now suppress a new event. A `WorkflowStartFailed` item no longer blocks retrying workflow startup. |
| Regression tests | Updated collector tests for status-aware deduplication and added retry-after-start-failure coverage. |
| Documentation | Updated README, architecture explanation and incident lifecycle to describe the asynchronous reliability workflow and its limitations. |

## Validation status

| Check | Result |
|---|---|
| Review of ZIP contents and screen recording | Completed |
| Review of incident workflow JSON syntax | Pending local validation |
| Python compile and offline test suite on this branch | Not run |
| Step Functions ASL validation with deployment placeholders | Not run |
| Live AWS deployment and execution test | Not run |
| IAM permissions and deployed state machine comparison | Not verified |

## Important unresolved findings

1. **Failed service state:** the Diagnosis Engine still treats `failed` differently from `inactive`. Automatically recovering a failed service requires an explicit safety decision and testing of `systemctl reset-failed`; this branch does not enable it.
2. **Health-check timing:** the recovery check may run too soon after service start. A retrying health check should be implemented and tested against the actual service.
3. **Asynchronous reliability execution:** the incident workflow starts the reliability state machine but does not wait for completion and has no catch around that start operation. Reliability execution failures need monitoring or a revised workflow design.
4. **Concurrent duplicate events:** status-aware scan filtering does not make scan-then-put atomic. A deterministic key and conditional write are still needed.
5. **Outcome/status semantics:** workflow failures can still be reported as `RecoveryFailed`; status and timestamp fields need a separate design review.
6. **Workflow configuration:** the selected incident template is reconstructed from the visible deployed graph and repository code. It is not an AWS export and has not been deployed or tested live.
7. **IAM policy:** the Claude ZIP's Step Functions policy was not copied because its exact role usage and permissions have not been verified against the deployed state machines.

## Not supplied or verified

FastAPI source, CloudWatch Agent configuration, timer unit, live alarm settings, EventBridge rule configuration, deployed IAM policies, deployed V2 state machine definition, execution logs and complete AWS exports.

Do not deploy this branch to the live environment until the pending validation is complete.
