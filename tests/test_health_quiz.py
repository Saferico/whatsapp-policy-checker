"""wapc health (Meta's account webhooks) and wapc quiz (the questionnaire)."""

from __future__ import annotations

import io
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

from wapc import cli, engine, health, model, quiz, server

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "samples" / "health-webhooks.jsonl"
NOW = int(datetime(2026, 12, 22, tzinfo=timezone.utc).timestamp())


def hook(field, value, time=NOW - 3600):
    return {"object": "whatsapp_business_account",
            "entry": [{"id": "0", "time": time, "changes": [{"field": field, "value": value}]}]}


def run(*payloads, now=NOW):
    return health.run("\n".join(json.dumps(p) for p in payloads), now=now)


class HealthTests(unittest.TestCase):
    def test_sample_log(self):
        result = health.load(LOG, now=NOW)
        self.assertEqual(result.account_state, "restricted")
        self.assertEqual(result.worst, "critical")
        kinds = {a.kind for a in result.active}
        self.assertTrue({"restriction", "template_status", "template_quality", "category_change",
                         "limit_down", "alert"} <= kinds)

    def test_restriction_expires(self):
        value = {"event": "ACCOUNT_RESTRICTION", "restriction_info": [
            {"restriction_type": "RESTRICTED_BIZ_INITIATED_MESSAGING", "expiration": NOW - 60}]}
        result = run(hook("account_update", value))
        self.assertEqual(result.active, [])
        self.assertEqual(len(result.alerts), 1)

    def test_reinstate_closes_a_ban(self):
        ban = hook("account_update", {"event": "DISABLED_UPDATE",
                                      "ban_info": {"waba_ban_state": "DISABLE", "waba_ban_date": "December 1, 2026"}},
                   time=NOW - 7200)
        back = hook("account_update", {"event": "DISABLED_UPDATE", "ban_info": {"waba_ban_state": "REINSTATE"}})
        self.assertEqual(run(ban).account_state, "disabled")
        result = run(ban, back)
        self.assertEqual(result.account_state, "ok")
        self.assertEqual(result.active, [])

    def test_quality_recovery_closes_the_alert(self):
        red = hook("message_template_quality_update", {"previous_quality_score": "GREEN", "new_quality_score": "RED",
                                                       "message_template_name": "promo", "message_template_language": "en"},
                   time=NOW - 7200)
        green = hook("message_template_quality_update", {"previous_quality_score": "RED", "new_quality_score": "GREEN",
                                                         "message_template_name": "promo", "message_template_language": "en"})
        self.assertEqual(run(red).worst, "high")
        result = run(red, green)
        self.assertEqual(result.worst, "ok")
        self.assertEqual(result.templates["promo [en]"]["quality"], "GREEN")

    def test_template_unpaused_closes_the_pause(self):
        name = {"message_template_name": "promo", "message_template_language": "en"}
        paused = hook("message_template_status_update", {"event": "PAUSED", **name}, time=NOW - 7200)
        back = hook("message_template_status_update", {"event": "APPROVED", **name})
        self.assertEqual(run(paused, back).active, [])

    def test_violation_and_alerts(self):
        result = run(hook("account_update", {"event": "ACCOUNT_VIOLATION", "violation_info": {"violation_type": "ADULT"}}),
                     hook("account_alerts", {"entity_type": "BUSINESS", "entity_id": "1", "alert_info": {
                         "alert_severity": "CRITICAL", "alert_status": "ACTIVE",
                         "alert_type": "INCREASED_CAPABILITIES_ELIGIBILITY_FAILED"}}))
        self.assertEqual([a.severity for a in result.active], ["high", "high"])

    def test_category_change_lifecycle(self):
        name = {"message_template_name": "order_followup", "message_template_language": "en"}
        soon = hook("template_category_update", {"new_category": "UTILITY", "correct_category": "MARKETING",
                                                 "category_update_timestamp": NOW + 86400, **name}, time=NOW - 7200)
        done = hook("template_category_update", {"previous_category": "UTILITY", "new_category": "MARKETING", **name})
        self.assertEqual(run(soon).active[0].kind, "category_change")
        result = run(soon, done)
        self.assertEqual(result.active, [])
        self.assertEqual(result.templates["order_followup [en]"]["category"], "MARKETING")

    def test_no_health_events_is_an_error(self):
        with self.assertRaises(health.HealthError):
            health.run(json.dumps(hook("messages", {"messages": []})))
        with self.assertRaises(health.HealthError):
            health.run("")

    def test_bad_values_do_not_crash(self):
        result = run(hook("account_update", {"event": "ACCOUNT_RESTRICTION", "restriction_info": "x"}),
                     hook("account_update", {"event": "DISABLED_UPDATE", "ban_info": None}),
                     hook("phone_number_quality_update", {"current_limit": 5}),
                     hook("account_alerts", {"alert_info": []}))
        self.assertIsInstance(health.to_text(result), str)

    def test_cli_exit_codes(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["health", str(LOG)]), 1)
        quiet = hook("message_template_quality_update", {"previous_quality_score": "RED", "new_quality_score": "GREEN",
                                                         "message_template_name": "a"})
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump(quiet, handle)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli.main(["health", handle.name, "--json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["worst"], "ok")
        with redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["health", str(ROOT / "README.md")]), 2)


GOOD = {"business": "Nile Home", "country": "EG", "offer": "home furniture", "sender": "cloud_api",
        "first_contact": "yes", "numbers": "whatsapp_opt_in", "audience": "800", "promo": "yes", "stop": "yes",
        "late_text": "no", "human": "yes", "sensitive": "none", "privacy": "yes",
        "contact": "care@nilehome.example"}


def findings(answers):
    spec = quiz.build_spec(answers)
    return {f.rule_id for f in engine.check(model.Bot.from_dict(spec, source="quiz")).findings}


class QuizTests(unittest.TestCase):
    def test_a_careful_business_gets_a_clean_report(self):
        self.assertEqual(findings(GOOD), set())

    def test_each_risky_answer_raises_its_rule(self):
        cases = {
            ("numbers", "purchased"): "opt_in_missing",
            ("numbers", "customers"): "opt_in_missing",
            ("stop", "no"): "opt_out_missing",
            ("late_text", "yes"): "freeform_outside_window",
            ("human", "no"): "escalation_missing",
            ("sensitive", "card"): "payment_data",
            ("sensitive", "id"): "id_data",
            ("privacy", "no"): "privacy_policy",
            ("sender", "unofficial"): "unofficial_client",
        }
        for (key, value), rule in cases.items():
            with self.subTest(key=key, value=value):
                self.assertIn(rule, findings({**GOOD, key: value}))

    def test_follow_up_questions_are_skipped_when_they_do_not_apply(self):
        answers = {k: v for k, v in GOOD.items() if k not in {"numbers", "audience", "promo"}}
        answers["first_contact"] = "no"
        spec = quiz.build_spec(answers)
        self.assertEqual([f["id"] for f in spec["flows"]], ["inbound", "stop"])

    def test_arabic_and_numbered_answers(self):
        answers = {**GOOD, "first_contact": "نعم", "sender": "1", "numbers": "1"}
        self.assertEqual(quiz.normalise(answers)["sender"], "cloud_api")
        self.assertEqual(quiz.normalise(answers)["first_contact"], "yes")

    def test_missing_or_bad_answer(self):
        with self.assertRaises(quiz.QuizError):
            quiz.build_spec({"business": "X"})
        with self.assertRaises(quiz.QuizError):
            quiz.build_spec({**GOOD, "stop": "maybe"})
        with self.assertRaises(quiz.QuizError):
            quiz.build_spec(["not", "a", "dict"])

    def test_terminal_ask(self):
        replies = iter(["Nile Home", "EG", "sofas", "9", "1", "yes", "1", "", "no", "yes", "no", "yes", "1",
                        "yes", "", ""])
        printed = []
        answers = quiz.ask(input_fn=lambda _: next(replies), print_fn=printed.append)
        self.assertEqual(answers["sender"], "cloud_api")
        self.assertNotIn("audience", answers)
        self.assertTrue(any("one of" in line for line in printed))  # "9" was refused and asked again
        self.assertIsInstance(quiz.build_spec(answers), dict)

    def test_cli_with_answers_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "answers.json"
            path.write_text(json.dumps({**GOOD, "stop": "no"}), encoding="utf-8")
            spec_path = Path(folder) / "spec.json"
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                code = cli.main(["quiz", "--answers", str(path), "--save-spec", str(spec_path),
                                 "--json", "--fail-on", "critical"])
            self.assertEqual(code, 1)
            self.assertIn("opt_out_missing", out.getvalue())
            self.assertTrue(json.loads(spec_path.read_text())["_from_questionnaire"])


class QuizHealthServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = server._Server(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _request(self, path, body=None, content_type="application/json"):
        req = urllib.request.Request(self.base + path, data=body, method="POST" if body is not None else "GET",
                                     headers={"Content-Type": content_type})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as err:
            return err.code, err.read().decode()

    def test_quiz_page_in_both_languages(self):
        for lang in ("en", "ar", "fr"):
            status, text = self._request(f"/quiz?lang={lang}")
            self.assertEqual(status, 200)
            self.assertIn('name="first_contact"', text)
        self.assertIn('dir="rtl"', self._request("/quiz?lang=ar")[1])

    def test_quiz_form_posts_to_a_report(self):
        status, text = self._request("/quiz", urllib.parse.urlencode({**GOOD, "lang": "en", "stop": "no"}).encode(),
                                     "application/x-www-form-urlencoded")
        self.assertEqual(status, 200)
        self.assertIn("_from_questionnaire", text)
        status, text = self._request("/quiz", b"lang=ar&business=X", "application/x-www-form-urlencoded")
        self.assertEqual(status, 400)

    def test_quiz_api(self):
        status, text = self._request("/api/quiz")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(text)["questions"]), len(quiz.QUESTIONS))
        status, text = self._request("/api/quiz", json.dumps({"answers": GOOD}).encode())
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(text)["findings"], [])

    def test_health_api_takes_jsonl_and_wrapped(self):
        status, text = self._request("/api/health", LOG.read_bytes())
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(text)["events_read"], 7)
        first = json.loads(LOG.read_text().splitlines()[0])
        status, text = self._request("/api/health", json.dumps({"log": first}).encode())
        self.assertEqual(status, 200)
        status, _ = self._request("/api/health", b'{"hello": 1}')
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
