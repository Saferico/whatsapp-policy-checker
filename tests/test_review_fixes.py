"""Regression tests for the second review (0.3.1): traffic false positives, crashes on
odd logs, new Meta error codes, the API routing of logs, and the speed of copy rules."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from wapc import engine, fixer, i18n, model, traffic
from wapc.traffic_rules import TRAFFIC_RULES

ROOT = Path(__file__).resolve().parent.parent
WEBHOOK = ROOT / "samples" / "webhook-log.jsonl"
T0 = datetime(2026, 12, 17, 9, 0, tzinfo=timezone.utc)
EPOCH = int(T0.timestamp())


def iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def rows(*items: dict) -> str:
    return "\n".join(json.dumps(item, ensure_ascii=False) for item in items) + "\n"


def wh(messages=(), statuses=()) -> str:
    value = {"messaging_product": "whatsapp"}
    if messages:
        value["messages"] = list(messages)
    if statuses:
        value["statuses"] = list(statuses)
    return json.dumps({"object": "whatsapp_business_account",
                       "entry": [{"id": "1", "changes": [{"value": value, "field": "messages"}]}]},
                      ensure_ascii=False)


def status(mid: str, state: str, offset: int, to: str = "12025550101", code: int | None = None) -> dict:
    item = {"id": mid, "status": state, "timestamp": str(EPOCH + offset), "recipient_id": to}
    if code is not None:
        item["errors"] = [{"code": code, "title": "x"}]
    return item


def text_in(offset: int, frm: str, body: str) -> dict:
    return {"from": frm, "id": f"in{offset}", "timestamp": str(EPOCH + offset), "type": "text",
            "text": {"body": body}}


def ids(log_text: str) -> set[str]:
    return {f.rule_id for f in engine.check_traffic(traffic.loads(log_text)).findings}


class StatusesAreNotSendsTests(unittest.TestCase):
    def test_receipts_count_once_per_message(self):
        lines = [wh(statuses=[status(mid, state, i * 3600 + j)])
                 for i, mid in enumerate(("m1", "m2"))
                 for j, state in enumerate(("sent", "delivered", "read"))]
        log = traffic.loads("\n".join(lines))
        self.assertEqual(log.message_count, 2)
        self.assertNotIn("traffic_repeat_no_reply", ids("\n".join(lines)))

    def test_a_late_read_receipt_is_not_a_send_after_stop(self):
        text = "\n".join([
            wh(statuses=[status("m1", "sent", 0, "12025550102")]),
            wh(messages=[text_in(60, "12025550102", "STOP")]),
            wh(statuses=[status("m1", "read", 3600, "12025550102")]),
        ])
        self.assertNotIn("traffic_opt_out_ignored", ids(text))

    def test_a_new_message_after_stop_is_still_caught(self):
        text = "\n".join([
            wh(messages=[text_in(0, "12025550102", "STOP")]),
            wh(statuses=[status("m9", "sent", 7200, "12025550102")]),
        ])
        self.assertIn("traffic_opt_out_ignored", ids(text))

    def test_undeliverable_share_is_per_message(self):
        lines = []
        for i in range(10):
            lines.append(wh(statuses=[status(f"ok{i}", "sent", i, f"20100000{i:04d}"),
                                      status(f"ok{i}", "delivered", i + 1, f"20100000{i:04d}"),
                                      status(f"ok{i}", "read", i + 2, f"20100000{i:04d}")]))
        for i in range(5):
            lines.append(wh(statuses=[status(f"bad{i}", "failed", 100 + i, f"20155500{i:04d}", 131026)]))
        hits = [f for f in engine.check_traffic(traffic.loads("\n".join(lines))).findings
                if f.rule_id == "traffic_undeliverable"]
        self.assertEqual(len(hits), 1)
        self.assertIn("5 of 15 messages", hits[0].evidence)


class OptOutWordingTests(unittest.TestCase):
    def test_stop_requests(self):
        for text in ("STOP", "stop.", "Stop please", "unsubscribe me", "إلغاء", "الغاء",
                     "إلغاء الاشتراك", "الغاء الاشتراك لو سمحت", "وقف الرسايل", "Stop promotions"):
            self.assertTrue(traffic.is_stop_request(text), text)

    def test_not_stop_requests(self):
        for text in ("عايز الغاء الطلب", "ممكن الغاء الحجز؟", "don't stop the offers please",
                     "stopwatch price?", "non-stop delivery?", "when will it stop raining in Cairo"):
            self.assertFalse(traffic.is_stop_request(text), text)

    def test_cancel_my_order_is_not_an_ignored_opt_out(self):
        text = rows(
            {"ts": iso(T0), "direction": "in", "from": "12025550103", "text": "عايز الغاء الطلب"},
            {"ts": iso(T0 + timedelta(minutes=30)), "to": "12025550103", "type": "text",
             "text": "تمام، الطلب اتلغى"},
        )
        self.assertNotIn("traffic_opt_out_ignored", ids(text))

    def test_start_ends_the_opt_out(self):
        text = rows(
            {"ts": iso(T0), "direction": "in", "from": "12025550104", "text": "STOP"},
            {"ts": iso(T0 + timedelta(days=2)), "direction": "in", "from": "12025550104", "text": "START"},
            {"ts": iso(T0 + timedelta(days=2, minutes=1)), "to": "12025550104", "type": "text",
             "text": "Welcome back"},
        )
        self.assertNotIn("traffic_opt_out_ignored", ids(text))

    def test_only_one_confirmation_is_free(self):
        text = rows(
            {"ts": iso(T0), "direction": "in", "from": "12025550105", "text": "STOP"},
            {"ts": iso(T0 + timedelta(minutes=1)), "to": "12025550105", "type": "text",
             "text": "You are unsubscribed."},
            {"ts": iso(T0 + timedelta(minutes=2)), "to": "12025550105", "type": "text",
             "text": "You are unsubscribed."},
        )
        hits = [f for f in engine.check_traffic(traffic.loads(text)).findings
                if f.rule_id == "traffic_opt_out_ignored"]
        self.assertEqual(len(hits), 1)


class NewErrorCodeTests(unittest.TestCase):
    def test_marketing_turned_off_in_app(self):
        text = wh(statuses=[status("m1", "failed", 0, code=131050)])
        self.assertIn("traffic_marketing_opt_out", ids(text))

    def test_frequency_cap(self):
        text = "\n".join(wh(statuses=[status(f"m{i}", "failed", i, f"2010000000{i}", 131049)])
                         for i in range(3))
        self.assertIn("traffic_frequency_cap", ids(text))

    def test_paused_template(self):
        self.assertIn("traffic_template_errors", ids(wh(statuses=[status("m1", "failed", 0, code=132015)])))

    def test_error_wording_matches_meta(self):
        self.assertIn("violates", traffic.ERROR_NOTES[132007])
        self.assertIn("paused", traffic.ERROR_NOTES[132015])
        self.assertIn("terms", traffic.ERROR_NOTES[131026])


class OddLogTests(unittest.TestCase):
    def test_odd_shapes_do_not_crash(self):
        odd = [
            {"entry": [1, "x", None]},
            {"entry": [{"changes": 5}]},
            {"entry": [{"changes": ["x", {"value": []}]}]},
            {"entry": [{"changes": [{"value": {"messages": 3, "statuses": "x"}}]}]},
            {"entry": [{"changes": [{"value": {"statuses": [{"id": "a", "timestamp": "1797497700",
                                                              "errors": 2.5}]}}]}]},
        ]
        for item in odd:
            try:
                log = traffic.loads(json.dumps(item))
                engine.check_traffic(log)
            except traffic.TrafficError:
                pass

    def test_out_of_range_timestamp_is_a_clean_error(self):
        text = rows({"ts": 1e20, "to": "12025550101", "type": "text", "text": "x"})
        with self.assertRaises(traffic.TrafficError):
            traffic.loads(text)


class ArabicTrafficWordingTests(unittest.TestCase):
    def test_every_traffic_rule_has_arabic(self):
        source = (ROOT / "wapc" / "traffic_rules.py").read_text(encoding="utf-8")
        produced = set(re.findall(r'rule_id="([a-z_]+)"', source)) | {r.id for r in TRAFFIC_RULES}
        self.assertEqual(produced - set(i18n.RULES_AR), set())

    def test_arabic_fix_greeting(self):
        result = fixer.fix({"templates": [{"name": "a", "category": "utility",
                                           "body": "{{1}} طلبك رقم {{2}} اتشحن النهارده"}]})
        self.assertTrue(result.spec["templates"][0]["body"].startswith("أهلا"))


class SpeedTests(unittest.TestCase):
    def test_a_megabyte_of_copy_is_fast(self):
        started = time.time()
        engine.check(model.Bot.from_dict({"messages": ["word " * 190_000]}))
        self.assertLess(time.time() - started, 3.0)


class SampleTests(unittest.TestCase):
    def test_sample_uses_only_reserved_numbers(self):
        """No real contact can be in the sample: every number is in the +1 202 555 0100
        block that NANP reserves for fiction."""
        text = WEBHOOK.read_text(encoding="utf-8")
        numbers = set()
        for line in text.splitlines():
            if not line.strip():
                continue
            payload = json.loads(line)
            for entry in payload.get("entry") or []:
                for change in entry.get("changes") or []:
                    value = change.get("value") or {}
                    display = (value.get("metadata") or {}).get("display_phone_number")
                    if display:
                        numbers.add(str(display))
                    for message in value.get("messages") or []:
                        numbers.add(str(message.get("from")))
                    for status in value.get("statuses") or []:
                        numbers.add(str(status.get("recipient_id")))
        self.assertTrue(numbers, "the sample should contain numbers")
        for number in sorted(numbers):
            self.assertTrue(number.lstrip("+").startswith("120255501"), number)


class ApiRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from wapc import server
        cls.httpd = server._Server(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _post(self, path: str, body: bytes):
        req = urllib.request.Request(self.base + path, data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as err:
            return err.code, err.read().decode("utf-8")

    def test_raw_webhook_payload_is_read_as_traffic(self):
        payload = wh(statuses=[status("m1", "failed", 0, code=131047)]).encode()
        code, body = self._post("/api/check", payload)
        self.assertEqual(code, 200)
        data = json.loads(body)
        self.assertEqual(data["mode"], "traffic")
        self.assertIn("traffic_reengagement", {f["rule"] for f in data["findings"]})

    def test_fix_refuses_a_log(self):
        code, _ = self._post("/api/fix", wh(statuses=[status("m1", "sent", 0)]).encode())
        self.assertEqual(code, 400)

    def test_odd_ignore_value(self):
        code, _ = self._post("/api/check", json.dumps({"spec": "hello", "ignore": 5}).encode())
        self.assertEqual(code, 200)


class CliTests(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run([sys.executable, "-m", "wapc", *args], cwd=str(ROOT),
                              capture_output=True, text=True, check=False)

    def test_fix_refuses_a_log(self):
        proc = self._run("fix", str(WEBHOOK))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("scan", proc.stderr)

    def test_folder_is_a_clean_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = self._run("check", tmp)
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()
