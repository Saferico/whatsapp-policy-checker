"""The quality/limit model and the appeal letter."""

from __future__ import annotations

import unittest

from wapc import appeal, engine, model, risk

SUMMARY_CLEAN = {
    "typed_sends": 500, "recipients": 400, "messages_in": 180, "opt_outs": 0, "sends_after_opt_out": 0,
    "window_violations": 0, "marketing_recipients": 200, "marketing_recipients_never_wrote_in": 0,
    "errors": {},
}
SUMMARY_RED = {
    "typed_sends": 900, "recipients": 300, "opt_outs": 12, "sends_after_opt_out": 3,
    "window_violations": 4, "marketing_recipients": 250, "marketing_recipients_never_wrote_in": 200,
    "errors": {"131049": 40},
}


class RiskTests(unittest.TestCase):
    def test_clean_log_is_green_and_improving(self):
        found = risk.assess(SUMMARY_CLEAN)
        self.assertEqual(found.quality, "green")
        self.assertEqual(found.direction, "improving")

    def test_bad_log_is_red_with_drivers(self):
        found = risk.assess(SUMMARY_RED)
        self.assertEqual(found.quality, "red")
        self.assertEqual(found.limit, risk.TIERS[0])
        names = [name for name, _ in found.drivers]
        self.assertIn("opt-out ignored", names)
        self.assertIn("cold audience", names)

    def test_it_says_it_is_a_model(self):
        found = risk.assess(SUMMARY_RED).to_dict()
        self.assertEqual(found["kind"], "model")
        self.assertIn("not a Meta verdict", found["caveat"])
        self.assertIn("250", found["limits_url"] + " ".join(risk.TIERS))

    def test_spec_check_has_no_model(self):
        result = engine.check(model.load("samples/nile-home-bot.json"))
        self.assertIsNone(result.risk_model)

    def test_traffic_check_carries_the_model_in_json(self):
        from wapc import traffic

        log = traffic.load("samples/webhook-log.jsonl")
        result = engine.check_traffic(log)
        payload = result.to_dict()
        self.assertIn("risk_model", payload)
        self.assertEqual(payload["risk_model"]["kind"], "model")


class AppealTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = engine.check(model.load("samples/nile-home-bot.json"))
        cls.details = appeal.AppealDetails(
            number="+1 202 555 0100", waba_id="102290129340398", business="Nile Home",
            contact_email="care@nilehome.example", restricted_on="2026-12-18",
        )

    def test_english_letter_has_the_facts_and_the_links(self):
        letter = appeal.build(self.result, self.details, "en")
        self.assertIn("+1 202 555 0100", letter)
        self.assertIn("102290129340398", letter)
        self.assertIn("care@nilehome.example", letter)
        self.assertIn("whatsappbusiness.com/policy", letter)
        self.assertIn("policy-enforcement", letter)

    def test_arabic_letter_is_arabic(self):
        letter = appeal.build(self.result, self.details, "ar")
        self.assertIn("طلب مراجعة", letter)
        self.assertIn("+1 202 555 0100", letter)

    def test_every_language_has_its_own_letter(self):
        expected = {
            "en": "Appeal for review", "ar": "طلب مراجعة", "fr": "Demande de réexamen",
            "es": "Solicitud de revisión", "pt": "Pedido de revisão",
            "de": "Antrag auf Überprüfung", "tr": "inceleme talebi",
        }
        for lang, marker in expected.items():
            self.assertIn(marker, appeal.build(self.result, self.details, lang), lang)

    def test_unknown_language_falls_back_to_english(self):
        letter = appeal.build(self.result, self.details, "zz")
        self.assertIn("Appeal for review", letter)

    def test_letter_lists_every_blocking_finding(self):
        letter = appeal.build(self.result, self.details, "en")
        blocking = [f for f in self.result.findings if f.severity in {"critical", "high"}]
        self.assertTrue(blocking)
        self.assertIn("Appendix", letter)

    def test_pdf_letter_is_a_pdf(self):
        data = appeal.render_pdf(self.result, self.details, "en")
        self.assertTrue(data.startswith(b"%PDF-1.4"))


if __name__ == "__main__":
    unittest.main()
