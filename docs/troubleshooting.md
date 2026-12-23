# Troubleshooting

| Symptom | Likely cause and check |
|---|---|
| Alarm fires, no incident | Rule name filter, target or Lambda permission; Collector logs |
| `Duplicate incident skipped` | An item for this alarm and instance is under 10 minutes old |
| `InstanceId not found` | Metric-math or composite alarm; use a single-metric alarm |
| `Task timed out after 3.00 seconds` | Raise the Lambda timeout |
| Disk or memory is `null` | Dimensions differ; run `list-metrics` |
| `Unauthorized instance` | `TARGET_INSTANCE_ID` differs from the alarm's instance |
| `InvalidInstanceId` from SSM | Agent not online or instance profile missing |
| `AppHealth` missing | `journalctl -u roottrace-health`; check the role and IMDS access |
| Service down but `Medium` confidence | `systemctl is-active` says `failed` or `activating`, not `inactive` |
| `RecoveryFailed` although app is up | Health check ran before startup finished, or the database update failed |
| No email | Subscription unconfirmed, or `SNS_TOPIC_ARN` unset |
| `WorkflowStartFailed` | State machine ARN or permission; the Lambda retry is deduplicated, so start it manually |
