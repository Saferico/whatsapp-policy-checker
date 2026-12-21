"""Running the rules and turning the output into one stable result object."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from . import policy
from . import templates as tpl
from . import traffic as traffic_mod
from .model import Bot
from .rules import (
    RULES,
    SEVERITY_LABEL,
    SEVERITY_ORDER,
    Finding,
    Rule,
)
from .traffic_rules import TRAFFIC_RULES


RISK_BY_SEVERITY = {
    "critical": "Restriction risk: fix the critical items before the next send",
    "high": "Elevated risk: policy clauses are being broken",
    "medium": "Needs attention: gaps a reviewer would question",
    "low": "No blocking findings in this pass",
    "none": "No findings. Nothing in this spec trips the rules we check",
}


@dataclass
class Result:
    bot: Bot
    findings: list[Finding]
    rules_run: int
    rules_triggered: list[str] = field(default_factory=list)

    @property
    def counts(self) -> dict[str, int]:
        counts = {key: 0 for key in SEVERITY_ORDER}
        for finding in self.findings:
            counts[finding.severity] = counts.get(finding.severity, 0) + 1
        return counts

    @property
    def worst(self) -> str:
        for severity in ("critical", "high", "medium", "low"):
            if self.counts.get(severity):
                return severity
        return "none"

    @property
    def score(self) -> int:
        """0-100, higher is safer. Each finding costs points by severity; it is a
        summary for tracking progress between runs, not a probability."""
        # Per severity: points per finding, and a cap so one bad area cannot hide
        # progress everywhere else.
        weights = {"critical": (15, 60), "high": (6, 24), "medium": (2, 10), "low": (1, 5)}
        lost = 0
        for severity, (each, cap) in weights.items():
            lost += min(cap, each * self.counts.get(severity, 0))
        return max(0, 100 - lost)

    @property
    def grade(self) -> str:
        score = self.score
        if self.counts.get("critical"):
            return "F" if score < 50 else "D"
        if self.counts.get("high"):
            return "C" if score >= 60 else "D"
        for floor, letter in ((90, "A"), (75, "B"), (60, "C"), (40, "D")):
            if score >= floor:
                return letter
        return "F"

    @property
    def template_assessments(self) -> list[tpl.TemplateAssessment]:
        return tpl.assess(self.bot, self.findings)

    @property
    def risk_line(self) -> str:
        return RISK_BY_SEVERITY[self.worst]

    @property
    def traffic(self) -> dict | None:
        """The log summary when this run read real traffic, else None."""
        summary = self.bot.extra.get("traffic")
        return summary if isinstance(summary, dict) else None

    @property
    def risk_model(self):
        """The quality and messaging-limit model, when this run read a log."""
        summary = self.traffic
        if not summary:
            return None
        from . import risk as risk_mod

        return risk_mod.assess(summary)

    @property
    def clause_keys(self) -> list[str]:
        seen: list[str] = []
        for finding in self.findings:
            if finding.clause not in seen:
                seen.append(finding.clause)
        return seen

    @property
    def policy_links(self) -> list[tuple[str, str]]:
        """(section label, url) for each distinct clause the run touched."""
        links: list[tuple[str, str]] = []
        for key in self.clause_keys:
            clause = policy.get(key)
            label = clause.section
            if (label, clause.link) not in links:
                links.append((label, clause.link))
        return links

    def to_dict(self) -> dict:
        return {
            "tool": "wa-policy-check",
            "policy_version": policy.POLICY_LAST_UPDATED,
            "source": self.bot.source,
            "business": self.bot.business_name,
            "channel": self.bot.channel,
            "mode": "traffic" if self.traffic else "spec",
            "rules_run": self.rules_run,
            "summary": {
                "score": self.score,
                "grade": self.grade,
                "worst_severity": self.worst,
                "risk_line": self.risk_line,
                "counts": self.counts,
                "rules_triggered": self.rules_triggered,
            },
            "findings": [
                {
                    "rule": finding.rule_id,
                    "title": finding.title,
                    "severity": finding.severity,
                    "severity_label": SEVERITY_LABEL[finding.severity],
                    "location": finding.location,
                    "evidence": finding.evidence,
                    "fix": finding.fix,
                    "note": finding.note,
                    "clause": {
                        "section": finding.clause_obj.section,
                        "quote": finding.clause_obj.quote,
                        "url": finding.clause_obj.link,
                        "paraphrase": finding.clause_obj.paraphrase,
                    },
                }
                for finding in self.findings
            ],
            "templates": [assessment.to_dict() for assessment in self.template_assessments],
            **({"traffic": self.traffic} if self.traffic else {}),
            **({"risk_model": self.risk_model.to_dict()} if self.risk_model else {}),
        }


def check(
    bot: Bot,
    rules: Iterable[Rule] = RULES,
    *,
    ignore: Iterable[str] = (),
    min_severity: str | None = None,
) -> Result:
    """Run the rules. `ignore` drops rule ids (as a team's accepted risks); `min_severity`
    keeps only findings at that level or worse."""
    return _run(bot, tuple(rules), ignore, min_severity)


def check_traffic(
    log: traffic_mod.Traffic,
    rules: Iterable[Rule] = TRAFFIC_RULES,
    *,
    ignore: Iterable[str] = (),
    min_severity: str | None = None,
) -> Result:
    """Run the traffic rules over a real log. The result carries the log summary so
    every output format can show what was read."""
    bot = Bot(
        business_name=log.business,
        channel="cloud_api",
        source=log.source,
        extra={"traffic": log.summary(), "traffic_log": log},
    )
    return _run(bot, tuple(rules), ignore, min_severity)


def _run(
    bot: Bot,
    rules: tuple[Rule, ...],
    ignore: Iterable[str],
    min_severity: str | None,
) -> Result:
    ignored = {item.strip() for item in ignore if item and item.strip()}
    ignored |= {str(item) for item in (bot.extra.get("ignore_rules") or []) if isinstance(item, str)}
    rules = tuple(rule for rule in rules if rule.id not in ignored)
    findings: list[Finding] = []
    triggered: list[str] = []

    for rule in rules:
        produced = rule.run(bot)
        if produced:
            if rule.id not in triggered:
                triggered.append(rule.id)
        findings.extend(produced)

    findings = [f for f in _dedupe(findings) if f.rule_id not in ignored]
    if min_severity:
        floor = SEVERITY_ORDER[min_severity]
        findings = [f for f in findings if SEVERITY_ORDER[f.severity] <= floor]
    findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.rule_id, f.location))
    return Result(bot=bot, findings=findings, rules_run=len(rules), rules_triggered=triggered)


def _dedupe(findings: Iterable[Finding]) -> list[Finding]:
    seen: set[tuple[str, str, str]] = set()
    unique: list[Finding] = []
    for finding in findings:
        key = (finding.rule_id, finding.location, finding.evidence)
        if key in seen:
            continue
        seen.add(key)
        unique.append(finding)
    return unique
