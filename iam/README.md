# IAM

Templates derived from the API calls in the code. They have not been applied to a live account by this review.

| Role | Trust | Policy |
|---|---|---|
| RootTrace-Collector-Role | `trust-lambda.json` | `collector-policy.json` |
| RootTrace-Evidence-Role | `trust-lambda.json` | `evidence-collector-policy.json` |
| RootTrace-Diagnosis-Role | `trust-lambda.json` | `diagnosis-engine-policy.json` |
| RootTrace-Reliability-Role | `trust-lambda.json` | `reliability-handler-policy.json` |
| RootTrace-StepFunctions-Role | `trust-states.json` | `step-functions-policy.json` |
| RootTrace-EC2-Role | `trust-ec2.json` | AWS managed `AmazonSSMManagedInstanceCore` and `CloudWatchAgentServerPolicy` |

Replace `${REGION}`, `${ACCOUNT_ID}` and `${INSTANCE_ID}` before use. `AWS-RunShellScript` allows arbitrary root commands, so treat permission to update or invoke the Evidence Collector as administrative access to the instance.
