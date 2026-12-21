"""The rule catalogue: which rule enforces which section of the policy.

The catalogue is built from the rules themselves rather than written by hand,
so a new rule shows up in the docs and in the coverage test the moment it is
registered. A rule can cite more than one clause (the regulated-vertical rule
cites the verticals section, the country exceptions and the gambling section),
so the clause keys are read from each rule's own code.
"""

from __future__ import annotations

import re
from pathlib import Path

from . import policy
from .rules import RULES, SEVERITY_LABEL
from .traffic_rules import TRAFFIC_RULES

_ROOT = Path(__file__).resolve().parent
_CLAUSE = re.compile(r'clause\s*=\s*"([a-z_0-9]+)"')


def _cited_clauses(path: Path) -> dict[str, set[str]]:
    """Function name -> clause keys its body cites."""
    text = path.read_text(encoding="utf-8")
    out: dict[str, set[str]] = {}
    current = None
    for line in text.splitlines():
        match = re.match(r"def (\w+)\(", line)
        if match:
            current = match.group(1)
            out[current] = set()
        elif current and not line.startswith((" ", "\t")) and line.strip():
            current = None
        elif current:
            out[current].update(_CLAUSE.findall(line))
    return out


def rule_clauses() -> dict[str, tuple[str, ...]]:
    """rule id -> every clause key that rule can cite, its own clause first."""
    cited = _cited_clauses(_ROOT / "rules.py")
    cited.update(_cited_clauses(_ROOT / "traffic_rules.py"))
    mapping: dict[str, tuple[str, ...]] = {}
    for rule in RULES + TRAFFIC_RULES:
        keys = [rule.clause]
        for key in sorted(cited.get(rule.run.__name__, set())):
            if key in policy.CLAUSES and key not in keys:
                keys.append(key)
        mapping[rule.id] = tuple(keys)
    return mapping


def section_rules() -> dict[str, list]:
    """Policy section -> the copy rules that can report against it."""
    mapping = rule_clauses()
    grouped: dict[str, list] = {section: [] for section in policy.SECTION_ORDER}
    for rule in RULES:
        for key in mapping[rule.id]:
            section = policy.get(key).section
            bucket = grouped.setdefault(section, [])
            if rule not in bucket:
                bucket.append(rule)
    return grouped


def render() -> str:
    grouped = section_rules()
    mapping = rule_clauses()
    total = len(RULES) + len(TRAFFIC_RULES)
    lines: list[str] = []
    lines.append("# Rule catalogue")
    lines.append("")
    lines.append(
        f"{len(RULES)} copy rules and {len(TRAFFIC_RULES)} traffic rules, {total} in all. Every rule names the "
        "clause it enforces, quotes that clause verbatim, and gives a fix. The quotes below are Meta's own "
        f"words, read from [the WhatsApp Business Messaging Policy]({policy.POLICY_URL}) "
        f"(last updated {policy.POLICY_LAST_UPDATED}) and the "
        f"[WhatsApp Messaging Guidelines]({policy.GUIDELINES_URL})."
    )
    lines.append("")
    lines.append(
        "This page is generated from the rules by `scripts/gen_catalogue.py`. `tests/test_coverage.py` "
        "fails when it is out of date, and when a section of the policy has no rule behind it."
    )
    lines.append("")
    lines.append("## Coverage by section")
    lines.append("")
    lines.append("| Section | Rules | Rule ids |")
    lines.append("| --- | --- | --- |")
    for section in policy.SECTION_ORDER:
        rules = grouped.get(section, [])
        if not rules:
            note = (
                "appeal generator (`wapc appeal`)"
                if section in policy.WORKFLOW_SECTIONS
                else "not covered"
            )
            lines.append(f"| {section} | 0 | {note} |")
            continue
        ids = ", ".join(f"`{rule.id}`" for rule in rules)
        lines.append(f"| {section} | {len(rules)} | {ids} |")
    lines.append("")
    for section in policy.SECTION_ORDER:
        rules = grouped.get(section, [])
        if not rules:
            continue
        lines.append(f"## {section}")
        lines.append("")
        for rule in rules:
            clause = policy.get(rule.clause)
            lines.append(f"### `{rule.id}`: {rule.title}")
            lines.append("")
            lines.append(f"- Severity: **{SEVERITY_LABEL.get(rule.severity, rule.severity)}**")
            also = [key for key in mapping[rule.id] if key != rule.clause]
            if also:
                links = ", ".join(f"[{key}]({policy.get(key).link})" for key in also)
                lines.append(f"- Clause: [{clause.key}]({clause.link}); also {links}")
            else:
                lines.append(f"- Clause: [{clause.key}]({clause.link})")
            quote = clause.quote if len(clause.quote) <= 400 else clause.quote[:397] + "..."
            lines.append("")
            lines.append("> " + " ".join(quote.split()))
            lines.append("")
    lines.append("## Traffic rules")
    lines.append("")
    lines.append(
        "These read a Cloud API webhook log or a send log instead of a description of the bot, so their "
        "evidence is what was actually sent, with timestamps and Meta's own error codes."
    )
    lines.append("")
    for rule in TRAFFIC_RULES:
        clause = policy.get(rule.clause)
        lines.append(
            f"- `{rule.id}`: {rule.title} ({SEVERITY_LABEL.get(rule.severity, rule.severity)}), "
            f"clause [{clause.key}]({clause.link})"
        )
    lines.append("")
    lines.append("## What the catalogue does not cover")
    lines.append("")
    lines.append(
        "The rules read copy, spec structure and traffic logs. They do not read your Meta account: no quality "
        "rating, no template history, no billing state, and no decision Meta has made about your number. A "
        "clean run means nothing in this catalogue fired, not that Meta has approved anything."
    )
    lines.append("")
    return "\n".join(lines)


def render_html() -> str:
    """The same catalogue as one static page, for readers who do not use GitHub."""
    from . import report

    grouped = section_rules()
    mapping = rule_clauses()
    parts: list[str] = []
    parts.append("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">")
    parts.append("<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">")
    parts.append("<title>Rule catalogue - wa-policy-check</title><style>")
    parts.append(
        "body{margin:0;background:#fbfbfc;color:#101828;font:16px/1.6 -apple-system,BlinkMacSystemFont,"
        "'Segoe UI',Roboto,Arial,sans-serif}main{max-width:860px;margin:0 auto;padding:40px 22px 80px}"
        "h1{font-size:30px;letter-spacing:-.02em;margin:0 0 8px}h2{margin:38px 0 6px;font-size:21px}"
        "h3{margin:24px 0 4px;font-size:16.5px}code{font:13px ui-monospace,Menlo,Consolas,monospace;"
        "background:#f2f4f7;padding:1px 5px;border-radius:4px}blockquote{margin:8px 0 0;padding:8px 14px;"
        "border-left:3px solid #d0d5dd;color:#475467;font-size:14.5px}table{border-collapse:collapse;"
        "width:100%;font-size:14px;margin:14px 0}th,td{text-align:left;padding:6px 8px;"
        "border-bottom:1px solid #e4e7ec}.meta{color:#667085;font-size:13.5px}a{color:#175cd3}"
        "footer{margin-top:44px;border-top:1px solid #e4e7ec;padding-top:14px;color:#667085;font-size:13px}"
    )
    parts.append("</style></head><body><main>")
    parts.append("<h1>Rule catalogue</h1>")
    parts.append(
        f"<p class=\"meta\">{len(RULES)} copy rules and {len(TRAFFIC_RULES)} traffic rules. Every rule names the "
        f"clause it enforces, quotes it, and gives a fix. Policy last updated {policy.POLICY_LAST_UPDATED}. "
        f"<a href=\"{policy.POLICY_URL}\">Source page</a>.</p>"
    )
    parts.append("<table><tr><th>Section</th><th>Rules</th></tr>")
    for section in policy.SECTION_ORDER:
        rules = grouped.get(section, [])
        label = f"{len(rules)}" if rules else ("appeal generator" if section in policy.WORKFLOW_SECTIONS else "0")
        parts.append(f"<tr><td>{section}</td><td>{label}</td></tr>")
    parts.append("</table>")
    for section in policy.SECTION_ORDER:
        rules = grouped.get(section, [])
        if not rules:
            continue
        parts.append(f"<h2>{section}</h2>")
        for rule in rules:
            clause = policy.get(rule.clause)
            quote = " ".join(clause.quote.split())
            if len(quote) > 420:
                quote = quote[:417] + "..."
            parts.append(
                f"<h3><code>{rule.id}</code> {rule.title}</h3>"
                f"<p class=\"meta\">{SEVERITY_LABEL.get(rule.severity, rule.severity)} &middot; "
                f"<a href=\"{clause.link}\">{clause.key}</a></p>"
                f"<blockquote>{quote}</blockquote>"
            )
    parts.append("<h2>Traffic rules</h2><ul>")
    for rule in TRAFFIC_RULES:
        clause = policy.get(rule.clause)
        parts.append(
            f"<li><code>{rule.id}</code> {rule.title} ({SEVERITY_LABEL.get(rule.severity, rule.severity)}), "
            f"<a href=\"{clause.link}\">{clause.key}</a></li>"
        )
    parts.append("</ul>")
    parts.append(
        f"<footer>Generated from the rules by scripts/gen_catalogue.py. Built at "
        f"<a href=\"{report.TALKIXA_URL}\">Talkixa</a>. Not affiliated with or endorsed by Meta.</footer>"
    )
    parts.append("</main></body></html>")
    return "".join(parts)
