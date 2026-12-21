"""Tests for 0.2: the bug fixes, the template review rules, scoring, fixes, the
Arabic report, SARIF, and the hardened web server and JSON API."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from wapc import engine, fixer, model, policy, report, rules
from wapc.model import Bot

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "samples" / "nile-home-bot.json"
META = ROOT / "samples" / "meta-templates.json"

PROFILE = {
    "website": "https://shop.example",
    "email": "care@shop.example",
    "privacy_policy_url": "https://shop.example/privacy",
}
HANDOFF = {"type": "handoff"}
STOP_FLOW = {"name": "Stop", "trigger": "keyword", "keywords": ["stop"], "nodes": [{"type": "opt_out"}]}


def spec(**parts):
    base = {"business": {"name": "Shop", "channel": "cloud_api", "profile": dict(PROFILE)}, "flows": []}
    base.update(parts)
    return base


def ids(data) -> list[str]:
    return [f.rule_id for f in engine.check(Bot.from_dict(data)).findings]


def found(data, rule_id: str):
    return [f for f in engine.check(Bot.from_dict(data)).findings if f.rule_id == rule_id]


def template(name="t", category="utility", body="Your order {{1}} ships today.", **extra):
    return {"name": name, "category": category, "body": body, **extra}


# --------------------------------------------------------------------------
# bugs fixed in 0.2
# --------------------------------------------------------------------------

class RegressionTests(unittest.TestCase):
    def test_opt_in_written_as_string_false_is_not_consent(self):
        data = spec(flows=[{"name": "B", "trigger": "broadcast", "audience": {"source": "whatsapp_optin"},
                            "opt_in": {"collected": "false"}, "nodes": [HANDOFF]}, STOP_FLOW])
        hits = found(data, "opt_in_missing")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].severity, "critical")

    def test_audience_size_with_commas_is_read(self):
        data = spec(flows=[{"name": "B", "trigger": "broadcast", "audience": {"source": "website_signup",
                            "size": "12,000"}, "nodes": [HANDOFF]}, STOP_FLOW])
        self.assertTrue(found(data, "bulk_risk"))

    def test_channel_spelling_is_normalised(self):
        data = spec()
        data["business"]["channel"] = "Business_App"
        data["business"]["profile"]["verticals"] = ["alcohol"]
        self.assertIn("regulated_business_app", ids(data))

    def test_iso_country_code_for_an_allowed_country_passes(self):
        data = spec(flows=[{"name": "M", "nodes": [{"type": "age_gate"}, HANDOFF]}])
        data["business"]["profile"].update({"operating_countries": ["MX"], "verticals": ["alcohol"]})
        self.assertNotIn("regulated_country", ids(data))

    def test_iso_country_code_for_a_disallowed_country_is_flagged(self):
        data = spec(flows=[{"name": "M", "nodes": [{"type": "age_gate"}, HANDOFF]}])
        data["business"]["profile"].update({"operating_countries": ["EG"], "verticals": ["alcohol"]})
        self.assertIn("regulated_country", ids(data))

    def test_marketing_campaign_is_not_political(self):
        data = spec(flows=[{"name": "Promo", "nodes": [
            {"type": "send_text", "text": "Our summer campaign is live. Odds are you will love it."}, HANDOFF]}])
        self.assertNotIn("political_use", ids(data))
        self.assertNotIn("gambling_permission", ids(data))

    def test_real_political_copy_is_still_caught(self):
        self.assertIn("political_use", ids(spec(messages=["Vote for our candidate on Sunday."])))

    def test_arabic_spelling_variants_match(self):
        self.assertTrue(rules.find_phrases("للالغاء اكتب الغاء", ("إلغاء",)))
        self.assertTrue(rules.find_phrases("ابعت الأعراض وهنقولك الجرعه", ("أعراض", "جرعة")))
        self.assertFalse(rules.find_phrases("المكالمة مجانية", ("كلم",)))

    def test_media_step_in_a_broadcast_needs_a_template(self):
        data = spec(flows=[{"name": "B", "trigger": "broadcast", "opt_in": {"collected": True},
                            "nodes": [{"type": "send_image"}, HANDOFF]}, STOP_FLOW])
        self.assertIn("freeform_outside_window", ids(data))

    def test_free_text_after_the_customer_replies_is_allowed(self):
        data = spec(flows=[{"name": "B", "trigger": "broadcast", "opt_in": {"collected": True},
                            "nodes": [{"type": "send_template", "template": "t"}, {"type": "collect"},
                                      {"type": "send_text", "text": "Thanks, noted."}, HANDOFF]}, STOP_FLOW],
                    templates=[template(category="marketing", body="New sofas are in, {{1}}.",
                                        footer="Reply STOP to opt out")])
        self.assertNotIn("freeform_outside_window", ids(data))

    def test_stop_button_on_a_template_counts_as_opt_out(self):
        data = spec(templates=[template(category="marketing", body="New sofas are in for you.",
                                        buttons=[{"type": "quick_reply", "text": "Stop promotions"}])])
        self.assertNotIn("opt_out_missing", ids(data))

    def test_plain_text_gets_copy_rules_only(self):
        bot = Bot.from_text("Your order ships today.\r\n\r\nThanks for shopping.")
        self.assertEqual(len(bot.messages), 2)
        self.assertEqual(engine.check(bot).findings, [])

    def test_links_without_an_anchor_have_no_trailing_hash(self):
        self.assertFalse(policy.get("guidelines_spam").link.endswith("#"))

    def test_template_button_text_is_scanned(self):
        data = spec(templates=[template(category="marketing", body="Hello from the shop team.",
                                        buttons=[{"type": "quick_reply", "text": "Send your card number"}])])
        self.assertIn("payment_data", ids(data))


# --------------------------------------------------------------------------
# template review rules
# --------------------------------------------------------------------------

class TemplateRuleTests(unittest.TestCase):
    def test_bad_placeholders(self):
        hits = found(spec(templates=[template(body="{{1}} {{3}}")]), "template_variables")
        self.assertEqual(len(hits), 1)
        self.assertIn("no gaps", hits[0].evidence)
        self.assertIn("dangling", hits[0].evidence)

    def test_good_placeholders(self):
        self.assertFalse(found(spec(templates=[template(body="Hi {{1}}, order {{2}} ships today.")]),
                               "template_variables"))

    def test_placeholder_with_symbols(self):
        hits = found(spec(templates=[template(body="Pay {{$amount}} by Friday please.")]), "template_variables")
        self.assertTrue(hits)

    def test_limits(self):
        t = template(body="x " * 600, footer="f" * 61,
                     buttons=[{"type": "url", "text": "a", "url": "https://a.example"}] * 3)
        evidence = found(spec(templates=[t]), "template_limits")[0].evidence
        self.assertIn("body is", evidence)
        self.assertIn("footer is 61", evidence)
        self.assertIn("3 URL buttons", evidence)

    def test_limits_clean(self):
        self.assertFalse(found(spec(templates=[template()]), "template_limits"))

    def test_url_placeholder_must_be_last(self):
        t = template(buttons=[{"type": "url", "text": "Track", "url": "https://a.example/{{1}}/x"}])
        self.assertIn("very end", found(spec(templates=[t]), "template_limits")[0].evidence)

    def test_format(self):
        t = template(name="Order Update", header="Hello 👋")
        evidence = found(spec(templates=[t]), "template_format")[0].evidence
        self.assertIn("emoji", evidence)
        self.assertIn("lowercase", evidence)
        self.assertFalse(found(spec(templates=[template(header="Order update")]), "template_format"))

    def test_shortener(self):
        t = template(body="Track order {{1}} here: https://bit.ly/abc today.")
        self.assertTrue(found(spec(templates=[t]), "template_links"))
        t2 = template(body="Track order {{1}} at https://shop.example/track today.")
        self.assertFalse(found(spec(templates=[t2]), "template_links"))

    def test_passcode_in_marketing_template(self):
        t = template(category="marketing", body="Your verification code is {{1}}. Do not share it.")
        self.assertTrue(found(spec(templates=[t]), "template_category"))

    def test_arabic_passcode_in_utility_template(self):
        t = template(category="utility", body="رمز التحقق الخاص بك هو {{1}} لا تشاركه.")
        self.assertTrue(found(spec(templates=[t]), "template_category"))

    def test_authentication_with_a_link(self):
        t = template(category="authentication", body="{{1}} is your code. Login: https://shop.example now.")
        hits = found(spec(templates=[t]), "template_category")
        self.assertTrue(any("URL" in h.evidence for h in hits))

    def test_clean_authentication(self):
        t = template(category="authentication", body="Use {{1}} as your verification code. Do not share it.",
                     buttons=[{"type": "otp", "text": "Copy code"}])
        self.assertFalse(found(spec(templates=[t]), "template_category"))

    def test_generic_utility(self):
        self.assertTrue(found(spec(templates=[template(body="Hello {{1}}")]), "template_category"))

    def test_duplicates(self):
        data = spec(templates=[template(name="a"), template(name="b")])
        self.assertEqual(len(found(data, "template_duplicate")), 1)

    def test_marketing_template_without_stop(self):
        data = spec(templates=[template(category="marketing", body="New sofas are in store now.")])
        self.assertTrue(found(data, "template_opt_out_hint"))
        data2 = spec(templates=[template(category="marketing", body="New sofas are in store now.",
                                         footer="Reply STOP to opt out")])
        self.assertFalse(found(data2, "template_opt_out_hint"))

    def test_flow_uses_rejected_template(self):
        data = spec(flows=[{"name": "F", "nodes": [{"type": "send_template", "template": "t"}, HANDOFF]}],
                    templates=[template(status="REJECTED")])
        self.assertEqual(found(data, "template_status")[0].severity, "high")
        data2 = spec(flows=[{"name": "F", "nodes": [{"type": "send_template", "template": "t"}, HANDOFF]}],
                     templates=[template(status="APPROVED")])
        self.assertFalse(found(data2, "template_status"))

    def test_samples_only_for_meta_json(self):
        meta = [{"name": "x", "category": "UTILITY", "components": [
            {"type": "BODY", "text": "Order {{1}} ships today from our store."}]}]
        self.assertTrue(found(meta, "template_samples"))
        self.assertFalse(found(spec(templates=[template()]), "template_samples"))


class AccountRuleTests(unittest.TestCase):
    def test_unofficial_client(self):
        data = spec()
        data["business"]["profile"]["sending_method"] = "GB WhatsApp"
        self.assertEqual(found(data, "unofficial_client")[0].severity, "critical")
        data["business"]["profile"]["sending_method"] = "cloud_api"
        self.assertFalse(found(data, "unofficial_client"))

    def test_quality_signals(self):
        data = spec()
        data["business"]["profile"].update({"quality_rating": "RED", "block_rate": "6%"})
        severities = sorted(f.severity for f in found(data, "quality_signals"))
        self.assertEqual(severities, ["high", "high"])
        data["business"]["profile"].update({"quality_rating": "green", "block_rate": "0.5"})
        self.assertFalse(found(data, "quality_signals"))


# --------------------------------------------------------------------------
# input shapes, scoring, forecast
# --------------------------------------------------------------------------

class InputShapeTests(unittest.TestCase):
    def test_meta_api_export(self):
        bot = model.load(META)
        self.assertEqual(len(bot.templates), 4)
        shipped = bot.template("order_shipped")
        self.assertEqual(shipped.header, "Your order is on its way")
        self.assertEqual(shipped.buttons[0].type, "url")
        self.assertTrue(shipped.examples)
        self.assertTrue(bot.templates_only)

    def test_single_meta_template_and_bare_list(self):
        one = {"name": "x", "category": "UTILITY", "components": [{"type": "BODY", "text": "Hi there."}]}
        self.assertEqual(len(Bot.from_dict(one).templates), 1)
        self.assertEqual(len(Bot.from_dict([one, one]).templates), 2)

    def test_templates_only_input_skips_profile_rules(self):
        self.assertNotIn("profile_contact", ids(json.loads(META.read_text(encoding="utf-8"))))


class ScoreTests(unittest.TestCase):
    def test_clean_spec_scores_100(self):
        result = engine.check(Bot.from_dict(spec()))
        self.assertEqual((result.score, result.grade), (100, "A"))

    def test_sample_scores_low(self):
        result = engine.check(model.load(SAMPLE))
        self.assertLess(result.score, 40)
        self.assertEqual(result.grade, "F")

    def test_forecast(self):
        result = engine.check(model.load(META))
        forecast = {a.name: a for a in result.template_assessments}
        self.assertEqual(forecast["order_shipped"].verdict, "pass")
        self.assertEqual(forecast["Weekend Sale"].verdict, "fail")
        self.assertEqual(forecast["Weekend Sale"].predicted_category, "marketing")
        self.assertEqual(forecast["login_code"].predicted_category, "authentication")

    def test_ignore_and_min_severity(self):
        bot = model.load(SAMPLE)
        result = engine.check(bot, ignore=["opt_in_missing"], min_severity="critical")
        self.assertTrue(result.findings)
        self.assertTrue(all(f.severity == "critical" for f in result.findings))
        self.assertNotIn("opt_in_missing", {f.rule_id for f in result.findings})


# --------------------------------------------------------------------------
# automatic fixes
# --------------------------------------------------------------------------

class FixerTests(unittest.TestCase):
    def test_fixes_raise_the_score_and_leave_input_alone(self):
        data = json.loads(SAMPLE.read_text(encoding="utf-8"))
        before = copy.deepcopy(data)
        result = fixer.fix(data)
        self.assertEqual(data, before)
        self.assertGreater(result.after.score, result.before.score)
        self.assertTrue(result.changes)

    def test_never_invents_consent_or_a_privacy_policy(self):
        data = json.loads(SAMPLE.read_text(encoding="utf-8"))
        result = fixer.fix(data)
        fixed_ids = {f.rule_id for f in result.after.findings}
        self.assertIn("opt_in_missing", fixed_ids)
        self.assertTrue(any("opt-in" in line for line in result.manual))
        self.assertNotIn("privacy_policy_url", result.spec["business"]["profile"])

    def test_template_fixes(self):
        result = fixer.fix(json.loads(META.read_text(encoding="utf-8")))
        sale = next(t for t in result.spec["templates"] if t["name"] == "weekend_sale")
        self.assertEqual(sale["category"], "MARKETING")
        body = next(c for c in sale["components"] if c["type"] == "BODY")["text"]
        self.assertNotIn("{{4}}", body)
        self.assertFalse(body.startswith("{{"))
        login = next(t for t in result.spec["templates"] if t["name"] == "login_code")
        self.assertEqual(login["category"], "AUTHENTICATION")
        after = {f.rule_id for f in result.after.findings}
        self.assertNotIn("template_variables", after)
        self.assertNotIn("template_category", after)

    def test_freeform_broadcast_becomes_a_template_draft(self):
        data = spec(flows=[{"id": "promo", "name": "Promo", "trigger": "broadcast", "opt_in": {"collected": True},
                            "nodes": [{"type": "send_text", "text": "New sofas are in."}, HANDOFF]}])
        result = fixer.fix(data)
        node = result.spec["flows"][0]["nodes"][0]
        self.assertEqual(node["type"], "send_template")
        self.assertNotIn("freeform_outside_window", {f.rule_id for f in result.after.findings})

    def test_adds_opt_out_and_handoff(self):
        data = spec(flows=[{"name": "B", "trigger": "broadcast", "opt_in": {"collected": True},
                            "nodes": [{"type": "send_template", "template": "t"}]}],
                    templates=[template(category="marketing", body="New sofas are in store now.")])
        result = fixer.fix(data)
        after = {f.rule_id for f in result.after.findings}
        self.assertNotIn("opt_out_missing", after)
        self.assertNotIn("escalation_missing", after)


# --------------------------------------------------------------------------
# reports and CLI
# --------------------------------------------------------------------------

class ReportV2Tests(unittest.TestCase):
    def setUp(self):
        self.result = engine.check(model.load(SAMPLE))

    def test_arabic_html(self):
        page = report.to_html(self.result, lang="ar")
        self.assertIn('dir="rtl"', page)
        self.assertIn("الحل", page)
        self.assertNotIn("<script", page)

    def test_sarif(self):
        data = json.loads(report.to_sarif(self.result))
        self.assertEqual(data["version"], "2.1.0")
        run = data["runs"][0]
        self.assertEqual(len(run["results"]), len(self.result.findings))
        rule_ids = [r["id"] for r in run["tool"]["driver"]["rules"]]
        for item in run["results"]:
            self.assertEqual(rule_ids[item["ruleIndex"]], item["ruleId"])

    def test_markdown(self):
        text = report.to_markdown_summary(self.result)
        self.assertIn("/100", text)
        self.assertIn("| Template |", text)

    def test_json_has_score_and_templates(self):
        data = json.loads(report.to_json(self.result))
        self.assertIn("score", data["summary"])
        self.assertTrue(data["templates"])

    def test_every_rule_has_arabic_wording(self):
        from wapc import i18n
        import re
        source = (ROOT / "wapc" / "rules.py").read_text(encoding="utf-8")
        produced = set(re.findall(r'rule_id="([a-z_]+)"', source))
        produced |= {"opt_in_scope", "regulated_country", "regulated_age", "regulated_business_app",
                     "gambling_permission"}
        self.assertEqual(produced - set(i18n.RULES_AR), set())


class CliV2Tests(unittest.TestCase):
    def _run(self, *args, stdin: str | None = None):
        return subprocess.run([sys.executable, "-m", "wapc", *args], cwd=str(ROOT), input=stdin,
                              capture_output=True, text=True, check=False)

    def test_fix_command_writes_a_file(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "fixed.json"
            proc = self._run("fix", str(SAMPLE), "-o", str(out))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("score", proc.stdout)
            fixed = json.loads(out.read_text(encoding="utf-8"))
            self.assertTrue(fixed["flows"])

    def test_fail_under(self):
        self.assertEqual(self._run("check", str(SAMPLE), "--fail-under", "50").returncode, 1)
        self.assertEqual(self._run("check", str(META), "--fail-under", "10").returncode, 0)

    def test_stdin(self):
        proc = self._run("check", "-", "--json", stdin=META.read_text(encoding="utf-8"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(json.loads(proc.stdout)["templates"])

    def test_sarif_flag(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r.sarif"
            self.assertEqual(self._run("check", str(SAMPLE), "--sarif", str(out)).returncode, 0)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["version"], "2.1.0")


# --------------------------------------------------------------------------
# web server and JSON API
# --------------------------------------------------------------------------

class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from wapc import server
        cls.httpd = server._Server(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _post(self, path, body: bytes, content_type="application/json"):
        req = urllib.request.Request(self.base + path, data=body, method="POST",
                                     headers={"Content-Type": content_type})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, dict(resp.headers), resp.read().decode("utf-8")
        except urllib.error.HTTPError as err:
            return err.code, dict(err.headers), err.read().decode("utf-8")

    def test_security_headers(self):
        with urllib.request.urlopen(self.base + "/?lang=ar", timeout=10) as resp:
            self.assertIn("frame-ancestors 'none'", resp.headers["Content-Security-Policy"])
            self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")
            self.assertIn('dir="rtl"', resp.read().decode("utf-8"))

    def test_api_check(self):
        status, _, body = self._post("/api/check", SAMPLE.read_bytes())
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertTrue(data["findings"])
        self.assertIn("score", data["summary"])

    def test_api_check_with_spec_string(self):
        payload = json.dumps({"spec": "Send your card number to pay."}).encode()
        status, _, body = self._post("/api/check", payload)
        self.assertEqual(status, 200)
        self.assertIn("payment_data", body)

    def test_api_fix(self):
        status, _, body = self._post("/api/fix", META.read_bytes())
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertGreater(data["score_after"], data["score_before"])

    def test_bad_inputs_are_400_not_500(self):
        for body in (b"[1, 2]", b'"text"', b"{bad"):
            status, _, _ = self._post("/api/check", body)
            self.assertEqual(status, 400, body)
        status, _, _ = self._post("/check", b"[1]")
        self.assertEqual(status, 400)

    def test_rules_endpoint(self):
        with urllib.request.urlopen(self.base + "/api/rules", timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        self.assertEqual(len(data["rules"]), len(rules.RULES))

    def test_form_fix_button(self):
        from urllib.parse import urlencode
        body = urlencode({"spec": META.read_text(encoding="utf-8"), "action": "fix"}).encode()
        status, _, page = self._post("/check", body, "application/x-www-form-urlencoded")
        self.assertEqual(status, 200)
        self.assertIn("Automatic fixes", page)


if __name__ == "__main__":
    unittest.main()
