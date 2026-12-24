"""Offline tests: the real Lambda handlers run against mocked AWS clients. No AWS calls are made."""
import copy, importlib.util, os, pathlib, unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
INSTANCE = "i-0example"
os.environ.update(AWS_DEFAULT_REGION="ap-southeast-2", TARGET_INSTANCE_ID=INSTANCE,
                  STATE_MACHINE_ARN="arn:example", SNS_TOPIC_ARN="arn:example:topic")


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "lambda" / name / "lambda_function.py")
    module = importlib.util.module_from_spec(spec)
    with mock.patch("boto3.client"), mock.patch("boto3.resource"):
        spec.loader.exec_module(module)
    return module


def alarm(state="ALARM", instance=INSTANCE):
    return {"detail": {"alarmName": "a", "state": {"value": state}, "configuration": {"metrics": [
        {"metricStat": {"metric": {"dimensions": {"InstanceId": instance}}}}]}}}


def evidence(output="active\n", status="Success", **metrics):
    base = {"cpuPercent": 5, "diskUsedPercent": 30, "memoryUsedPercent": 30, "appHealth": 1}
    base.update(metrics)
    return {"IncidentId": "INC-1", "evidence": {"instanceId": INSTANCE, "metrics": base,
            "ssmEvidence": {"status": status, "output": output}}}


class Collector(unittest.TestCase):
    def setUp(self):
        self.m = load("collector")
        self.m.table = mock.Mock()
        self.m.stepfunctions = mock.Mock()
        self.m.table.scan.return_value = {"Items": []}
        self.m.stepfunctions.start_execution.return_value = {"executionArn": "x"}

    def test_ok_state_ignored(self):
        self.assertEqual(self.m.lambda_handler(alarm("OK"), None)["message"], "Event ignored")
        self.m.table.put_item.assert_not_called()

    def test_new_incident_starts_workflow(self):
        self.m.lambda_handler(alarm(), None)
        self.m.table.put_item.assert_called_once()
        self.m.stepfunctions.start_execution.assert_called_once()

    def test_duplicate_skipped(self):
        self.m.table.scan.return_value = {"Items": [{"IncidentId": "INC-old", "Status": "Detected"}]}
        self.assertEqual(self.m.lambda_handler(alarm(), None)["incidentId"], "INC-old")
        self.m.stepfunctions.start_execution.assert_not_called()

    def test_retry_after_workflow_start_failure_creates_new_incident(self):
        rows = []
        self.m.table.put_item.side_effect = lambda Item: rows.append(Item)
        def scan(**kw):
            return {"Items": [row for row in rows if row.get("Status") == "Detected"]}
        self.m.table.scan.side_effect = scan
        def update(**kw):
            for row in rows:
                if row["IncidentId"] == kw["Key"]["IncidentId"]:
                    row["Status"] = kw["ExpressionAttributeValues"][":status"]
        self.m.table.update_item.side_effect = update
        self.m.stepfunctions.start_execution.side_effect = [RuntimeError("throttled"), {"executionArn": "x"}]
        with self.assertRaises(RuntimeError):
            self.m.lambda_handler(alarm(), None)
        retry = self.m.lambda_handler(alarm(), None)
        self.assertEqual(retry["message"], "RootTrace incident saved successfully")
        self.assertEqual(self.m.stepfunctions.start_execution.call_count, 2)
        self.assertEqual(len(rows), 2)

    def test_resolved_incident_does_not_suppress_new_alarm(self):
        self.m.table.scan.return_value = {"Items": []}
        self.m.lambda_handler(alarm(), None)
        self.m.stepfunctions.start_execution.assert_called_once()


class Diagnosis(unittest.TestCase):
    def setUp(self):
        self.d = load("diagnosis-engine").lambda_handler

    def check(self, event, kind, confidence):
        r = self.d(event, None)
        self.assertEqual((r["incidentType"], r["confidence"]), (kind, confidence))

    def test_stopped_service(self):
        self.check(evidence("inactive\n", appHealth=0), "ApplicationFailure", "High")

    def test_thresholds(self):
        self.check(evidence(cpuPercent=80.1), "HighCPU", "High")
        self.check(evidence(cpuPercent=80), "Unknown", "Low")
        self.check(evidence(diskUsedPercent=80), "HighDisk", "High")
        self.check(evidence(memoryUsedPercent=80), "HighMemory", "High")

    def test_known_issue_failed_service_is_not_recoverable(self):
        self.check(evidence("failed\n", appHealth=0), "ApplicationFailure", "Medium")

    def test_unauthorized_instance(self):
        e = evidence()
        e["evidence"]["instanceId"] = "i-other"
        with self.assertRaises(ValueError):
            self.d(e, None)


class EvidenceAndRecovery(unittest.TestCase):
    def setUp(self):
        self.m = load("evidence-collector")
        for name in ("ssm", "table", "sns", "cloudwatch"):
            setattr(self.m, name, mock.Mock())
        self.m.ssm.exceptions.InvocationDoesNotExist = KeyError
        self.m.ssm.send_command.return_value = {"Command": {"CommandId": "c1"}}
        self.m.table.update_item.return_value = {"Attributes": {"Status": "Resolved", "ResolvedAt": "t"}}
        self.m.sns.publish.return_value = {"MessageId": "m"}
        self.event = {"action": "RecoverApplication", "instanceId": INSTANCE, "IncidentId": "INC-1"}
        patcher = mock.patch.object(self.m.time, "sleep")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_successful_recovery(self):
        self.m.ssm.get_command_invocation.return_value = {"Status": "Success"}
        r = self.m.lambda_handler(self.event, None)
        self.assertEqual((r["decision"], r["notificationStatus"]), ("RECOVERED", "Sent"))

    def test_failed_recovery_raises(self):
        self.m.ssm.get_command_invocation.return_value = {"Status": "Failed"}
        with self.assertRaises(RuntimeError):
            self.m.lambda_handler(self.event, None)
        self.m.table.update_item.assert_not_called()

    def test_recovery_timeout(self):
        self.m.ssm.get_command_invocation.return_value = {"Status": "InProgress"}
        with self.assertRaises(TimeoutError):
            self.m.lambda_handler(self.event, None)

    def test_unauthorized_instance_sends_no_command(self):
        with self.assertRaises(ValueError):
            self.m.lambda_handler(dict(self.event, instanceId="i-other"), None)
        self.m.ssm.send_command.assert_not_called()

    def test_metric_dimensions(self):
        self.m.cloudwatch.get_metric_statistics.return_value = {"Datapoints": []}
        self.m.ssm.get_command_invocation.return_value = {"Status": "Success"}
        out = self.m.lambda_handler({"InstanceId": INSTANCE}, None)
        self.assertIsNone(out["evidence"]["metrics"]["appHealth"])
        calls = self.m.cloudwatch.get_metric_statistics.call_args_list
        self.assertEqual([c.kwargs["MetricName"] for c in calls],
                         ["CPUUtilization", "disk_used_percent", "mem_used_percent", "AppHealth"])


class Reliability(unittest.TestCase):
    def setUp(self):
        self.m = load("reliability-handler")
        self.m.table, self.m.sns = mock.Mock(), mock.Mock()
        self.m.sns.publish.return_value = {"MessageId": "m"}

    def test_outcomes(self):
        for action in ("RecoveryFailed", "RecoveryNotRequired"):
            r = self.m.lambda_handler({"IncidentId": "INC-1", "action": action}, None)
            self.assertEqual((r["Status"], r["NotificationStatus"]), (action, "Sent"))

    def test_sns_failure_does_not_raise(self):
        self.m.sns.publish.side_effect = RuntimeError("x")
        r = self.m.lambda_handler({"IncidentId": "INC-1", "action": "RecoveryFailed"}, None)
        self.assertEqual(r["NotificationStatus"], "Failed")

    def test_bad_action(self):
        with self.assertRaises(ValueError):
            self.m.lambda_handler({"IncidentId": "INC-1", "action": "x"}, None)


if __name__ == "__main__":
    unittest.main()
