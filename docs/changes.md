# Changes from the original ZIP

**Unchanged:** all four Lambda functions, both state machine templates, the sample event, the service unit and the license.

**Fixed**
- `ec2/health-check.sh.example`: uses IMDSv2; region can be set with `AWS_REGION`.

**Added**
- Offline tests; diagrams with official AWS icons (PNG, SVG, Mermaid, generator script); banner and infographics.
- Example agent config, alarm script, EventBridge pattern, table definition, SNS notes, IAM policy and trust JSON, timer units, stand-in FastAPI app.
- Nine guides and reports, `CONTRIBUTING.md`, screenshot checklist.

**Rewritten:** `README.md`, `SECURITY.md`, `.gitignore`, `ec2/README.md`.

**Replaced**
- Old PNGs and `.mmd` files; `roottrace-aws-architecture.*` is now `roottrace-architecture.*`.
- `iam/permissions-checklist.md` → `iam/*.json` and `iam/README.md`. The old list allowed Step Functions to invoke four functions; only three are needed.
- `docs/testing-and-known-results.md` → `docs/testing-guide.md`.
