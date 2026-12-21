"""Engine, model, report and CLI tests."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from wapc import engine, model, policy, report
from wapc.model import Bot

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "samples" / "nile-home-bot.json"
WELLNESS = ROOT / "samples" / "cairo-wellness-bot.json"


class ModelTests(unittest.TestCase):
    def test_bad_json_names_the_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bot.json"
            path.write_text('{\n  "flows": [}\n', encoding="utf-8")
            with self.assertRaises(model.SpecError) as ctx:
                model.load(path)
        self.assertIn("line", str(ctx.exception))

    def test_flows_must_be_a_list(self):
        with self.assertRaises(model.SpecError):
            Bot.from_dict({"flows": {"not": "a list"}})

    def test_text_mode_makes_blocks(self):
        bot = Bot.from_text("First message.\n\nSecond message.")
        self.assertEqual(len(bot.messages), 2)
        self.assertEqual(bot.messages[1].location, "message block 2")

    def test_sample_loads(self):
        bot = model.load(SAMPLE)
        self.assertEqual(bot.business_name, "Nile Home")
        self.assertEqual(len(bot.flows), 7)
        self.assertEqual(bot.channel, "cloud_api")


class EngineTests(unittest.TestCase):
    def test_findings_are_sorted_by_severity(self):
        result = engine.check(model.load(SAMPLE))
        severities = [f.severity for f in result.findings]
        self.assertEqual(severities, sorted(severities, key=lambda s: engine.SEVERITY_ORDER[s]))

    def test_sample_summary(self):
        result = engine.check(model.load(SAMPLE))
        self.assertGreaterEqual(result.counts["critical"], 5)
        self.assertEqual(result.worst, "critical")
        self.assertIn("opt_in_missing", result.rules_triggered)

    def test_wellness_sample_hits_regulated_rules(self):
        result = engine.check(model.load(WELLNESS))
        ids = {f.rule_id for f in result.findings}
        self.assertTrue({"regulated_country", "regulated_age", "regulated_business_app"} <= ids)

    def test_duplicate_findings_are_dropped(self):
        bot = model.load(SAMPLE)
        first = engine.check(bot).findings
        second = engine.check(bot).findings
        self.assertEqual(
            [(f.rule_id, f.location) for f in first],
            [(f.rule_id, f.location) for f in second],
        )

    def test_every_finding_has_a_real_clause(self):
        result = engine.check(model.load(SAMPLE))
        for finding in result.findings:
            clause = policy.get(finding.clause)
            self.assertTrue(clause.quote)
            self.assertTrue(clause.link.startswith("https://"))
            self.assertIn(finding.severity, engine.SEVERITY_ORDER)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.result = engine.check(model.load(SAMPLE))

    def test_json_shape(self):
        data = json.loads(report.to_json(self.result))
        self.assertEqual(data["tool"], "wa-policy-check")
        self.assertEqual(data["policy_version"], policy.POLICY_LAST_UPDATED)
        self.assertTrue(data["findings"])
        first = data["findings"][0]
        for key in ("rule", "severity", "location", "evidence", "fix", "clause"):
            self.assertIn(key, first)
        self.assertTrue(first["clause"]["url"].startswith("https://whatsappbusiness.com/policy/"))

    def test_text_mentions_policy_and_link(self):
        text = report.to_text(self.result)
        self.assertIn("policy:", text)
        self.assertIn("https://whatsappbusiness.com/policy/#", text)

    def test_html_is_self_contained_and_escapes(self):
        page = report.to_html(self.result)
        self.assertTrue(page.startswith("<!doctype html>"))
        self.assertIn("<style>", page)
        self.assertNotIn("<script", page)
        self.assertIn("talkixa.com", page)
        self.assertIn("https://whatsappbusiness.com/policy/#", page)

    def test_html_escapes_untrusted_copy(self):
        bot = Bot.from_text('<script>alert("x")</script> send your card number')
        page = report.to_html(engine.check(bot))
        self.assertNotIn("<script>alert", page)
        self.assertIn("&lt;script&gt;", page)


class CliTests(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "wapc", *args],
            cwd=str(ROOT), capture_output=True, text=True, check=False,
        )

    def test_check_runs(self):
        proc = self._run("check", str(SAMPLE))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("wa-policy-check", proc.stdout)

    def test_fail_on_critical_exits_nonzero(self):
        proc = self._run("check", str(SAMPLE), "--fail-on", "critical")
        self.assertEqual(proc.returncode, 1)

    def test_json_flag(self):
        proc = self._run("check", str(SAMPLE), "--json")
        data = json.loads(proc.stdout)
        self.assertTrue(data["findings"])

    def test_html_flag_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.html"
            proc = self._run("check", str(SAMPLE), "--html", str(out))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("wa-policy-check report", out.read_text(encoding="utf-8"))

    def test_missing_file_is_a_clean_error(self):
        proc = self._run("check", "/tmp/definitely-not-here.json")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("no such file", proc.stderr)

    def test_rules_listing(self):
        proc = self._run("rules")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("opt_in_missing", proc.stdout)


class WebUiTests(unittest.TestCase):
    def test_check_spec_renders_a_report(self):
        from wapc import server

        page = server.check_spec(SAMPLE.read_text(encoding="utf-8"))
        self.assertIn("WhatsApp policy check", page)
        self.assertIn("Talkixa", page)

    def test_plain_text_is_accepted(self):
        from wapc import server

        page = server.check_spec("Send your card number to pay.")
        self.assertIn("Message copy asks for card or bank details", page)

    def test_bad_json_raises(self):
        from wapc import server

        with self.assertRaises(model.SpecError):
            server.check_spec("{oops")

    def test_empty_input_raises(self):
        from wapc import server

        with self.assertRaises(model.SpecError):
            server.check_spec("   ")


if __name__ == "__main__":
    unittest.main()
