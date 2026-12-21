"""The guided web UI and its document endpoints."""

from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from wapc import server

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "nile-home-bot.json"


class WebUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = server._Server(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=10) as resp:
            return resp.status, resp.read()

    def _post(self, path, payload, as_bytes=False):
        body = json.dumps(payload).encode()
        req = urllib.request.Request(self.base + path, data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as err:
            return err.code, err.read()

    def test_page_has_the_wizard_in_every_language(self):
        for lang in ("en", "ar", "fr", "es", "pt", "de", "tr"):
            status, body = self._get(f"/?lang={lang}")
            self.assertEqual(status, 200)
            text = body.decode()
            self.assertIn(f'<html lang="{lang}"', text)
            self.assertIn('id="spec"', text)
            self.assertIn("api/check", text)
            if lang == "ar":
                self.assertIn('dir="rtl"', text)

    def test_page_is_scriptable_under_its_own_csp(self):
        with urllib.request.urlopen(self.base + "/", timeout=10) as resp:
            csp = resp.headers["Content-Security-Policy"]
        self.assertIn("script-src 'unsafe-inline'", csp)
        self.assertIn("frame-ancestors 'none'", csp)

    def test_pdf_endpoint_returns_a_pdf(self):
        status, body = self._post("/api/pdf", {"spec": SAMPLE.read_text(), "lang": "en"})
        self.assertEqual(status, 200)
        self.assertTrue(body.startswith(b"%PDF"))

    def test_appeal_endpoint_returns_markdown(self):
        status, body = self._post("/api/appeal", {"spec": SAMPLE.read_text(), "lang": "en",
                                                  "number": "+1 202 555 0100"})
        self.assertEqual(status, 200)
        self.assertIn(b"Appeal for review", body)
        self.assertIn(b"+1 202 555 0100", body)

    def test_appeal_pdf(self):
        status, body = self._post("/api/appeal", {"spec": SAMPLE.read_text(), "lang": "ar",
                                                  "number": "+1 202 555 0100", "format": "pdf"})
        self.assertEqual(status, 200)
        self.assertTrue(body.startswith(b"%PDF"))

    def test_empty_spec_is_a_400(self):
        status, _ = self._post("/api/pdf", {"spec": ""})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
