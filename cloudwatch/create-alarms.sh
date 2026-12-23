#!/bin/bash
# EXAMPLE alarms. Periods and evaluation counts are suggestions, not the original settings.
# Usage: REGION=ap-southeast-2 INSTANCE_ID=i-xxxx ./create-alarms.sh
set -euo pipefail
: "${REGION:?}" "${INSTANCE_ID:?}"
D="Name=InstanceId,Value=${INSTANCE_ID}"
alarm() { aws cloudwatch put-metric-alarm --region "$REGION" --evaluation-periods 1 "$@"; }

alarm --alarm-name roottrace-cpu-alarm --namespace AWS/EC2 --metric-name CPUUtilization --dimensions "$D" \
  --statistic Average --period 300 --threshold 80 --comparison-operator GreaterThanThreshold

# device and fstype must match your instance (check with list-metrics) AND the Evidence Collector code.
alarm --alarm-name roottrace-disk-alarm --namespace RootTrace/EC2 --metric-name disk_used_percent \
  --dimensions "$D" Name=device,Value=nvme0n1p1 Name=fstype,Value=xfs Name=path,Value=/ \
  --statistic Average --period 300 --threshold 80 --comparison-operator GreaterThanOrEqualToThreshold

alarm --alarm-name roottrace-memory-alarm --namespace RootTrace/EC2 --metric-name mem_used_percent --dimensions "$D" \
  --statistic Average --period 300 --threshold 80 --comparison-operator GreaterThanOrEqualToThreshold

alarm --alarm-name roottrace-app-health-alarm --namespace RootTrace/AppHealth --metric-name AppHealth --dimensions "$D" \
  --statistic Minimum --period 60 --threshold 1 --comparison-operator LessThanThreshold --treat-missing-data breaching
