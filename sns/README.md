# Notifications

```bash
aws sns create-topic --name RootTrace-Alerts --region "$REGION"
aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol email \
  --notification-endpoint YOUR_EMAIL --region "$REGION"
```

Confirm the subscription from the email, or nothing is delivered.

| Subject | Sent by |
|---|---|
| `RootTrace: Incident Recovered` | Evidence Collector |
| `RootTrace: RecoveryNotRequired` | Reliability Handler |
| `RootTrace: RecoveryFailed` | Reliability Handler |

A publish error is logged and returned as `Failed`; it does not fail the Lambda.
