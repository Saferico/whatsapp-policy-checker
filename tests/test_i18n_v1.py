"""Every rule and every UI string exists in all seven languages."""

from __future__ import annotations

import unittest

from wapc import engine, i18n, report
from wapc.model import Bot
from wapc.rules import RULES
from wapc.traffic_rules import TRAFFIC_RULES

SPEC = {
    "business": {"name": "Shop", "profile": {"website": "https://shop.example"}},
    "messages": [{"text": "You have won a prize, send your bank details."}],
}


class LanguageCoverageTests(unittest.TestCase):
    def test_every_rule_has_a_title_and_fix_in_every_language(self):
        for lang in i18n.LANGS:
            if lang == "en":
                continue
            table = i18n.RULES_BY_LANG[lang]
            missing = [rule.id for rule in RULES if rule.id not in table]
            self.assertEqual(missing, [], f"{lang}: rules with no wording")
            for rule_id, (title, fix) in table.items():
                self.assertTrue(title.strip(), f"{lang}: {rule_id} has an empty title")
                self.assertTrue(fix.strip(), f"{lang}: {rule_id} has an empty fix")

    def test_every_ui_key_exists_in_every_language(self):
        keys = {"title", "score", "grade", "where", "found", "policy", "fix", "note", "templates",
                "template", "declared", "predicted", "verdict", "pass", "warn", "fail",
                "no_findings", "summary_doc", "traffic", "disclaimer"}
        for lang in i18n.LANGS:
            if lang == "en":
                continue
            missing = sorted(keys - set(i18n.UI_BY_LANG[lang]))
            self.assertEqual(missing, [], f"{lang}: missing UI keys")

    def test_every_severity_and_risk_line_exists(self):
        for lang in i18n.LANGS:
            if lang == "en":
                continue
            self.assertEqual(set(i18n.SEVERITY_BY_LANG[lang]), {"critical", "high", "medium", "low"})
            self.assertEqual(
                set(i18n.RISK_BY_LANG[lang]), {"critical", "high", "medium", "low", "none"}
            )

    def test_unknown_language_falls_back_to_english(self):
        self.assertEqual(i18n.ui("score", "zz", "Score"), "Score")
        self.assertEqual(i18n.rule_text("opt_in_missing", "T", "F", "zz"), ("T", "F"))


class RenderTests(unittest.TestCase):
    def test_html_in_each_language_marks_its_language(self):
        result = engine.check(Bot.from_dict(SPEC))
        for lang in i18n.LANGS:
            page = report.to_html(result, lang=lang)
            self.assertIn(f'<html lang="{lang}"', page)
            if lang in i18n.RTL:
                self.assertIn('dir="rtl"', page)

    def test_german_report_uses_german_wording(self):
        result = engine.check(Bot.from_dict(SPEC))
        page = report.to_html(result, lang="de")
        self.assertIn("Korrektur", page)
        self.assertIn(i18n.RULES_BY_LANG["de"]["spam_fraud"][1][:20], page)

    def test_every_language_renders_without_error_on_the_sample(self):
        from wapc import model

        bot = model.load("samples/nile-home-bot.json")
        result = engine.check(bot)
        for lang in i18n.LANGS:
            page = report.to_html(result, lang=lang)
            self.assertGreater(len(page), 5000, lang)


if __name__ == "__main__":
    unittest.main()
