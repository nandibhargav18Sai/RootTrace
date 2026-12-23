# Testing guide

## Offline

```bash
pip install boto3
python -m unittest discover -s tests -v
```

## Live (test account only)

Between runs of the same alarm, wait at least 10 minutes and let it return to `OK`.

| Scenario | How | Expected |
|---|---|---|
| Stopped service | `sudo systemctl stop roottrace-app` | Restarted, `Resolved`, email |
| High CPU | `timeout 900 sha1sum /dev/zero` once per vCPU | `HighCPU`, `RecoveryNotRequired` |
| High disk | `fallocate -l <size> /tmp/fill` to reach 80 % or more, then `rm /tmp/fill` | `HighDisk`, no change |
| High memory | a memory load tool such as `stress-ng`, to 80 % or more | `HighMemory`, no change |
| Wrong instance | Start the workflow with another `InstanceId` | Rejected, no SSM command; then `RecoveryFailed` for an existing incident ID |

On a root volume where `/tmp` is in memory, create the disk file under `/var/tmp`.

Lowering an alarm threshold tests only the alarm path. Diagnosis still uses a fixed 80 %, so the result will be `Unknown`.

Check results:

```bash
aws dynamodb scan --table-name RootTrace-Incidents
aws stepfunctions list-executions --state-machine-arn $SF_ARN
aws logs tail /aws/lambda/RootTrace-Evidence-Collector --since 15m
```

`events/cloudwatch-alarm-event.json` can be used to invoke the Collector directly after replacing the instance ID. It creates a real incident and can restart the service.

## Results reported by the author

Taken from the notes in the original ZIP. No logs or screenshots were supplied, so this review did not verify them.

| Scenario | Reported |
|---|---|
| High CPU | Triggered; `RecoveryNotRequired` |
| High disk, high memory | Triggered using temporary thresholds, later restored |
| Stopped service | Recovery and health check succeeded; email received |
| Unauthorized instance | Rejected |
| SSM evidence | Collected |
