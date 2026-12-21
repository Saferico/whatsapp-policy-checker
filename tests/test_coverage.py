"""Coverage: every section of the policy has a rule, and the catalogue is current."""

from __future__ import annotations

import unittest
from pathlib import Path

from wapc import catalogue, policy
from wapc.rules import RULES
from wapc.traffic_rules import TRAFFIC_RULES

ROOT = Path(__file__).resolve().parent.parent


class CoverageTests(unittest.TestCase):
    def test_every_policy_section_has_a_rule(self):
        grouped = catalogue.section_rules()
        missing = [
            section
            for section in policy.SECTION_ORDER
            if section not in policy.WORKFLOW_SECTIONS and not grouped.get(section)
        ]
        self.assertEqual(missing, [], "policy sections with no rule behind them")

    def test_every_clause_is_cited_by_a_rule(self):
        cited = set()
        for keys in catalogue.rule_clauses().values():
            cited.update(keys)
        uncited = sorted(set(policy.CLAUSES) - cited)
        # The suspension clause is a procedure, answered by the appeal generator.
        self.assertEqual(uncited, ["suspension"] if "suspension" in uncited else [])

    def test_rule_ids_are_unique(self):
        ids = [rule.id for rule in RULES] + [rule.id for rule in TRAFFIC_RULES]
        self.assertEqual(len(ids), len(set(ids)))

    def test_catalogue_file_is_current(self):
        on_disk = (ROOT / "docs" / "rule-catalogue.md").read_text(encoding="utf-8")
        self.assertEqual(
            on_disk,
            catalogue.render(),
            "docs/rule-catalogue.md is stale: run python3 scripts/gen_catalogue.py",
        )

    def test_static_catalogue_page_is_current(self):
        on_disk = (ROOT / "docs" / "rule-catalogue.html").read_text(encoding="utf-8")
        self.assertEqual(
            on_disk,
            catalogue.render_html(),
            "docs/rule-catalogue.html is stale: run python3 scripts/gen_catalogue.py",
        )

    def test_every_rule_has_a_severity_and_a_real_clause(self):
        for rule in RULES + TRAFFIC_RULES:
            self.assertIn(rule.severity, {"critical", "high", "medium", "low"}, rule.id)
            self.assertIn(rule.clause, policy.CLAUSES, rule.id)


if __name__ == "__main__":
    unittest.main()
