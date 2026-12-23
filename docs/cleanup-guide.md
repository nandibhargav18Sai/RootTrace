# Cleanup

Back up anything you want to keep first. Set the variables from the setup guide.

```bash
aws cloudwatch delete-alarms --alarm-names roottrace-cpu-alarm roottrace-disk-alarm roottrace-memory-alarm roottrace-app-health-alarm
aws events remove-targets --rule RootTrace-Alarm-Rule --ids collector
aws events delete-rule --name RootTrace-Alarm-Rule
for f in Collector Evidence-Collector Diagnosis-Engine Reliability-Handler; do
  aws lambda delete-function --function-name RootTrace-$f
  aws logs delete-log-group --log-group-name /aws/lambda/RootTrace-$f
done
for s in Incident Reliability; do
  aws stepfunctions delete-state-machine --state-machine-arn arn:aws:states:$REGION:$ACCOUNT_ID:stateMachine:RootTrace-$s-Workflow
done
aws dynamodb delete-table --table-name RootTrace-Incidents
aws sns delete-topic --topic-arn arn:aws:sns:$REGION:$ACCOUNT_ID:RootTrace-Alerts
for r in Collector Evidence Diagnosis Reliability StepFunctions; do
  aws iam delete-role-policy --role-name RootTrace-$r-Role --policy-name inline
  aws iam delete-role --role-name RootTrace-$r-Role
done
```

Then terminate the EC2 instance if it exists only for this project, check for leftover EBS volumes and Elastic IPs, and remove the role:

```bash
aws iam remove-role-from-instance-profile --instance-profile-name RootTrace-EC2-Role --role-name RootTrace-EC2-Role
aws iam delete-instance-profile --instance-profile-name RootTrace-EC2-Role
for p in AmazonSSMManagedInstanceCore CloudWatchAgentServerPolicy; do
  aws iam detach-role-policy --role-name RootTrace-EC2-Role --policy-arn arn:aws:iam::aws:policy/$p; done
aws iam delete-role --role-name RootTrace-EC2-Role
```

Custom metrics cannot be deleted; they expire on their own.
