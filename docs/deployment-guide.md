# Deployment guide

Complete the [setup guide](aws-setup-guide.md) first, in the same shell.

## Environment variables and timeouts

| Function | Variables | Timeout |
|---|---|---|
| Collector | `STATE_MACHINE_ARN`, `TABLE_NAME`, `DEDUPLICATION_WINDOW_MINUTES` | 30 s |
| Evidence-Collector | `TARGET_INSTANCE_ID`, `SNS_TOPIC_ARN`, `TABLE_NAME` | **120 s** |
| Diagnosis-Engine | `TARGET_INSTANCE_ID` | 30 s |
| Reliability-Handler | `SNS_TOPIC_ARN`, `TABLE_NAME` | 30 s |

Lambda's 3-second default is too short: the SSM polling alone can take 40 to 45 seconds. `AWS_REGION` is set by Lambda; do not set it yourself.

## 1. Lambda functions

```bash
export SF_ARN=arn:aws:states:$REGION:$ACCOUNT_ID:stateMachine:RootTrace-Incident-Workflow
mkdir -p build
deploy() { # name folder role timeout variables
  (cd lambda/$2 && zip -qj ../../build/$2.zip lambda_function.py)
  aws lambda create-function --function-name RootTrace-$1 --runtime python3.12 \
    --handler lambda_function.lambda_handler --zip-file fileb://build/$2.zip \
    --role arn:aws:iam::$ACCOUNT_ID:role/$3 --timeout $4 --environment "Variables={$5}"; }

deploy Diagnosis-Engine diagnosis-engine RootTrace-Diagnosis-Role 30 "TARGET_INSTANCE_ID=$INSTANCE_ID"
deploy Reliability-Handler reliability-handler RootTrace-Reliability-Role 30 "TABLE_NAME=RootTrace-Incidents,SNS_TOPIC_ARN=$TOPIC_ARN"
deploy Evidence-Collector evidence-collector RootTrace-Evidence-Role 120 "TARGET_INSTANCE_ID=$INSTANCE_ID,TABLE_NAME=RootTrace-Incidents,SNS_TOPIC_ARN=$TOPIC_ARN"
deploy Collector collector RootTrace-Collector-Role 30 "TABLE_NAME=RootTrace-Incidents,STATE_MACHINE_ARN=$SF_ARN,DEDUPLICATION_WINDOW_MINUTES=10"
```

If a role was just created and the call fails, wait a few seconds and retry.

## 2. State machines

```bash
base=arn:aws:lambda:$REGION:$ACCOUNT_ID:function:RootTrace
export EvidenceCollectorArn=$base-Evidence-Collector DiagnosisEngineArn=$base-Diagnosis-Engine ReliabilityHandlerArn=$base-Reliability-Handler
export ReliabilityStateMachineArn=arn:aws:states:$REGION:$ACCOUNT_ID:stateMachine:RootTrace-Reliability-Workflow
for n in incident reliability; do
  envsubst '$EvidenceCollectorArn $DiagnosisEngineArn $ReliabilityHandlerArn $ReliabilityStateMachineArn' \
    < step-functions/$n-workflow-template.asl.json > build/$n.json; done
ROLE=arn:aws:iam::$ACCOUNT_ID:role/RootTrace-StepFunctions-Role
aws stepfunctions create-state-machine --name RootTrace-Incident-Workflow --definition file://build/incident.json --role-arn $ROLE
aws stepfunctions create-state-machine --name RootTrace-Reliability-Workflow --definition file://build/reliability.json --role-arn $ROLE
```

## 3. EventBridge

```bash
RULE_ARN=$(aws events put-rule --name RootTrace-Alarm-Rule \
  --event-pattern file://eventbridge/alarm-state-change-pattern.json --query RuleArn --output text)
aws lambda add-permission --function-name RootTrace-Collector --statement-id eventbridge \
  --action lambda:InvokeFunction --principal events.amazonaws.com --source-arn $RULE_ARN
aws events put-targets --rule RootTrace-Alarm-Rule \
  --targets "Id=collector,Arn=$base-Collector"
```

## 4. Alarms

```bash
bash cloudwatch/create-alarms.sh
```

The alarm names must match the EventBridge pattern. If you use your own names, edit the pattern.
