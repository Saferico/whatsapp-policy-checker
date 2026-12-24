"""1.6: the suppression list, alerts to Slack or Discord, and /metrics."""

from __future__ import annotations

import io
import json
import os
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from wapc import cli, optouts, receiver

ROOT = Path(__file__).resolve().parent.parent
OPTOUT_LOG = ROOT / "samples" / "optout-webhooks.jsonl"
HEALTH_LOG = ROOT / "samples" / "health-webhooks.jsonl"


class OptOutTests(unittest.TestCase):
    def test_three_sources_and_resume(self):
        records = optouts.collect(OPTOUT_LOG.read_text(encoding="utf-8"))
        current = {r.number: r for r in optouts.suppression(records)}
        self.assertEqual(sorted(current), ["+12025550111", "+12025550112", "+12025550114"])
        self.assertEqual(current["+12025550111"].scope, "all")
        self.assertEqual(current["+12025550112"].scope, "marketing")
        self.assertIn("131050", current["+12025550114"].source)
        resumed = [r for r in records if r.number == "+12025550113"]
        self.assertEqual(len(resumed), 1)
        self.assertIsNotNone(resumed[0].resumed)

    def test_stop_beats_marketing_for_the_same_number(self):
        text = OPTOUT_LOG.read_text(encoding="utf-8").replace("+12025550112", "+12025550111")
        current = optouts.suppression(optouts.collect(text))
        self.assertEqual([(r.number, r.scope) for r in current if r.number == "+12025550111"], [("+12025550111", "all")])

    def test_csv_and_cli(self):
        sheet = optouts.to_csv(optouts.suppression(optouts.collect(OPTOUT_LOG.read_text(encoding="utf-8"))))
        self.assertTrue(sheet.startswith("number,scope,since,source,resumed\n"))
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli.main(["optouts", str(OPTOUT_LOG), "--json"]), 0)
        data = json.loads(out.getvalue())
        self.assertEqual(len(data["suppress"]), 3)
        self.assertEqual(len(data["history"]), 4)
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "suppress.csv"
            with redirect_stdout(io.StringIO()), mock.patch("sys.stderr", io.StringIO()):
                self.assertEqual(cli.main(["optouts", str(OPTOUT_LOG), "-o", str(target)]), 0)
            self.assertEqual(target.read_text().count("\n"), 4)

    def test_nothing_to_read(self):
        with self.assertRaises(optouts.OptOutError):
            optouts.collect(json.dumps({"entry": [{"changes": [{"field": "account_update", "value": {}}]}]}))
        self.assertEqual(optouts.collect((ROOT / "samples" / "webhook-log.jsonl").read_text(encoding="utf-8"))[0].scope, "all")


class StopWordTests(unittest.TestCase):
    def test_stop_and_start_in_eight_languages(self):
        from wapc.traffic import is_start_request, is_stop_request

        for text in ["STOP", "إلغاء", "Arrêt", "BAJA por favor", "Parar", "abmelden bitte", "DUR",
                     "Abonelikten çık lütfen", "बंद करो", "मैसेज मत भेजो"]:
            self.assertTrue(is_stop_request(text), text)
        for text in ["dur bakalım ne oldu", "no pares", "nicht abmelden", "can I stop by tomorrow",
                     "sair hoje às 5 para buscar o pedido", "बंद है क्या दुकान"]:
            self.assertFalse(is_stop_request(text), text)
        for text in ["alta", "anmelden", "başlat", "शुरू करो"]:
            self.assertTrue(is_start_request(text), text)


class AlertTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.config = receiver.Config(log_path=Path(self.dir.name) / "h.jsonl", app_secret="s", verify_token="t",
                                      alert_url="https://hooks.example/alert")

    def tearDown(self):
        self.dir.cleanup()

    def _payload(self, index):
        return HEALTH_LOG.read_text(encoding="utf-8").splitlines()[index].encode()

    def test_alert_messages_carry_no_customer_data(self):
        restriction = json.loads(self._payload(5))
        messages = receiver.alert_messages(restriction)
        self.assertEqual(len(messages), 1)
        self.assertIn("CRITICAL", messages[0])
        self.assertNotIn("+1202", messages[0])
        self.assertEqual(receiver.alert_messages(json.loads(self._payload(0))), [])  # yellow is not an alert

    def test_alert_is_posted_after_storing(self):
        calls = []

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, n):
                return b"ok"

        def fake_urlopen(request, timeout):
            calls.append(json.loads(request.data))
            return Response()

        with mock.patch.object(receiver.urllib.request, "urlopen", fake_urlopen):
            self.assertEqual(receiver.append(self.config, self._payload(5)), (200, "ok"))
            for _ in range(50):
                if calls:
                    break
                time.sleep(0.05)
        self.assertEqual(len(calls), 1)
        self.assertIn("restricted", calls[0]["text"])
        self.assertEqual(calls[0]["text"], calls[0]["content"])
        self.assertEqual(self.config.counts["alerts_sent"], 1)

    def test_a_failing_alert_url_does_not_break_the_receiver(self):
        with mock.patch.object(receiver.urllib.request, "urlopen", side_effect=OSError("down")):
            self.assertEqual(receiver.append(self.config, self._payload(5)), (200, "ok"))
            for _ in range(50):
                if self.config.counts["alerts_failed"]:
                    break
                time.sleep(0.05)
        self.assertEqual(self.config.counts["alerts_failed"], 1)

    def test_alert_url_must_be_https(self):
        env = {"WAPC_APP_SECRET": "s", "WAPC_VERIFY_TOKEN": "t", "WAPC_ALERT_URL": "http://hooks.example/a"}
        with mock.patch.dict(os.environ, env):
            with self.assertRaises(receiver.ReceiverError):
                receiver.Config.from_env(str(self.config.log_path))


class MetricsTests(unittest.TestCase):
    def test_prometheus_text(self):
        with tempfile.TemporaryDirectory() as folder:
            config = receiver.Config(log_path=Path(folder) / "h.jsonl", app_secret="s", verify_token="t")
            for line in HEALTH_LOG.read_text(encoding="utf-8").splitlines():
                receiver.append(config, line.encode())
            receiver.append(config, b"nope")
            text = receiver.metrics(config)
            self.assertIn('wapc_webhook_payloads_total{outcome="stored"} 7', text)
            self.assertIn('wapc_webhook_payloads_total{outcome="not_json"} 1', text)
            self.assertIn('wapc_account_alerts_open{severity="critical"} 1', text)
            self.assertIn("# TYPE wapc_webhook_log_bytes gauge", text)
            page = receiver.dashboard(config)
            self.assertNotIn("Suppression list", page)  # no opt-outs in this log
            self.assertEqual(receiver.optouts_csv(config).strip(), "number,scope,since,source,resumed")


if __name__ == "__main__":
    unittest.main()
