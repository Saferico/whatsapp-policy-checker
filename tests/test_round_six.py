"""1.4: the template editor, Hindi copy rules, account health in the web UI, sheets in and out of fix."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from wapc import cli, editor, engine, model, server

ROOT = Path(__file__).resolve().parent.parent


class EditorTests(unittest.TestCase):
    def test_record_from_fields(self):
        record = editor.template_record({**editor.STARTER, "buttons": "Track=https://x.example/t\nCall=+12025550101\nCopy code\nYes",
                                         "category": "nonsense"})
        self.assertEqual(record["category"], "marketing")
        self.assertEqual([b["type"] for b in record["buttons"]], ["url", "phone_number", "copy_code", "quick_reply"])
        self.assertEqual(record["examples"], ["Mona", "1042", "Thursday"])
        with self.assertRaises(model.SpecError):
            editor.template_record(["not", "fields"])

    def test_meta_payload_shape(self):
        record = editor.template_record({**editor.STARTER, "header": "Order {{1}} update", "footer": "Nile Home",
                                         "examples": "1042|Mona|1042|Thursday"})
        payload = editor.meta_payload(record)
        self.assertEqual(payload["category"], "UTILITY")
        kinds = [c["type"] for c in payload["components"]]
        self.assertEqual(kinds, ["HEADER", "BODY", "FOOTER", "BUTTONS"])
        self.assertEqual(payload["components"][0]["example"], {"header_text": ["1042"]})
        self.assertEqual(payload["components"][1]["example"], {"body_text": [["Mona", "1042", "Thursday"]]})
        # The payload reads back through the tool's own Meta-format parser with no format findings.
        bot = model.Bot.from_dict({"templates": [payload]}, source="meta")
        rules = {f.rule_id for f in engine.check(bot).findings}
        self.assertFalse(rules & {"template_variables", "template_limits", "template_format"})

    def test_auth_payload_uses_an_otp_button(self):
        record = editor.template_record({"name": "login", "category": "authentication",
                                         "body": "{{1}} is your verification code.", "buttons": "Copy code",
                                         "examples": "483920"})
        buttons = editor.meta_payload(record)["components"][-1]["buttons"]
        self.assertEqual(buttons, [{"type": "OTP", "otp_type": "COPY_CODE"}])

    def test_review_gives_forecast_findings_and_a_rewrite(self):
        good = editor.review(editor.STARTER)
        self.assertEqual(good["assessment"]["verdict"], "pass")
        self.assertEqual(good["findings"], [])
        bad = editor.review({**editor.STARTER, "body": "{{1}} {{3}} SHOP NOW 50% off", "examples": "a|b"}, "ar")
        self.assertEqual(bad["assessment"]["verdict"], "fail")
        self.assertEqual(bad["assessment"]["likely_meta_reason"], "INVALID_FORMAT")
        self.assertIsNotNone(bad["rewrite"])
        self.assertTrue(any("\u0600" <= ch <= "\u06ff" for f in bad["findings"] for ch in f["title"]))

    def test_template_only_check_does_not_claim_the_bot_lacks_stop(self):
        result = editor.review({**editor.STARTER, "category": "marketing",
                                "body": "Hi {{1}}, new sofas are in at Nile Home.", "examples": "Mona"})
        self.assertNotIn("opt_out_missing", [f["rule"] for f in result["findings"]])

    def test_page_in_every_language(self):
        for lang in ("en", "ar", "fr", "es", "pt", "de", "tr"):
            page = editor.page(lang)
            self.assertIn('id="phone"', page)
            self.assertIn("/api/editor", page)
        self.assertIn('dir="rtl"', editor.page("ar"))
        self.assertNotIn("<script>alert", editor.page("en"))


def hindi(body, category="utility"):
    data = {"templates": [{"name": "t", "language": "hi", "category": category,
                           "components": [{"type": "BODY", "text": body, "example": {"body_text": [["a", "b", "c"]]}}]}]}
    result = engine.check(model.Bot.from_dict(data, source="test"))
    return {f.rule_id for f in result.findings}, result.template_assessments[0]


class HindiTests(unittest.TestCase):
    def test_clean_order_update(self):
        rules, assessment = hindi("नमस्ते {{1}}, आपका ऑर्डर {{2}} भेज दिया गया है और {{3}} को पहुंचेगा।")
        self.assertEqual(rules, set())
        self.assertEqual(assessment.predicted_category, "utility")

    def test_selling_utility_moves_to_marketing(self):
        _, assessment = hindi("नमस्ते {{1}}, इस हफ्ते सभी सोफे पर 50% छूट! अभी खरीदें।")
        self.assertEqual(assessment.predicted_category, "marketing")

    def test_scam_threat_and_identifiers(self):
        self.assertIn("spam_fraud", hindi("{{1}} आपने जीता इनाम! अपनी बैंक डिटेल भेजें और ओटीपी बताएं।", "marketing")[0])
        self.assertIn("threatening_content", hindi("नमस्ते {{1}}, बकाया {{2}} आज जमा करें वरना कानूनी कार्रवाई होगी।")[0])
        self.assertIn("payment_data", hindi("नमस्ते {{1}}, ऑर्डर {{2}} के लिए अपना पूरा कार्ड नंबर और सीवीवी भेजें।")[0])
        self.assertIn("id_data", hindi("नमस्ते {{1}}, ऑर्डर {{2}} के लिए आधार कार्ड की फोटो भेजें।")[0])
        self.assertNotIn("payment_data", hindi("नमस्ते {{1}}, ऑर्डर {{2}} के लिए कार्ड नंबर के आखिरी 4 अंक भेजें।")[0])

    def test_hindi_stop_line_counts(self):
        rules, _ = hindi("नमस्ते {{1}}, नए ऑफर देखें। बंद करने के लिए STOP भेजें।", "marketing")
        self.assertNotIn("template_opt_out_hint", rules)


class SheetFixTests(unittest.TestCase):
    def test_fix_writes_a_sheet_back(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(cli.main(["fix", str(ROOT / "samples" / "templates.csv")]), 0)
        sheet = out.getvalue()
        self.assertTrue(sheet.startswith("name,language,category"))
        again = model.templates_from_csv(sheet)
        by_name = {t["name"]: t for t in again["templates"]}
        self.assertEqual(by_name["spring_sale"]["category"], "marketing")
        self.assertTrue(by_name["login_code"]["body"].startswith("{{1}}"))  # Meta's auth text is left alone
        self.assertEqual(by_name["order_shipped"]["buttons"][0]["url"], "https://nilehome.example/track")

    def test_round_trip(self):
        data = model.templates_from_csv((ROOT / "samples" / "templates.csv").read_text(encoding="utf-8"))
        back = model.templates_from_csv(model.templates_to_csv(data))
        self.assertEqual([t["body"] for t in back["templates"]], [t["body"] for t in data["templates"]])

    def test_cli_module_runs_directly(self):
        done = subprocess.run([sys.executable, "-m", "wapc.cli", "--version"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("wa-policy-check", done.stdout)


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = server._Server(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _req(self, path, body=None, ctype="application/json"):
        req = urllib.request.Request(self.base + path, data=body, method="POST" if body is not None else "GET",
                                     headers={"Content-Type": ctype})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as err:
            return err.code, err.read().decode()

    def test_editor_page_and_api(self):
        status, page = self._req("/editor?lang=ar")
        self.assertEqual(status, 200)
        self.assertIn('id="phone"', page)
        status, text = self._req("/api/editor", json.dumps({"fields": editor.STARTER, "lang": "en"}).encode())
        self.assertEqual(status, 200)
        data = json.loads(text)
        self.assertEqual(data["assessment"]["verdict"], "pass")
        self.assertEqual(data["meta_payload"]["name"], "order_shipped")
        status, _ = self._req("/api/editor", json.dumps({"fields": "x"}).encode())
        self.assertEqual(status, 400)
        self.assertIn("/editor?lang=", self._req("/")[1])

    def test_account_events_pasted_in_the_checker(self):
        log = (ROOT / "samples" / "health-webhooks.jsonl").read_text(encoding="utf-8")
        status, text = self._req("/api/check", json.dumps({"spec": log}).encode())
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(text)["tool"], "wa-policy-check health")
        status, page = self._req("/check", urllib.parse.urlencode({"spec": log, "lang": "en"}).encode(),
                                 "application/x-www-form-urlencoded")
        self.assertEqual(status, 200)
        self.assertIn("Open now", page)

    def test_sheet_pasted_in_the_checker(self):
        sheet = (ROOT / "samples" / "templates.csv").read_text(encoding="utf-8")
        status, text = self._req("/api/check", json.dumps({"spec": sheet}).encode())
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(text)["templates"]), 5)


if __name__ == "__main__":
    unittest.main()
