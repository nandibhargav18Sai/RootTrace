# EC2 files

| File | Origin | Install as |
|---|---|---|
| `roottrace-app.service.example` | supplied | `/etc/systemd/system/roottrace-app.service` |
| `health-check.sh.example` | supplied, fixed for IMDSv2 | `/usr/local/bin/roottrace-health-check.sh` |
| `roottrace-health.service.example` | example added | `/etc/systemd/system/roottrace-health.service` |
| `roottrace-health.timer.example` | example added | `/etc/systemd/system/roottrace-health.timer` |
| `main.py.example` | example added | `/home/ec2-user/roottrace/main.py`, only if you have no app |

Adjust paths if yours differ. Steps are in the [deployment guide](../docs/deployment-guide.md).
