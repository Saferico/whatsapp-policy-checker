"""1.5: carousel and limited-time offer templates, media samples, and the live webhook receiver."""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from wapc import cli, engine, model, receiver, server

ROOT = Path(__file__).resolve().parent.parent
RICH = ROOT / "samples" / "rich-templates.json"


def findings_for(name):
    bot = model.load(RICH)
    result = engine.check(bot)
    return {f.rule_id: f for f in result.findings if f'"{name}"' in f.location}, \
        {a.name: a for a in result.template_assessments}[name]


class CarouselTests(unittest.TestCase):
    def test_good_carousel_passes(self):
        rules, assessment = findings_for("winter_collection")
        self.assertEqual(rules, {})
        self.assertEqual(assessment.verdict, "pass")
        bot = model.load(RICH)
        template = bot.template("winter_collection")
        self.assertTrue(template.carousel)
        self.assertEqual(len(template.cards), 2)
        self.assertIn("Aswan", template.all_text())

    def test_broken_carousel(self):
        rules, assessment = findings_for("broken_carousel")
        evidence = rules["template_carousel"].evidence
        for part in ("2 to 10", "marketing only", "image or a video", "over 25 characters", "at the end of the URL"):
            self.assertIn(part, evidence)
        self.assertEqual(assessment.verdict, "fail")
        self.assertEqual(assessment.likely_reason, "INVALID_FORMAT")

    def test_mismatched_cards(self):
        card = lambda body, buttons: {"components": [  # noqa: E731
            {"type": "HEADER", "format": "IMAGE", "example": {"header_handle": ["h"]}},
            *([{"type": "BODY", "text": body}] if body else []),
            {"type": "BUTTONS", "buttons": buttons}]}
        data = {"templates": [{"name": "c", "language": "en", "category": "MARKETING", "components": [
            {"type": "BODY", "text": "Hi {{1}}, see what is new this week.", "example": {"body_text": [["Mona"]]}},
            {"type": "CAROUSEL", "cards": [card("x" * 161, [{"type": "URL", "text": "See", "url": "https://a.example"}]),
                                           card("", [{"type": "QUICK_REPLY", "text": "More"},
                                                     {"type": "QUICK_REPLY", "text": "Stop"},
                                                     {"type": "COPY_CODE", "example": "X"}])]}]}]}
        result = engine.check(model.Bot.from_dict(data, source="t"))
        evidence = next(f.evidence for f in result.findings if f.rule_id == "template_carousel")
        for part in ("same components", "same buttons", "limit is 160", "3 buttons", "copy_code button"):
            self.assertIn(part, evidence)

    def test_scam_in_a_card_is_found(self):
        data = json.loads(RICH.read_text(encoding="utf-8"))
        data["data"][0]["components"][1]["cards"][0]["components"][1]["text"] = "Your parcel is held. Pay the customs fee today."
        result = engine.check(model.Bot.from_dict(data, source="t"))
        self.assertTrue(any(f.rule_id == "spam_fraud" and "card 1" in f.location for f in result.findings))


class OfferTests(unittest.TestCase):
    def test_good_offer(self):
        rules, assessment = findings_for("flash_offer")
        self.assertNotIn("template_offer", rules)
        self.assertNotEqual(assessment.verdict, "fail")
        # an offer takes no footer and no quick reply, so the stop hint points at the body
        self.assertIn("End the body", rules["template_opt_out_hint"].fix)

    def test_broken_offer(self):
        rules, _ = findings_for("broken_offer")
        evidence = rules["template_offer"].evidence
        for part in ("marketing only", "footer", "limit is 16", "over 15 characters"):
            self.assertIn(part, evidence)


class MediaSampleTests(unittest.TestCase):
    def _check(self, header, category="MARKETING"):
        data = {"templates": [{"name": "m", "language": "en", "category": category, "components": [
            header, {"type": "BODY", "text": "Hi {{1}}, your order {{2}} is ready.", "example": {"body_text": [["a", "b"]]}}]}]}
        return engine.check(model.Bot.from_dict(data, source="t")).findings

    def test_media_header_without_a_handle(self):
        found = self._check({"type": "HEADER", "format": "IMAGE"})
        self.assertTrue(any("no sample file" in f.title for f in found))
        found = self._check({"type": "HEADER", "format": "IMAGE", "example": {"header_handle": ["4::x"]}})
        self.assertFalse(any("no sample file" in f.title for f in found))

    def test_location_header_in_authentication(self):
        found = self._check({"type": "HEADER", "format": "LOCATION"}, "AUTHENTICATION")
        self.assertTrue(any("location header" in f.evidence for f in found))


SECRET, TOKEN = "app-secret", "verify-me"


def sign(body: bytes) -> str:
    return "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()


class ReceiverUnitTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.config = receiver.Config(log_path=Path(self.dir.name) / "hooks.jsonl", app_secret=SECRET, verify_token=TOKEN)

    def tearDown(self):
        self.dir.cleanup()

    def test_subscription_check(self):
        ok = {"hub.mode": ["subscribe"], "hub.verify_token": [TOKEN], "hub.challenge": ["1158201444"]}
        self.assertEqual(receiver.verify_subscription(self.config, ok), "1158201444")
        self.assertIsNone(receiver.verify_subscription(self.config, {**ok, "hub.verify_token": ["no"]}))
        self.assertIsNone(receiver.verify_subscription(self.config, {**ok, "hub.challenge": ["<script>"]}))

    def test_signature(self):
        body = b'{"entry": []}'
        self.assertTrue(receiver.signature_ok(self.config, body, sign(body)))
        self.assertFalse(receiver.signature_ok(self.config, body + b" ", sign(body)))
        self.assertFalse(receiver.signature_ok(self.config, body, ""))

    def test_append_and_cap(self):
        self.assertEqual(receiver.append(self.config, b'{"entry": []}'), (200, "ok"))
        self.assertEqual(receiver.append(self.config, b"not json")[0], 400)
        self.assertEqual(receiver.append(self.config, b"[1, 2]")[0], 400)
        with mock.patch.object(receiver, "MAX_LOG_BYTES", 10):
            self.assertEqual(receiver.append(self.config, b'{"entry": []}'), (200, "log full"))
        self.assertEqual(self.config.log_path.read_text().count("\n"), 1)

    def test_dashboard_access(self):
        self.assertTrue(receiver.dashboard_allowed(self.config, "127.0.0.1", {}))
        self.assertFalse(receiver.dashboard_allowed(self.config, "203.0.113.9", {}))
        self.config.dashboard_token = "dash"
        self.assertFalse(receiver.dashboard_allowed(self.config, "127.0.0.1", {}))
        self.assertTrue(receiver.dashboard_allowed(self.config, "203.0.113.9", {"token": ["dash"]}))

    def test_config_needs_the_secrets(self):
        with mock.patch.dict(os.environ, {"WAPC_APP_SECRET": "", "WAPC_VERIFY_TOKEN": ""}):
            with self.assertRaises(receiver.ReceiverError):
                receiver.Config.from_env(str(self.config.log_path))
            with redirect_stderr(io.StringIO()):
                self.assertEqual(cli.main(["serve", "--port", "0", "--webhook-log", str(self.config.log_path)]), 2)


class ReceiverServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.httpd = server._Server(("127.0.0.1", 0), server.Handler)
        cls.httpd.receiver = receiver.Config(log_path=Path(cls.dir.name) / "hooks.jsonl",
                                             app_secret=SECRET, verify_token=TOKEN)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.dir.cleanup()

    def _req(self, path, body=None, headers=None):
        req = urllib.request.Request(self.base + path, data=body, method="POST" if body is not None else "GET",
                                     headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as err:
            return err.code, err.read().decode()

    def test_end_to_end(self):
        status, text = self._req("/webhook?hub.mode=subscribe&hub.verify_token=verify-me&hub.challenge=42")
        self.assertEqual((status, text), (200, "42"))
        for line in (ROOT / "samples" / "health-webhooks.jsonl").read_text(encoding="utf-8").splitlines():
            body = line.encode()
            self.assertEqual(self._req("/webhook", body, {"X-Hub-Signature-256": sign(body)})[0], 200)
        self.assertEqual(self._req("/webhook", b"{}", {"X-Hub-Signature-256": "sha256=00"})[0], 401)
        status, page = self._req("/dashboard")
        self.assertEqual(status, 200)
        self.assertIn("7 payloads", page)
        self.assertIn("RESTRICTED", page.upper())

    def test_receiver_off_by_default(self):
        httpd = server._Server(("127.0.0.1", 0), server.Handler)
        base = f"http://127.0.0.1:{httpd.server_address[1]}"
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            for path in ("/webhook", "/dashboard"):
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(base + path, timeout=10)
                self.assertEqual(ctx.exception.code, 404)
        finally:
            httpd.shutdown()
            httpd.server_close()


if __name__ == "__main__":
    unittest.main()
