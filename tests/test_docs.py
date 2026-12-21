"""The README must agree with the code. This test is the one that catches drift."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from wapc import appeal, i18n
from wapc.rules import RULES
from wapc.traffic_rules import TRAFFIC_RULES

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
CATALOGUE = (ROOT / "docs" / "rule-catalogue.md").read_text(encoding="utf-8")


class ReadmeMatchesCodeTests(unittest.TestCase):
    def test_rule_counts_in_the_readme_are_the_real_ones(self):
        total = len(RULES) + len(TRAFFIC_RULES)
        self.assertIn(f"Runs {total} rules", README)
        self.assertIn(f"{len(RULES)} copy rules and {len(TRAFFIC_RULES)} traffic rules", CATALOGUE)

    def test_no_stale_rule_count_anywhere_in_the_readme(self):
        stated = {int(number) for number in re.findall(r"(\d+)\s+rules\b", README)}
        real = {len(RULES), len(TRAFFIC_RULES), len(RULES) + len(TRAFFIC_RULES)}
        self.assertEqual(stated - real, set(), "the README states a rule count the code does not have")

    def test_every_language_the_tool_speaks_is_in_the_readme(self):
        for code in i18n.LANGS:
            self.assertIn(code, README, f"language {code} is not mentioned in the README")

    def test_the_readme_does_not_claim_fewer_appeal_languages_than_exist(self):
        self.assertNotIn("English and\n  Arabic, with the clause", README)
        self.assertEqual(set(appeal.LETTER_LANGS), set(i18n.LANGS))

    def test_every_screenshot_in_the_readme_exists(self):
        for path in re.findall(r"\]\((docs/[^)]+)\)", README):
            self.assertTrue((ROOT / path).is_file(), f"{path} is linked but missing")

    def test_no_orphan_screenshots(self):
        referenced = set(re.findall(r"\]\((docs/[^)]+\.png)\)", README))
        on_disk = {f"docs/{path.name}" for path in (ROOT / "docs").glob("*.png")}
        self.assertEqual(on_disk - referenced, set(), "a screenshot is committed but never shown")

    def test_the_language_list_in_the_action_matches_the_code(self):
        action = (ROOT / "action.yml").read_text(encoding="utf-8")
        self.assertIn("en, ar, fr, es, pt, de, tr", action)


class ClaimsTests(unittest.TestCase):
    def test_sarif_is_valid_sarif(self):
        import json

        from wapc import engine, model, report

        result = engine.check(model.load("samples/nile-home-bot.json"))
        data = json.loads(report.to_sarif(result))
        self.assertEqual(data["version"], "2.1.0")
        self.assertIn("$schema", data)
        run = data["runs"][0]
        self.assertTrue(run["tool"]["driver"]["rules"])
        self.assertTrue(run["results"])
        for finding in run["results"]:
            self.assertIn(finding["level"], {"error", "warning", "note"})
            self.assertTrue(finding["message"]["text"])
            self.assertTrue(finding["locations"][0]["physicalLocation"]["artifactLocation"]["uri"])
            self.assertIn(finding["ruleId"], {rule["id"] for rule in run["tool"]["driver"]["rules"]})


if __name__ == "__main__":
    unittest.main()
