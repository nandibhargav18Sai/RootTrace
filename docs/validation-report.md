# Validation report (23 December 2026)

## Checks run

| Check | Result |
|---|---|
| Python compile, 4 functions | Pass |
| Offline tests (mocked AWS) | 16 pass, including 2 that reproduce defects |
| `asl-validator`, 2 state machines (placeholders filled) | Pass |
| JSON parse and shell syntax of new config | Pass |
| Payload paths, table key, env variable names | Consistent on review |
| Default region | `ap-southeast-2` throughout |
| Secret and identifier pattern scan of the original files | No matches |
| Live AWS deployment, IAM policies, new commands | **Not tested** |

## Findings

Lambda code and state machines were not changed. Proposed fixes need your decision and a live test.

| # | Severity | Problem and impact | Proposed correction |
|---|---|---|---|
| 1 | High | If `StartExecution` fails, the retry is treated as a duplicate. The incident is never processed and nobody is emailed. (Reproduced.) | Exclude `WorkflowStartFailed` from the duplicate search |
| 2 | High | Duplicate search ignores status. A second real failure within 10 minutes is dropped, and the alarm may not fire again while it stays in `ALARM`. | Only treat `Detected` items as duplicates |
| 3 | High | A `failed` service is not `inactive`, so a crashed service gets `Medium` and no restart. (Reproduced.) | Also accept `failed`, after deciding that is safe; the start may need `systemctl reset-failed` |
| 4 | Medium | Health check runs 2 s after start; a slow app is reported `RecoveryFailed`. | `curl --retry 5 --retry-delay 2 --retry-connrefused` |
| 5 | Medium | Finalize states in the incident workflow have no retry or catch, so an outcome can be lost. | Add the reliability workflow's `Retry` block to them |
| 6 | Medium | Scan-then-put is not atomic; simultaneous events can create two incidents. | Conditional write on a deterministic key |
| 7 | Medium | Original health script used IMDSv1, which default Amazon Linux 2023 refuses. | **Fixed** in the example script |
| 8 | Low | CPU rule uses `> 80`, disk and memory `>= 80`; thresholds are hard-coded. | Make configurable and align with alarms |
| 9 | Low | Workflow errors are all labelled `RecoveryFailed`; `ResolvedAt` is set on unresolved items. | Add `WorkflowFailed`; rename to `FinalizedAt` |
| 10 | Low | Disk dimensions are hard-coded. | Environment variables |
| 11 | Low | Result nests as `$.recovery.recovery`. Harmless. | Change the `ResultSelector` key |

Fix for finding 1, in `find_recent_incident`:

```python
& Attr("Status").ne("WorkflowStartFailed")
```

For finding 2, use `& Attr("Status").eq("Detected")` instead. Consider items stuck in `Detected` as well.

## Not supplied
FastAPI source, CloudWatch Agent config, timer unit, alarm settings, EventBridge rule, deployed IAM policies, any "V2" state machine, logs and screenshots.
