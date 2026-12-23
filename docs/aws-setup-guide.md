# AWS setup guide

Run these from a machine or CloudShell with AWS CLI v2, at the repository root.

## Variables

```bash
export REGION=ap-southeast-2
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export INSTANCE_ID=i-REPLACE_ME
export AWS_DEFAULT_REGION=$REGION
```

## 1. Table and topic

```bash
aws dynamodb create-table --cli-input-json file://dynamodb/table-definition.json
export TOPIC_ARN=$(aws sns create-topic --name RootTrace-Alerts --query TopicArn --output text)
aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol email --notification-endpoint YOUR_EMAIL
```

Confirm the email subscription.

## 2. IAM roles

```bash
mkdir -p build
for f in iam/*-policy.json; do envsubst '$REGION $ACCOUNT_ID $INSTANCE_ID' < $f > build/$(basename $f); done

mk() { aws iam create-role --role-name $1 --assume-role-policy-document file://iam/$2 >/dev/null
       aws iam put-role-policy --role-name $1 --policy-name inline --policy-document file://build/$3; }
mk RootTrace-Collector-Role     trust-lambda.json collector-policy.json
mk RootTrace-Evidence-Role      trust-lambda.json evidence-collector-policy.json
mk RootTrace-Diagnosis-Role     trust-lambda.json diagnosis-engine-policy.json
mk RootTrace-Reliability-Role   trust-lambda.json reliability-handler-policy.json
mk RootTrace-StepFunctions-Role trust-states.json step-functions-policy.json

aws iam create-role --role-name RootTrace-EC2-Role --assume-role-policy-document file://iam/trust-ec2.json
for p in AmazonSSMManagedInstanceCore CloudWatchAgentServerPolicy; do
  aws iam attach-role-policy --role-name RootTrace-EC2-Role --policy-arn arn:aws:iam::aws:policy/$p; done
aws iam create-instance-profile --instance-profile-name RootTrace-EC2-Role
aws iam add-role-to-instance-profile --instance-profile-name RootTrace-EC2-Role --role-name RootTrace-EC2-Role
aws ec2 associate-iam-instance-profile --instance-id $INSTANCE_ID --iam-instance-profile Name=RootTrace-EC2-Role
```

## 3. EC2 application

Copy `ec2/` to the instance, then on the instance:

```bash
sudo dnf install -y python3-pip amazon-cloudwatch-agent
mkdir -p ~/roottrace && cp ec2/main.py.example ~/roottrace/main.py   # skip if you have your own app
python3 -m venv ~/roottrace/venv && ~/roottrace/venv/bin/pip install fastapi uvicorn
sudo cp ec2/roottrace-app.service.example /etc/systemd/system/roottrace-app.service
sudo install -m 755 ec2/health-check.sh.example /usr/local/bin/roottrace-health-check.sh
sudo cp ec2/roottrace-health.service.example /etc/systemd/system/roottrace-health.service
sudo cp ec2/roottrace-health.timer.example /etc/systemd/system/roottrace-health.timer
sudo systemctl daemon-reload
sudo systemctl enable --now roottrace-app roottrace-health.timer
curl -fsS http://127.0.0.1:8000/health
```

The workflow only needs port 8000 locally. Do not open it to the internet. If your region differs, set `AWS_REGION` in the health service.

## 4. CloudWatch Agent

```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -s \
  -c file:$PWD/cloudwatch/amazon-cloudwatch-agent.json
```

After a few minutes, check the published dimensions:

```bash
aws cloudwatch list-metrics --namespace RootTrace/EC2
```

They must match exactly. The code expects disk `InstanceId, device=nvme0n1p1, fstype=xfs, path=/` and memory `InstanceId` only. If your device or filesystem differ, edit both `lambda/evidence-collector/lambda_function.py` and `cloudwatch/create-alarms.sh`.

## 5. Check SSM

```bash
aws ssm describe-instance-information --query "InstanceInformationList[].[InstanceId,PingStatus]"
```

The instance must be `Online`. It needs outbound access to the SSM and CloudWatch endpoints.
