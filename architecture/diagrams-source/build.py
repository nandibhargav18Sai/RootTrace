#!/usr/bin/env python3
"""Regenerates every RootTrace diagram and visual (SVG + PNG).

    npm install aws-icons            # official AWS Architecture Icons, packaged
    pip install cairosvg
    AWS_ICONS=node_modules/aws-icons/icons python architecture/diagrams-source/build.py
"""
import os, pathlib, re
from xml.sax.saxutils import escape
import cairosvg

ROOT = pathlib.Path(__file__).resolve().parents[2]
ICONS = pathlib.Path(os.environ.get("AWS_ICONS", "node_modules/aws-icons/icons"))
INK, MUTED, LINE, GREEN, ORANGE, RED = "#16202E", "#5A6677", "#475569", "#1B7F4B", "#C4620A", "#C0262D"
FONT = "Liberation Sans, Arial, Helvetica, sans-serif"
ICON = {"ec2": "AmazonEC2", "cw": "AmazonCloudWatch", "eb": "AmazonEventBridge", "fn": "AWSLambda",
        "sfn": "AWSStepFunctions", "ssm": "AWSSystemsManager", "db": "AmazonDynamoDB",
        "sns": "AmazonSimpleNotificationService", "iam": "AWSIdentityandAccessManagement"}


class Canvas:
    def __init__(self, w, h, title="", subtitle="", bg="#FFFFFF"):
        self.w, self.h = w, h
        self.o = [f'<rect width="{w}" height="{h}" fill="{bg}"/>']
        if title:
            self.text(40, 52, title, 30, bold=True, anchor="start")
            self.text(40, 82, subtitle, 16, MUTED, anchor="start")

    def text(self, x, y, s, size=15, color=INK, bold=False, anchor="middle"):
        self.o.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" fill="{color}" '
                      f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(s)}</text>')

    def box(self, x, y, w, h, fill="#F8FAFC", stroke="#CBD5E1", dash=False, label="", color=INK, r=14):
        d = ' stroke-dasharray="7 5"' if dash else ""
        self.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"{d}/>')
        if label:
            self.text(x + 16, y + 26, label, 15, color, True, "start")

    def icon(self, key, x, y, size=64):
        name = ICON[key]
        src = (ICONS / "architecture-service" / f"{name}.svg").read_text()
        vb = re.search(r'viewBox="([^"]+)"', src).group(1)
        inner = re.search(r"<svg[^>]*>(.*)</svg>", src, re.S).group(1)
        self.o.append(f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{vb}">{inner}</svg>')

    def node(self, key, cx, cy, title, *sub, size=64):
        """Icon centred on (cx, cy) with labels underneath."""
        self.icon(key, cx - size / 2, cy - size / 2, size)
        y = cy + size / 2 + 20
        self.text(cx, y, title, 15, bold=True)
        for line in sub:
            y += 18
            self.text(cx, y, line, 13, MUTED)

    def card(self, x, y, w, h, title, lines=(), color="#334155", fill="#FFFFFF", key=None):
        self.box(x, y, w, h, fill, color)
        cx = x + w / 2
        top = y + 28
        if key:
            self.icon(key, cx - 24, y + 14, 48)
            top = y + 86
        self.text(cx, top, title, 15, color, True)
        for i, line in enumerate(lines):
            self.text(cx, top + 22 + i * 19, line, 13, MUTED)

    def diamond(self, cx, cy, rx, ry, *lines):
        self.o.append(f'<polygon points="{cx},{cy-ry} {cx+rx},{cy} {cx},{cy+ry} {cx-rx},{cy}" fill="#FDF2F8" stroke="#B0084D" stroke-width="1.8"/>')
        for i, line in enumerate(lines):
            self.text(cx, cy + 5 + (i - (len(lines) - 1) / 2) * 17, line, 13, bold=True)

    def arrow(self, pts, color=LINE, dash=False, label="", at=None, anchor="middle"):
        path = "M" + " L".join(f"{x},{y}" for x, y in pts)
        d = ' stroke-dasharray="7 5"' if dash else ""
        self.o.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"{d}/>')
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        bx, by = x2 - ux * 11, y2 - uy * 11
        self.o.append(f'<polygon points="{x2},{y2} {bx-uy*6},{by+ux*6} {bx+uy*6},{by-ux*6}" fill="{color}"/>')
        if label:
            x, y = at
            width = len(label) * 6.4 + 12
            left = {"middle": x - width / 2, "start": x - 6, "end": x - width + 6}[anchor]
            self.o.append(f'<rect x="{left}" y="{y-13}" width="{width}" height="18" rx="4" fill="#FFFFFF" opacity="0.94"/>')
            self.text(x, y, label, 12, color, True, anchor)

    def save(self, folder, name, scale=2):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}">' + "".join(self.o) + "</svg>")
        base = ROOT / folder / name
        base.with_suffix(".svg").write_text(svg)
        cairosvg.svg2png(bytestring=svg.encode(), write_to=str(base.with_suffix(".png")), scale=scale)


def architecture():
    c = Canvas(1780, 1250, "RootTrace — AWS Architecture",
               "Detection (top) → orchestration in Step Functions (bottom left) → record and notify (right)")
    c.box(60, 115, 300, 205, "#FFF7ED", "#ED7100", label="Monitored workload", color="#B45309")
    c.node("ec2", 210, 222, "Amazon EC2", "roottrace-app (FastAPI :8000)", "health-check timer + CW Agent")
    c.box(440, 115, 480, 250, "#FDF2F8", "#E7157B", label="Observability", color="#B0084D")
    c.node("cw", 560, 222, "CloudWatch Metrics", "AWS/EC2", "RootTrace/EC2", "RootTrace/AppHealth")
    c.node("cw", 810, 222, "CloudWatch Alarms", "CPU · disk · memory", "application health")
    c.node("eb", 1060, 222, "EventBridge", "alarm state change rule")
    c.node("fn", 1320, 222, "Collector Lambda", "filter · deduplicate", "create incident")
    c.arrow([(245, 222), (525, 222)], label="metrics", at=(350, 216))
    c.arrow([(595, 222), (774, 222)])
    c.arrow([(846, 222), (1024, 222)], label="event", at=(960, 216))
    c.arrow([(1096, 222), (1284, 222)], label="invoke", at=(1190, 216))

    c.box(40, 540, 1330, 525, "#FCF7FB", "#E7157B")
    c.icon("sfn", 455, 556, 40)
    c.text(507, 582, "AWS Step Functions — incident workflow", 17, "#B0084D", True, "start")
    c.node("ssm", 210, 420, "Systems Manager", "Run Command")
    c.node("fn", 220, 690, "CollectEvidence", "Evidence Collector Lambda")
    c.node("fn", 540, 690, "DiagnoseIncident", "Diagnosis Engine Lambda")
    c.diamond(820, 690, 105, 62, "ApplicationFailure", "+ High + SSM OK?")
    c.node("fn", 1120, 690, "RecoverApplication", "Evidence Collector Lambda")
    c.node("fn", 1120, 950, "Finalize (NoRecovery / Failure)", "Reliability Handler Lambda")
    c.node("db", 1660, 690, "DynamoDB", "RootTrace-Incidents")
    c.node("sns", 1660, 950, "Amazon SNS", "incident topic")
    c.box(1590, 1085, 140, 52, "#FFFFFF")
    c.text(1660, 1117, "Email inbox", 15, bold=True)
    c.arrow([(1660, 1030), (1660, 1085)])

    c.arrow([(1320, 312), (1320, 540)], label="StartExecution", at=(1320, 435))
    c.arrow([(195, 388), (195, 325)], label="runs on instance", at=(195, 362))
    c.arrow([(195, 658), (195, 500)], label="SendCommand", at=(195, 522))
    c.arrow([(250, 675), (400, 675), (400, 244), (525, 244)], label="GetMetricStatistics", at=(400, 500))
    c.arrow([(1120, 658), (1120, 420), (246, 420)], GREEN, label="SSM: start service + check /health", at=(760, 414))
    c.arrow([(310, 690), (450, 690)])
    c.arrow([(630, 690), (715, 690)])
    c.arrow([(925, 690), (1084, 690)], GREEN, label="yes", at=(975, 683))
    c.arrow([(820, 752), (820, 950), (1084, 950)], ORANGE, label="no → RecoveryNotRequired", at=(820, 885))
    for x in (220, 540):
        c.arrow([(x, 772), (x, 830), (1105, 830), (1105, 915)], RED, True)
    c.arrow([(1135, 772), (1135, 915)], RED, True, "Catch → RecoveryFailed", (1145, 800), "start")

    c.arrow([(1356, 222), (1690, 222), (1690, 655)], label="Scan · PutItem · UpdateItem", at=(1570, 216))
    c.arrow([(1156, 690), (1624, 690)], GREEN, label="Resolved", at=(1330, 683))
    c.arrow([(1156, 705), (1440, 705), (1440, 925), (1624, 925)], GREEN, label="recovery email", at=(1440, 800))
    c.arrow([(1156, 940), (1540, 940), (1540, 710), (1624, 710)], ORANGE, label="outcome", at=(1540, 850))
    c.arrow([(1156, 968), (1624, 968)], ORANGE, label="outcome notice", at=(1360, 961))

    c.box(40, 1090, 660, 105, "#FFFFFF", "#94A3B8", True)
    c.icon("sfn", 60, 1118, 48)
    c.arrow([(118, 1142), (170, 1142)])
    c.icon("fn", 180, 1118, 48)
    c.text(248, 1133, "Separate reliability state machine", 15, bold=True, anchor="start")
    c.text(248, 1154, "Retries the Reliability Handler. Not started by the", 13, MUTED, anchor="start")
    c.text(248, 1172, "incident workflow or by any Lambda in this repo.", 13, MUTED, anchor="start")
    c.text(40, 1225, "Solid = normal path · Green = recovery · Orange = no recovery · Red dashed = task error · IAM roles and CloudWatch Logs omitted for clarity", 13, MUTED, anchor="start")
    c.save("architecture", "roottrace-architecture")


def incident():
    c = Canvas(1600, 960, "Incident detection and diagnosis", "From abnormal signal to recovery decision")
    steps = [("ec2", "1  Abnormal condition", ["High CPU, disk, memory", "or /health failing"]),
             ("cw", "2  Alarm → ALARM", ["Threshold breached", "(you configure periods)"]),
             ("eb", "3  Event delivered", ["Alarm state change", "targets Collector"]),
             ("fn", "4  Validate, deduplicate", ["ALARM + InstanceId", "10-minute window"]),
             ("sfn", "5  Workflow starts", ["Input: the incident", "record"]),
             ("ssm", "6  Gather evidence", ["4 CloudWatch metrics", "service, df, free via SSM"]),
             ("fn", "7  Diagnose", ["Ordered rules", "first match wins"]),
             ("sfn", "8  Recovery decision", ["ApplicationFailure, High", "and SSM Success"])]
    pos = [(60 + i * 390, 120) for i in range(4)] + [(1230 - i * 390, 350) for i in range(4)]
    for (key, title, lines), (x, y) in zip(steps, pos):
        c.card(x, y, 310, 160, title, lines, key=key)
    for i in range(3):
        c.arrow([(370 + i * 390, 200), (450 + i * 390, 200)])
        c.arrow([(1230 - i * 390, 430), (1150 - i * 390, 430)])
    c.arrow([(1385, 280), (1385, 350)])
    c.box(60, 560, 1480, 370, label="Diagnosis rules, evaluated in this order")
    rows = [("Order", "Condition", "Type / confidence", "Automatic action"),
            ("1", "AppHealth < 1 AND SSM Success AND service 'inactive'", "ApplicationFailure / High", "Restart service"),
            ("2", "CPU > 80 %", "HighCPU / High", "None"),
            ("3", "Root disk ≥ 80 %", "HighDisk / High", "None"),
            ("4", "Memory ≥ 80 %", "HighMemory / High", "None"),
            ("5", "AppHealth < 1 (not confirmed by SSM)", "ApplicationFailure / Medium", "None"),
            ("6", "Anything else", "Unknown / Low", "None")]
    for i, row in enumerate(rows):
        y = 620 + i * 44
        for x, cell in zip((90, 180, 830, 1260), row):
            c.text(x, y, cell, 15, GREEN if cell == "Restart service" else INK, i == 0 or cell == "Restart service", "start")
        c.o.append(f'<path d="M80,{y+15} H1520" stroke="#E2E8F0"/>')
    c.save("architecture", "incident-workflow")


def recovery():
    c = Canvas(1600, 1000, "Automated recovery workflow", "Only a confirmed, stopped application service is restarted")
    top = [(60, "fn", "Failure detected", ["AppHealth < 1 and", "service inactive"]),
           (460, "sfn", "Confidence check", ["ApplicationFailure", "High + SSM Success"]),
           (860, "fn", "Instance validation", ["must equal", "TARGET_INSTANCE_ID"]),
           (1260, "ssm", "Run Command", ["AWS-RunShellScript", "on the target only"])]
    bottom = [(1260, "ec2", "Restart service", ["systemctl start", "roottrace-app"]),
              (860, "ec2", "Verify health", ["is-active and", "curl /health"]),
              (460, "db", "Status: Resolved", ["cause, action,", "command ID, time"]),
              (60, "sns", "Recovery notification", ["email via SNS topic"])]
    for x, key, t, l in top:
        c.card(x, 120, 280, 160, t, l, GREEN, key=key)
    for x, key, t, l in bottom:
        c.card(x, 350, 280, 160, t, l, GREEN, key=key)
    for i in range(3):
        c.arrow([(340 + i * 400, 200), (460 + i * 400, 200)], GREEN)
        c.arrow([(1260 - i * 400, 430), (1140 - i * 400, 430)], GREEN)
    c.arrow([(1400, 280), (1400, 350)], GREEN)

    c.box(60, 610, 680, 340, "#FFF7ED", ORANGE, label="Recovery not required", color=ORANGE)
    c.text(90, 678, "Taken when the Choice state does not match, including:", 15, anchor="start")
    for i, s in enumerate(["High CPU — diagnosed, NOT fixed", "High disk — diagnosed, NOT fixed",
                           "High memory — diagnosed, NOT fixed", "App failure with Medium confidence", "Unknown / Low"]):
        c.text(105, 708 + i * 25, "•  " + s, 15, anchor="start")
    c.text(90, 860, "Reliability Handler → DynamoDB: RecoveryNotRequired → SNS", 15, ORANGE, True, "start")
    c.box(860, 610, 680, 340, "#FEF2F2", RED, label="Recovery failed", color=RED)
    c.text(890, 678, "Any error raised by the recovery task:", 15, anchor="start")
    for i, s in enumerate(["Instance ID rejected (no command is sent)", "SSM command failed, cancelled or timed out",
                           "systemd or /health verification failed", "Polling limit reached (15 × 3 s)",
                           "DynamoDB update failed, even after a good restart"]):
        c.text(905, 708 + i * 25, "•  " + s, 15, anchor="start")
    c.text(890, 860, "Catch → Reliability Handler → DynamoDB: RecoveryFailed → SNS", 15, RED, True, "start")
    c.arrow([(480, 280), (480, 315), (400, 315), (400, 610)], ORANGE, label="no match", at=(400, 575))
    c.arrow([(1200, 200), (1200, 610)], RED, True, "error", (1200, 575))
    c.arrow([(1400, 510), (1400, 610)], RED, True)
    c.save("architecture", "recovery-workflow")


def reliability():
    c = Canvas(1600, 780, "Reliability and retry workflow",
               "reliability-workflow-template.asl.json — a standalone state machine; you start it with your own input")
    c.card(60, 250, 230, 120, "Execution input", ["IncidentId + action"])
    c.card(420, 225, 280, 170, "HandleIncident", ["Reliability Handler", "Payload = whole input"], "#B45309", key="fn")
    c.card(900, 250, 280, 120, "Handler succeeds", ["DynamoDB update", "then SNS publish"], GREEN)
    c.card(1350, 265, 190, 90, "End", ["SUCCEEDED"], GREEN)
    c.arrow([(290, 310), (420, 310)])
    c.arrow([(700, 310), (900, 310)], GREEN, label="success", at=(800, 302))
    c.arrow([(1180, 310), (1350, 310)], GREEN)
    c.box(300, 470, 700, 250, "#FFF7ED", ORANGE, label="Retry: up to 3 retries (4 attempts), back-off rate 2.0", color=ORANGE)
    for i, (label, wait) in enumerate([("Retry 1", "wait 2 s"), ("Retry 2", "wait 4 s"), ("Retry 3", "wait 8 s")]):
        c.card(330 + i * 220, 520, 200, 80, label, [wait], ORANGE)
    for i, e in enumerate(["Lambda.ServiceException · Lambda.AWSLambdaException", "Lambda.SdkClientException · Lambda.TooManyRequestsException"]):
        c.text(650, 645 + i * 24, e, 14)
    c.arrow([(520, 395), (520, 470)], ORANGE, label="transient error", at=(520, 437))
    c.arrow([(620, 470), (620, 395)], ORANGE, label="try again", at=(620, 437))
    c.card(1120, 540, 420, 130, "Execution FAILED", ["No Catch state: check execution history.", "Record and email may not have been written."], RED, "#FEF2F2")
    c.arrow([(1000, 605), (1120, 605)], RED, label="exhausted", at=(1060, 597))
    c.arrow([(700, 355), (800, 355), (800, 430), (1330, 430), (1330, 540)], RED, True, "any other error: fails at once", (1065, 422))
    c.save("architecture", "reliability-workflow")


def banner():
    c = Canvas(1600, 420, bg="#0F1B2D")
    c.text(70, 150, "RootTrace", 82, "#FFFFFF", True, "start")
    c.text(74, 205, "AWS Incident Root-Cause Correlation Engine", 29, "#FF9900", True, "start")
    c.text(74, 255, "Detect  →  Collect evidence  →  Diagnose  →  Recover safely  →  Notify", 21, "#CBD5E1", anchor="start")
    for i, key in enumerate(["ec2", "cw", "eb", "fn", "sfn", "ssm", "db", "sns"]):
        c.icon(key, 74 + i * 92, 300, 66)
    for i, r in enumerate((170, 125, 80)):
        c.o.append(f'<circle cx="1350" cy="200" r="{r}" fill="none" stroke="#FF9900" stroke-opacity="{.18+i*.2}" stroke-width="2"/>')
    c.o.append('<path d="M1185,200 H1280 L1305,140 L1345,265 L1380,170 L1400,200 H1515" fill="none" stroke="#34D399" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"/>')
    c.save("visuals", "banner", 1)


def overview():
    c = Canvas(1600, 390, "RootTrace at a glance", "Five stages from symptom to recorded outcome")
    for i, (key, t, l) in enumerate([("cw", "Detect", ["CloudWatch alarms", "and EventBridge"]),
            ("ssm", "Investigate", ["Metrics plus live", "instance state"]),
            ("fn", "Diagnose", ["Deterministic,", "explainable rules"]),
            ("ec2", "Act", ["Restart one service,", "only when confirmed"]),
            ("db", "Record", ["DynamoDB history", "and SNS email"])]):
        c.card(40 + i * 312, 130, 270, 190, f"{i+1}. {t}", l, key=key)
        if i < 4:
            c.arrow([(310 + i * 312, 225), (352 + i * 312, 225)])
    c.save("visuals", "project-overview")


def monitoring():
    c = Canvas(1600, 600, "Monitoring and observability", "Four signals the Evidence Collector reads (15-minute look-back, 5-minute average, latest point)")
    for i, (t, src, ns, metric, dims, rule) in enumerate([
            ("CPU", "EC2 built-in", "AWS/EC2", "CPUUtilization", "InstanceId", "> 80 %"),
            ("Disk", "CloudWatch Agent", "RootTrace/EC2", "disk_used_percent", "InstanceId, device, fstype, path", "≥ 80 %"),
            ("Memory", "CloudWatch Agent", "RootTrace/EC2", "mem_used_percent", "InstanceId", "≥ 80 %"),
            ("App health", "Health-check timer", "RootTrace/AppHealth", "AppHealth", "InstanceId", "< 1")]):
        x = 40 + i * 390
        c.box(x, 120, 350, 440)
        c.icon("cw", x + 143, 145, 64)
        c.text(x + 175, 248, t, 24, bold=True)
        for j, (k, v) in enumerate([("Source", src), ("Namespace", ns), ("Metric", metric), ("Dimensions", dims), ("Diagnosis rule", rule)]):
            c.text(x + 175, 290 + j * 54, k.upper(), 12, MUTED, True)
            c.text(x + 175, 312 + j * 54, v, 16)
    c.save("visuals", "monitoring-observability")


def features():
    c = Canvas(1600, 620, "Project features", "What the code in this repository actually does")
    items = [("eb", "Event-driven intake", ["Alarm state changes", "trigger the pipeline"]),
             ("db", "Duplicate suppression", ["Same alarm + instance", "within 10 minutes"]),
             ("ssm", "Agent-based evidence", ["No SSH needed:", "service, disk, memory"]),
             ("fn", "Explainable diagnosis", ["Type, cause, reason,", "confidence, next step"]),
             ("iam", "Guarded recovery", ["Instance allow-check in", "two Lambda functions"]),
             ("ec2", "Verified restart", ["systemd state and", "HTTP /health check"]),
             ("sfn", "Failure routing", ["Task errors are caught", "and recorded"]),
             ("sns", "Email outcomes", ["Resolved, failed or", "not required"])]
    for i, (key, t, l) in enumerate(items):
        c.card(40 + (i % 4) * 390, 130 + (i // 4) * 240, 350, 200, t, l, key=key)
    c.save("visuals", "features")


def stack():
    c = Canvas(1600, 190)
    for i, (key, name) in enumerate([("ec2", "EC2"), ("cw", "CloudWatch"), ("eb", "EventBridge"), ("fn", "Lambda"),
            ("sfn", "Step Functions"), ("ssm", "Systems Manager"), ("db", "DynamoDB"), ("sns", "SNS"), ("iam", "IAM")]):
        c.node(key, 100 + i * 175, 70, name)
    c.save("visuals", "technology-stack", 1)


if __name__ == "__main__":
    for make in (architecture, incident, recovery, reliability, banner, overview, monitoring, features, stack):
        make()
