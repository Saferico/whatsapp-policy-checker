"""Regression tests for the third review (1.1.1): PDF cost on big input, an appeal
letter that does not claim open problems were fixed, Arabic letter register, the
risk model's reading of 131049, and button label checks."""

from __future__ import annotations

import time
import unittest
from pathlib import Path

from wapc import appeal, engine, model, pdf, risk

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "samples" / "nile-home-bot.json"


def big_result():
    spec = {"templates": [
        {"name": f"T {i}", "category": "utility",
         "body": f"{{{{1}}}} {{{{3}}}} 50% off today only http://bit.ly/x{i}"}
        for i in range(1500)
    ]}
    return engine.check(model.Bot.from_dict(spec))


class PdfCostTests(unittest.TestCase):
    def test_big_input_is_fast_and_small(self):
        result = big_result()
        started = time.time()
        data = pdf.render_report(result, lang="ar")
        self.assertLess(time.time() - started, 6.0)
        self.assertLess(len(data), 1_000_000)

    def test_wrap_still_breaks_lines(self):
        doc = pdf.PDF()
        lines = doc.wrap("word " * 200, 10, 200)
        self.assertGreater(len(lines), 5)
        for line in lines:
            self.assertLessEqual(doc.font.text_width(line, 10), 200 + 0.01)


class AppealHonestyTests(unittest.TestCase):
    def test_open_findings_are_not_listed_as_changed(self):
        result = engine.check(model.load(SAMPLE))
        letter = appeal.build(result, appeal.AppealDetails(number="+1 202 555 0100"), lang="en")
        self.assertNotIn("## What we changed", letter)
        self.assertIn("## What we are fixing now", letter)

    def test_clean_check_says_what_changed(self):
        result = engine.check(model.Bot.from_dict({"business": {"profile": {"email": "a@b.example"}}, "flows": []}))
        letter = appeal.build(result, appeal.AppealDetails(number="x"), lang="en")
        self.assertIn("## What we changed", letter)

    def test_findings_are_grouped(self):
        letter = appeal.build(big_result(), appeal.AppealDetails(number="x"), lang="en")
        self.assertLess(len(letter.splitlines()), 120)
        self.assertIn("(1500×)", letter)

    def test_arabic_letter_is_formal(self):
        result = engine.check(model.load(SAMPLE))
        letter = appeal.build(result, appeal.AppealDetails(number="x"), lang="ar")
        for colloquial in ("بتاعنا", "اللي", "بنكتب", "مفيش", "عشان"):
            self.assertNotIn(colloquial, letter, colloquial)

    def test_appeal_pdf_is_fast(self):
        started = time.time()
        appeal.render_pdf(big_result(), appeal.AppealDetails(number="x"), lang="de")
        self.assertLess(time.time() - started, 4.0)


class RiskModelTests(unittest.TestCase):
    def test_frequency_cap_alone_is_yellow_not_red(self):
        model_ = risk.assess({"typed_sends": 100, "recipients": 100, "errors": {"131049": 5}})
        self.assertEqual(model_.quality, "yellow")

    def test_webhook_only_log_uses_message_count_for_reply_rate(self):
        model_ = risk.assess({"typed_sends": 0, "messages_out": 100, "messages_in": 1, "recipients": 50})
        self.assertTrue(any(name == "reply rate" for name, _ in model_.drivers))


class ButtonLabelTests(unittest.TestCase):
    def test_button_label_with_emoji_or_placeholder(self):
        result = engine.check(model.Bot.from_dict({"templates": [{
            "name": "a", "category": "marketing", "body": "New sofas are in store now.",
            "footer": "Reply STOP to opt out",
            "buttons": [{"type": "quick_reply", "text": "Shop 🔥 {{1}}"}]}]}))
        evidence = "\n".join(f.evidence for f in result.findings if f.rule_id == "template_format")
        self.assertIn("emoji", evidence)
        self.assertIn("placeholder", evidence)

    def test_plain_button_label_passes(self):
        result = engine.check(model.Bot.from_dict({"templates": [{
            "name": "a", "category": "marketing", "body": "New sofas are in store now.",
            "footer": "Reply STOP to opt out",
            "buttons": [{"type": "quick_reply", "text": "Stop promotions"}]}]}))
        self.assertFalse([f for f in result.findings if f.rule_id == "template_format"])


if __name__ == "__main__":
    unittest.main()
