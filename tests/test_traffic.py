"""Traffic log tests: parsing, window maths, opt-outs, and the traffic rules."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from wapc import engine, report, traffic
from wapc.traffic_rules import TRAFFIC_RULES

ROOT = Path(__file__).resolve().parent.parent
WEBHOOK = ROOT / "samples" / "webhook-log.jsonl"
SEND_LOG = ROOT / "samples" / "send-log.jsonl"

T0 = datetime(2026, 12, 17, 9, 0, tzinfo=timezone.utc)


def iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def send_log(rows: list[dict]) -> str:
    return "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n"


def outbound(moment: datetime, to: str = "+12025550101", **kw) -> dict:
    row = {"ts": iso(moment), "to": to, "type": kw.pop("type", "text")}
    row.update(kw)
    return row


def inbound(moment: datetime, frm: str = "+12025550101", text: str = "hello") -> dict:
    return {"ts": iso(moment), "direction": "in", "from": frm, "type": "text", "text": text}


def webhook_payload(messages=None, statuses=None) -> dict:
    value: dict = {"messaging_product": "whatsapp",
                   "metadata": {"display_phone_number": "12025550100", "phone_number_id": "1"}}
    if messages:
        value["messages"] = messages
    if statuses:
        value["statuses"] = statuses
    return {"object": "whatsapp_business_account",
            "entry": [{"id": "1", "changes": [{"value": value, "field": "messages"}]}]}


class DetectTests(unittest.TestCase):
    def test_webhook_object(self):
        self.assertEqual(traffic.detect(json.dumps(webhook_payload())), "webhook")

    def test_webhook_list(self):
        self.assertEqual(traffic.detect(json.dumps([webhook_payload(), webhook_payload()])), "webhook")

    def test_webhook_jsonl(self):
        text = "\n".join(json.dumps(webhook_payload()) for _ in range(3))
        self.assertEqual(traffic.detect(text), "webhook")

    def test_send_log_jsonl(self):
        text = send_log([outbound(T0), outbound(T0 + timedelta(minutes=5))])
        self.assertEqual(traffic.detect(text), "sendlog")

    def test_send_log_array(self):
        self.assertEqual(traffic.detect(json.dumps([outbound(T0)])), "sendlog")

    def test_csv(self):
        text = "ts,to,type,text\n2026-12-17T09:00:00Z,+12025550101,text,hello\n"
        self.assertEqual(traffic.detect(text), "csv")

    def test_bot_spec_is_not_traffic(self):
        self.assertFalse(traffic.looks_like_traffic('{"business": {"name": "Shop"}, "flows": []}'))

    def test_plain_text_is_not_traffic(self):
        self.assertFalse(traffic.looks_like_traffic("Hello, is this thing on?"))

    def test_template_export_is_not_traffic(self):
        export = {"data": [{"name": "order_update", "category": "UTILITY",
                            "components": [{"type": "BODY", "text": "Order {{1}} shipped"}]}]}
        self.assertFalse(traffic.looks_like_traffic(json.dumps(export)))


class ParseTests(unittest.TestCase):
    def test_epoch_seconds_and_millis(self):
        epoch = int(T0.timestamp())
        self.assertEqual(traffic.parse_ts(epoch), T0)
        self.assertEqual(traffic.parse_ts(epoch * 1000), T0)

    def test_iso_with_offset(self):
        self.assertEqual(
            traffic.parse_ts("2026-12-17T11:00:00+02:00"),
            datetime(2026, 12, 17, 9, 0, tzinfo=timezone.utc),
        )

    def test_naive_iso_is_read_as_utc(self):
        self.assertEqual(traffic.parse_ts("2026-12-17T09:00:00"), T0)

    def test_bad_timestamp(self):
        with self.assertRaises(traffic.TrafficError):
            traffic.parse_ts("last tuesday")

    def test_mask_keeps_ends(self):
        self.assertEqual(traffic.mask("+12025550101"), "+120••••0101")
        self.assertNotIn("5550101", traffic.mask("+12025550101"))

    def test_webhook_messages_and_statuses(self):
        payload = webhook_payload(
            messages=[{"from": "12025550101", "id": "wamid.1", "timestamp": str(int(T0.timestamp())),
                       "type": "text", "text": {"body": "hello"}}],
            statuses=[{"id": "wamid.2", "recipient_id": "12025550101", "status": "failed",
                       "timestamp": str(int(T0.timestamp()) + 100),
                       "errors": [{"code": 131047, "title": "Re-engagement message"}]}],
        )
        log = traffic.loads(json.dumps(payload))
        self.assertEqual(len(log.events), 2)
        self.assertEqual(log.inbound[0].text, "hello")
        self.assertEqual(log.outbound[0].error_code, 131047)
        self.assertEqual(log.outbound[0].error_note, traffic.ERROR_NOTES[131047])

    def test_send_log_template_dict(self):
        log = traffic.loads(send_log([outbound(T0, type="template",
                                               template={"name": "promo", "category": "marketing"})]))
        event = log.outbound[0]
        self.assertTrue(event.is_template)
        self.assertEqual(event.template, "promo")
        self.assertEqual(event.category, "marketing")

    def test_csv_roundtrip(self):
        text = (
            "ts,to,type,text\n"
            "2026-12-17T09:00:00Z,+12025550101,text,hi\n"
            "2026-12-17T10:00:00Z,+12025550101,text,again\n"
        )
        log = traffic.loads(text)
        self.assertEqual(len(log.outbound), 2)

    def test_empty_log_raises(self):
        with self.assertRaises(traffic.TrafficError):
            traffic.loads("ts,to,type\n")

    def test_unknown_text_raises(self):
        with self.assertRaises(traffic.TrafficError):
            traffic.loads("just some words")

    def test_jsonl_with_a_broken_line_names_it(self):
        text = send_log([outbound(T0)]) + "{not json}\n"
        with self.assertRaises(traffic.TrafficError) as ctx:
            traffic.loads(text)
        self.assertIn("line 2", str(ctx.exception))


class WindowTests(unittest.TestCase):
    def _log(self, gap: timedelta):
        return traffic.loads(send_log([
            inbound(T0),
            outbound(T0 + gap),
        ]))

    def test_exactly_24h_is_inside(self):
        self.assertEqual(self._log(timedelta(hours=24)).window_violations(), [])

    def test_25h_is_outside(self):
        self.assertEqual(len(self._log(timedelta(hours=25)).window_violations()), 1)

    def test_no_inbound_at_all_is_outside(self):
        # The log covers the 24 hours before the send, and that number never wrote.
        log = traffic.loads(send_log([
            inbound(T0 - timedelta(days=2), frm="+12025550198"),
            outbound(T0),
        ]))
        violations = log.window_violations()
        self.assertEqual(len(violations), 1)
        self.assertIsNone(violations[0][1])

    def test_send_at_the_start_of_the_log_is_unknown_not_a_violation(self):
        # The customer's message may be just before the export started.
        log = traffic.loads(send_log([outbound(T0)]))
        self.assertEqual(log.window_violations(), [])
        self.assertEqual(len(log.window_unknown()), 1)

    def test_template_sends_are_never_window_violations(self):
        log = traffic.loads(send_log([
            inbound(T0),
            outbound(T0 + timedelta(days=5), type="template", template={"name": "x", "category": "marketing"}),
        ]))
        self.assertEqual(log.window_violations(), [])

    def test_inbound_only_is_fine(self):
        self.assertEqual(traffic.loads(send_log([inbound(T0)])).window_violations(), [])


class OptOutTests(unittest.TestCase):
    def test_stop_is_recognised(self):
        log = traffic.loads(send_log([inbound(T0, text="STOP")]))
        self.assertEqual(len(log.opt_outs()), 1)

    def test_arabic_stop_is_recognised(self):
        log = traffic.loads(send_log([inbound(T0, text="إلغاء")]))
        self.assertEqual(len(log.opt_outs()), 1)

    def test_a_sentence_containing_stop_is_not_an_opt_out(self):
        log = traffic.loads(send_log([inbound(T0, text="when will the delivery stop by my house today?")]))
        self.assertEqual(log.opt_outs(), {})

    def test_confirmation_within_grace_is_allowed(self):
        log = traffic.loads(send_log([
            inbound(T0, text="STOP"),
            outbound(T0 + timedelta(minutes=2), text="You are unsubscribed and will not receive more."),
        ]))
        self.assertEqual(log.sends_after_opt_out(), [])

    def test_send_the_next_day_is_a_violation(self):
        log = traffic.loads(send_log([
            inbound(T0, text="STOP"),
            outbound(T0 + timedelta(minutes=2), text="You are unsubscribed."),
            outbound(T0 + timedelta(days=1), text="Our winter sale is here"),
        ]))
        self.assertEqual(len(log.sends_after_opt_out()), 1)

    def test_template_after_opt_out_is_a_violation(self):
        log = traffic.loads(send_log([
            inbound(T0, text="unsubscribe"),
            outbound(T0 + timedelta(days=2), type="template", template={"name": "promo", "category": "marketing"}),
        ]))
        self.assertEqual(len(log.sends_after_opt_out()), 1)


class AnalysisTests(unittest.TestCase):
    def test_repeat_without_reply(self):
        rows = [outbound(T0 + timedelta(hours=i), to="+12025550102") for i in range(6)]
        log = traffic.loads(send_log(rows))
        self.assertIn("+12025550102", log.repeat_without_reply())

    def test_a_reply_resets_the_count(self):
        rows = [outbound(T0 + timedelta(hours=i), to="+12025550102") for i in range(6)]
        rows.append(inbound(T0 + timedelta(hours=7), frm="+12025550102"))
        log = traffic.loads(send_log(rows))
        self.assertEqual(log.repeat_without_reply(), {})

    def test_cold_recipients(self):
        rows = [outbound(T0, to=f"+120255501{i:02d}", type="template",
                         template={"name": "promo", "category": "marketing"}) for i in range(25)]
        rows.append(inbound(T0, frm="+12025550199", text="hi"))
        log = traffic.loads(send_log(rows))
        cold, marketing = log.cold_recipients()
        self.assertEqual(len(marketing), 25)
        self.assertEqual(len(cold), 25)

    def test_summary_fields(self):
        log = traffic.loads(send_log([inbound(T0), outbound(T0 + timedelta(hours=1))]))
        summary = log.summary()
        self.assertEqual(summary["messages_in"], 1)
        self.assertEqual(summary["messages_out"], 1)
        self.assertEqual(summary["recipients"], 1)
        self.assertEqual(summary["opt_outs"], 0)
        self.assertEqual(summary["window_violations"], 0)


class RuleTests(unittest.TestCase):
    def _findings(self, text: str):
        return engine.check_traffic(traffic.loads(text)).findings

    def test_clean_log_has_no_findings(self):
        findings = self._findings(send_log([
            inbound(T0),
            outbound(T0 + timedelta(minutes=1), text="Thanks, we will be in touch."),
            inbound(T0 + timedelta(minutes=5), text="ok"),
            outbound(T0 + timedelta(minutes=6), text="Anything else?"),
        ]))
        self.assertEqual(findings, [])

    def test_window_rule_fires(self):
        findings = self._findings(send_log([inbound(T0), outbound(T0 + timedelta(hours=30))]))
        ids = {finding.rule_id for finding in findings}
        self.assertIn("traffic_window_violation", ids)
        finding = next(f for f in findings if f.rule_id == "traffic_window_violation")
        self.assertEqual(finding.severity, "critical")
        self.assertEqual(finding.clause, "24h_window")

    def test_reengagement_error_fires(self):
        payload = webhook_payload(statuses=[{
            "id": "wamid.9", "recipient_id": "12025550101", "status": "failed",
            "timestamp": str(int(T0.timestamp())), "errors": [{"code": 131047, "title": "Re-engagement message"}],
        }])
        findings = self._findings(json.dumps(payload))
        self.assertEqual([f.rule_id for f in findings], ["traffic_reengagement"])

    def test_opt_out_rule_fires(self):
        findings = self._findings(send_log([
            inbound(T0, text="STOP"),
            outbound(T0 + timedelta(days=1), text="Our winter sale"),
        ]))
        self.assertIn("traffic_opt_out_ignored", {f.rule_id for f in findings})

    def test_rate_limit_rule_fires(self):
        findings = self._findings(send_log([outbound(T0, error_code=130429)]))
        self.assertIn("traffic_rate_limit", {f.rule_id for f in findings})

    def test_policy_block_rule_fires(self):
        findings = self._findings(send_log([outbound(T0, error_code=368)]))
        finding = next(f for f in findings if f.rule_id == "traffic_policy_block")
        self.assertEqual(finding.severity, "critical")

    def test_undeliverable_rule_needs_a_share(self):
        rows = [outbound(T0, to=f"+120255501{i:02d}", status="delivered") for i in range(40)]
        rows += [outbound(T0, to=f"+120255501{i:02d}", status="failed", error_code=131026) for i in range(6)]
        findings = self._findings(send_log(rows))
        self.assertIn("traffic_undeliverable", {f.rule_id for f in findings})

    def test_numbers_are_masked_in_findings(self):
        findings = self._findings(send_log([inbound(T0), outbound(T0 + timedelta(hours=30))]))
        finding = next(f for f in findings if f.rule_id == "traffic_window_violation")
        self.assertNotIn("12025550101", finding.evidence)
        self.assertIn("+120••••0101", finding.evidence)

    def test_every_traffic_rule_has_a_clause(self):
        from wapc import policy
        for rule in TRAFFIC_RULES:
            self.assertTrue(policy.get(rule.clause).quote)


class ResultTests(unittest.TestCase):
    def setUp(self):
        self.result = engine.check_traffic(traffic.load(WEBHOOK))

    def test_result_carries_the_summary(self):
        self.assertIsNotNone(self.result.traffic)
        # 36 statuses, but one message has both a delivered and a read receipt.
        self.assertEqual(self.result.traffic["messages_out"], 35)

    def test_json_marks_the_mode(self):
        data = json.loads(report.to_json(self.result))
        self.assertEqual(data["mode"], "traffic")
        self.assertIn("traffic", data)

    def test_text_shows_the_log(self):
        text = report.to_text(self.result)
        self.assertIn("traffic:", text)
        self.assertIn("in /", text)

    def test_webhook_only_log_says_the_window_is_not_computed(self):
        text = report.to_text(self.result)
        self.assertIn("no send types in this log", text)
        page = report.to_html(self.result)
        self.assertIn("n/a, this log has no send types", page)

    def test_typed_sends_counts_non_status_events(self):
        log = traffic.load(SEND_LOG)
        self.assertGreater(log.summary()["typed_sends"], 0)
        self.assertEqual(traffic.load(WEBHOOK).summary()["typed_sends"], 0)

    def test_html_shows_the_log(self):
        page = report.to_html(self.result)
        self.assertIn("Traffic read", page)
        self.assertIn("talkixa.com", page)

    def test_markdown_mentions_the_log(self):
        md = report.to_markdown_summary(self.result)
        self.assertIn("inbound", md)


class CliTests(unittest.TestCase):
    def _run(self, *args, stdin: str | None = None):
        return subprocess.run(
            [sys.executable, "-m", "wapc", *args],
            cwd=str(ROOT), capture_output=True, text=True, check=False, input=stdin,
        )

    def test_scan_sample(self):
        proc = self._run("scan", str(WEBHOOK))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("traffic:", proc.stdout)

    def test_scan_json(self):
        proc = self._run("scan", str(SEND_LOG), "--json")
        data = json.loads(proc.stdout)
        self.assertEqual(data["mode"], "traffic")
        self.assertTrue(data["findings"])

    def test_scan_fails_on_critical(self):
        self.assertEqual(self._run("scan", str(WEBHOOK), "--fail-on", "critical").returncode, 1)

    def test_scan_rejects_a_spec(self):
        proc = self._run("scan", str(ROOT / "samples" / "nile-home-bot.json"))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("webhook log", proc.stderr)

    def test_check_routes_a_log_to_traffic(self):
        proc = self._run("check", str(WEBHOOK))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("reads it as traffic", proc.stderr)
        self.assertIn("traffic:", proc.stdout)

    def test_check_still_handles_a_spec(self):
        proc = self._run("check", str(ROOT / "samples" / "nile-home-bot.json"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("read it as traffic", proc.stderr)

    def test_scan_stdin(self):
        proc = self._run("scan", "-", stdin=WEBHOOK.read_text(encoding="utf-8"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("traffic:", proc.stdout)

    def test_rules_lists_traffic_rules(self):
        proc = self._run("rules")
        self.assertIn("traffic_window_violation", proc.stdout)

    def test_html_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "traffic.html"
            proc = self._run("scan", str(WEBHOOK), "--html", str(out))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("Traffic read", out.read_text(encoding="utf-8"))


class ServerTests(unittest.TestCase):
    def test_pasted_log_is_read_as_traffic(self):
        from wapc import server

        page = server.check_spec(WEBHOOK.read_text(encoding="utf-8"))
        self.assertIn("Traffic read", page)

    def test_pasted_spec_still_works(self):
        from wapc import server

        page = server.check_spec((ROOT / "samples" / "nile-home-bot.json").read_text(encoding="utf-8"))
        self.assertIn("WhatsApp policy check", page)
        self.assertNotIn("Traffic read", page)


if __name__ == "__main__":
    unittest.main()
