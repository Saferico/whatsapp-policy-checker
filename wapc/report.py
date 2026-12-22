"""Rendering a result as text, JSON or a self-contained HTML page."""

from __future__ import annotations

import html
import json

from . import i18n, policy
from .engine import Result
from .rules import SEVERITY_LABEL

TOOL_NAME = "wa-policy-check"
VERSION = "1.4.0"
TALKIXA_URL = "https://talkixa.com"
TALKIXA_LINE = (
    "We built this checker for our own WhatsApp automation at Talkixa. "
    "It is a standalone tool: Talkixa does not run these checks for you."
)

SEVERITY_COLOR = {
    "critical": "#b42318",
    "high": "#b54708",
    "medium": "#8a6100",
    "low": "#175cd3",
}


# --------------------------------------------------------------------------
# text
# --------------------------------------------------------------------------

def _traffic_facts(summary: dict) -> list[tuple[str, str]]:
    """(label, value) pairs for the strip that shows what the log contained."""
    errors = summary.get("errors") or {}
    error_text = ", ".join(f"{code} x{count}" for code, count in errors.items()) or "none"
    return [
        ("messages", f"{summary.get('messages_in', 0):,} in / {summary.get('messages_out', 0):,} out"),
        ("numbers", f"{summary.get('recipients', 0):,}"),
        (
            "outside 24h",
            "n/a, this log has no send types"
            if summary.get("typed_sends", 1) == 0
            else f"{summary.get('window_violations', 0):,} free-form send(s)",
        ),
        ("opt-outs", f"{summary.get('opt_outs', 0):,} ({summary.get('sends_after_opt_out', 0):,} sent after)"),
        ("api errors", error_text),
    ]


def _risk_lines(result: Result) -> list[str]:
    model = result.risk_model
    if model is None:
        return []
    lines = [
        "",
        f"risk direction (model, not a Meta verdict): quality {model.quality}, "
        f"limit around {model.limit}, {model.direction}",
    ]
    for name, reading in model.drivers:
        lines.append(f"  - {name}: {reading}")
    lines.append(f"  {model.next_tier_note}")
    return lines


def to_text(result: Result) -> str:
    counts = result.counts
    lines: list[str] = []
    lines.append(f"{TOOL_NAME} {VERSION}")
    if result.bot.business_name:
        lines.append(f"business: {result.bot.business_name}")
    if result.bot.source:
        lines.append(f"source:   {result.bot.source}")
    lines.append(
        f"policy:   WhatsApp Business Messaging Policy, last updated "
        f"{policy.POLICY_LAST_UPDATED}"
    )
    lines.append("")
    lines.append(
        "  ".join(
            f"{SEVERITY_LABEL[key].upper()} {counts.get(key, 0)}"
            for key in ("critical", "high", "medium", "low")
        )
    )
    lines.append(f"Score {result.score}/100 (grade {result.grade}). {result.risk_line}")
    if result.traffic:
        summary = result.traffic
        lines.append("")
        lines.append(
            f"traffic:  {summary.get('messages_in', 0):,} in / {summary.get('messages_out', 0):,} out"
            f" \u00b7 {summary.get('recipients', 0):,} numbers"
            + (
                " \u00b7 no send types in this log, so the window is not computed"
                if summary.get("typed_sends", 1) == 0
                else f" \u00b7 {summary.get('window_violations', 0):,} free-form outside 24h"
            )
            + f" \u00b7 {summary.get('opt_outs', 0):,} opt-out(s)"
            + f" \u00b7 errors {', '.join(f'{c} x{n}' for c, n in (summary.get('errors') or {}).items()) or 'none'}"
        )
        if summary.get("first_event"):
            lines.append(
                f"          {summary['first_event'][:16]} to {str(summary.get('last_event'))[:16]}"
                f" ({summary.get('days', 0)} days)"
            )
    lines.append("")

    assessments = result.template_assessments
    if assessments:
        lines.append("Template review forecast:")
        for item in assessments:
            moved = (
                f", Meta will likely file it as {item.predicted_category}"
                if item.predicted_category != item.declared_category else ""
            )
            reason = f"; likely reason code {item.likely_reason}" if item.likely_reason else ""
            lines.append(
                f"  {item.verdict.upper():<5} {item.score:>3}/100  {item.name} "
                f"({item.declared_category}{moved}{reason})"
            )
        lines.append("")

    if not result.findings:
        lines.append("No findings.")
        return "\n".join(lines)

    seen_fixes: dict[str, int] = {}
    for index, finding in enumerate(result.findings, start=1):
        clause = finding.clause_obj
        lines.append(
            f"[{index}] {SEVERITY_LABEL[finding.severity].upper()}  {finding.title}"
        )
        lines.append(f"    where:  {finding.location}")
        lines.append(f"    found:  {finding.evidence}")
        lines.append(f"    policy: {clause.section}")
        if clause.paraphrase:
            lines.append(f"            (summary of Meta's docs) {_wrap(clause.quote, 96, '            ')}")
        else:
            lines.append(f"            \"{_wrap(clause.quote, 96, '            ')}\"")
        lines.append(f"    link:   {clause.link}")
        if finding.fix in seen_fixes:
            lines.append(f"    fix:    (same fix as finding [{seen_fixes[finding.fix]}])")
        else:
            seen_fixes[finding.fix] = index
            lines.append(f"    fix:    {_wrap(finding.fix, 96, '            ')}")
        if finding.note:
            lines.append(f"    note:   {_wrap(finding.note, 96, '            ')}")
        lines.append("")

    lines.extend(_risk_lines(result))
    lines.append(
        f"{len(result.findings)} finding(s) from {result.rules_run} rules. "
        "Read the cited clause before you change copy: the quote is the policy, "
        "the finding is our reading of it."
    )
    return "\n".join(lines)


def _wrap(text: str, width: int, indent: str) -> str:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current += " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return ("\n" + indent).join(lines)


# --------------------------------------------------------------------------
# json
# --------------------------------------------------------------------------

def to_json(result: Result, indent: int = 2) -> str:
    return json.dumps(result.to_dict(), indent=indent, ensure_ascii=False)


# --------------------------------------------------------------------------
# html
# --------------------------------------------------------------------------

_CSS = """
:root {
  --ink: #101828;
  --muted: #667085;
  --line: #e4e7ec;
  --bg: #fbfbfc;
  --card: #ffffff;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font: 15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}
.wrap { max-width: 980px; margin: 0 auto; padding: 28px 24px 64px; }
header.top { display: flex; align-items: baseline; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 22px; }
.brand { font-weight: 700; font-size: 19px; letter-spacing: -0.01em; }
.brand span { color: var(--muted); font-weight: 500; }
.pill { font-size: 12.5px; border: 1px solid var(--line); background: #fff; border-radius: 999px; padding: 5px 11px; color: var(--muted); text-decoration: none; }
.pill:hover { color: var(--ink); border-color: #cfd4dc; }
h1 { font-size: 26px; line-height: 1.25; margin: 0 0 6px; letter-spacing: -0.02em; }
.sub { color: var(--muted); margin: 0 0 22px; font-size: 14px; }
.cards { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; margin-bottom: 18px; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 12px 14px; }
.card .n { font-size: 24px; font-weight: 650; letter-spacing: -0.02em; }
.card .k { font-size: 12px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }
.verdict { border: 1px solid var(--line); background: var(--card); border-left: 4px solid var(--sev, #175cd3); border-radius: 10px; padding: 12px 16px; margin-bottom: 18px; font-weight: 550; }
.traffic { border: 1px solid var(--line); background: var(--card); border-radius: 10px; padding: 12px 16px; margin-bottom: 24px; }
.facts { display: flex; gap: 26px; flex-wrap: wrap; margin-top: 2px; }
.fact { display: flex; flex-direction: column; gap: 1px; }
.fact .fk { font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }
.fact .fv { font-size: 15px; font-weight: 600; }
.finding { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 18px 20px; margin-bottom: 14px; }
.finding h2 { font-size: 16.5px; margin: 8px 0 4px; letter-spacing: -0.01em; }
.badge { display: inline-block; font-size: 11.5px; font-weight: 650; letter-spacing: 0.05em; text-transform: uppercase; padding: 3px 8px; border-radius: 6px; color: #fff; }
.where { color: var(--muted); font-size: 13px; margin: 0 0 10px; }
code, .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 13px; }
.evidence { background: #f8f9fb; border: 1px solid var(--line); border-radius: 8px; padding: 9px 11px; margin: 0 0 14px; color: #344054; white-space: pre-wrap; }
.blockquote { border-left: 3px solid #d0d5dd; padding: 2px 0 2px 12px; margin: 0 0 12px; color: #475467; font-size: 14px; }
.blockquote a { color: #175cd3; text-decoration: none; }
.blockquote a:hover { text-decoration: underline; }
.label { font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin: 0 0 4px; font-weight: 600; }
.fix { background: #f4f9f4; border: 1px solid #d6e7d6; border-radius: 8px; padding: 11px 13px; margin: 0; }
.note { color: var(--muted); font-size: 13px; margin: 10px 0 0; }
footer { margin-top: 34px; border-top: 1px solid var(--line); padding-top: 16px; color: var(--muted); font-size: 13px; }
footer a { color: #175cd3; text-decoration: none; }
.links { display: flex; gap: 14px; flex-wrap: wrap; margin-top: 8px; }
table.tpl { width: 100%; border-collapse: collapse; font-size: 14px; }
table.tpl th, table.tpl td { text-align: start; padding: 7px 8px; border-bottom: 1px solid var(--line); }
table.tpl th { font-size: 12px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); }
[dir="rtl"] .blockquote { border-left: 0; border-right: 3px solid #d0d5dd; padding: 2px 12px 2px 0; }
[dir="rtl"] .verdict { border-left: 1px solid var(--line); border-right: 4px solid var(--sev, #175cd3); }
@media (max-width: 620px) { .cards { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
"""


def to_html(result: Result, standalone: bool = True, lang: str = "en") -> str:
    ar = i18n._norm(lang) in i18n.RTL
    rtl = ar
    counts = result.counts
    worst = result.worst
    accent = SEVERITY_COLOR.get(worst, "#175cd3")

    def sev(key: str) -> str:
        return i18n.severity_label(key, lang, SEVERITY_LABEL[key])

    def ui(key: str, english: str) -> str:
        return i18n.ui(key, lang, english)

    cards = (
        f'<div class="card"><div class="n" style="color:{accent}">{result.score}</div>'
        f'<div class="k">{html.escape(ui("score", "Score"))} /100 &middot; {result.grade}</div></div>'
    ) + "".join(
        f'<div class="card"><div class="n" style="color:{SEVERITY_COLOR[key]}">{counts.get(key, 0)}</div>'
        f'<div class="k">{html.escape(sev(key))}</div></div>'
        for key in ("critical", "high", "medium", "low")
    )

    body: list[str] = []
    assessments = result.template_assessments
    if assessments:
        verdict_color = {"pass": "#067647", "warn": "#b54708", "fail": "#b42318"}
        rows = "".join(
            f"<tr><td class=\"mono\">{html.escape(a.name)}</td>"
            f"<td>{html.escape(a.declared_category)}</td>"
            f"<td>{html.escape(a.predicted_category)}</td>"
            f'<td><b style="color:{verdict_color[a.verdict]}">'
            f"{html.escape(ui(a.verdict, a.verdict.upper()))}</b> &middot; {a.score}</td></tr>"
            for a in assessments
        )
        body.append(
            f'<section class="finding"><h2>{html.escape(ui("templates", "Template review forecast"))}</h2>'
            f'<table class="tpl"><thead><tr><th>{html.escape(ui("template", "Template"))}</th>'
            f'<th>{html.escape(ui("declared", "Declared"))}</th>'
            f'<th>{html.escape(ui("predicted", "Meta will likely file it as"))}</th>'
            f'<th>{html.escape(ui("verdict", "Forecast"))}</th></tr></thead><tbody>{rows}</tbody></table>'
            "</section>"
        )

    for finding in result.findings:
        clause = finding.clause_obj
        title, fix = i18n.rule_text(finding.rule_id, finding.title, finding.fix, lang)
        quote = (
            f'<span class="label">{html.escape(ui("summary_doc", "Summary of Meta docs"))}</span><br>'
            f"{html.escape(clause.quote)}"
            if clause.paraphrase else f"&ldquo;{html.escape(clause.quote)}&rdquo;"
        )
        english_fix = (
            f'<p class="note" dir="ltr">{html.escape(finding.fix)}</p>' if ar and fix != finding.fix else ""
        )
        body.append(
            f'<section class="finding">'
            f'<span class="badge" style="background:{SEVERITY_COLOR[finding.severity]}">'
            f"{html.escape(sev(finding.severity))}</span>"
            f"<h2>{html.escape(title)}</h2>"
            f'<p class="where" dir="auto">{html.escape(finding.location)}</p>'
            f'<div class="evidence mono" dir="auto">{html.escape(finding.evidence)}</div>'
            f'<p class="label">{html.escape(ui("policy", "Policy"))}</p>'
            f'<div class="blockquote" dir="ltr">{quote}'
            f'<br><a href="{html.escape(clause.link)}" target="_blank" rel="noopener">'
            f"{html.escape(clause.section)} &nearr;</a></div>"
            f'<p class="label">{html.escape(ui("fix", "Fix"))}</p>'
            f'<p class="fix">{html.escape(fix)}</p>'
            + english_fix
            + (f'<p class="note" dir="auto">{html.escape(finding.note)}</p>' if finding.note else "")
            + "</section>"
        )

    if not result.findings:
        body.append(
            f'<section class="finding"><h2>{html.escape(ui("no_findings", "No findings"))}</h2>'
            '<p class="where">Nothing in this spec trips the rules we check. That is not a '
            "clean bill of health: see what the tool does not catch below.</p></section>"
        )

    links = "".join(
        f'<a href="{html.escape(url)}" target="_blank" rel="noopener">{html.escape(label)}</a>'
        for label, url in result.policy_links
    )

    title = f"{TOOL_NAME} report"
    business = f" &middot; {html.escape(result.bot.business_name)}" if result.bot.business_name else ""
    heading = html.escape(ui("title", "WhatsApp policy check"))
    risk = i18n.risk_line(result.worst, lang, result.risk_line)
    disclaimer = html.escape(i18n.ui("disclaimer", lang)) if i18n._norm(lang) != "en" else (
        "This is a reading of published policy, not a Meta decision. It cannot see your account, "
        "your quality rating or your template history. It checks what the commerce section needs a "
        "buyer to see, but it does not reproduce Meta's Commerce Policy item list. Not affiliated "
        "with or endorsed by Meta."
    )
    direction = ' dir="rtl"' if ar else ""

    traffic_strip = ""
    if result.traffic:
        facts = "".join(
            f'<div class="fact"><span class="fk">{html.escape(label)}</span>'
            f'<span class="fv">{html.escape(value)}</span></div>'
            for label, value in _traffic_facts(result.traffic)
        )
        window = result.traffic.get("first_event")
        span = (
            f'<p class="where mono">{html.escape(str(window)[:16])} to '
            f'{html.escape(str(result.traffic.get("last_event"))[:16])} '
            f'&middot; {result.traffic.get("days", 0)} days of traffic</p>'
            if window else ""
        )
        traffic_strip = (
            f'<section class="traffic"><p class="label">{html.escape(ui("traffic", "Traffic read"))}</p>'
            f'<div class="facts">{facts}</div>{span}</section>'
        )

    risk_strip = ""
    model = result.risk_model
    if model is not None:
        drivers = "".join(
            f'<div class="fact"><span class="fk">{html.escape(name)}</span>'
            f'<span class="fv">{html.escape(reading)}</span></div>'
            for name, reading in model.drivers
        ) or '<div class="fact"><span class="fv">no negative signal in this log</span></div>'
        risk_strip = (
            f'<section class="traffic"><p class="label">'
            f'{html.escape(ui("risk", "Risk direction (model, not a Meta verdict)"))}</p>'
            f'<div class="facts"><div class="fact"><span class="fk">quality</span>'
            f'<span class="fv">{html.escape(model.quality)} &middot; limit {html.escape(model.limit)} '
            f'&middot; {html.escape(model.direction)}</span></div>{drivers}</div>'
            f'<p class="where">{html.escape(model.next_tier_note)} {html.escape(model.caveat)}</p>'
            f'</section>'
        )

    page = f"""<!doctype html>
<html lang="{i18n._norm(lang)}"{direction}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{_CSS}</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <div class="brand">wa-policy-check <span>WhatsApp policy checker</span></div>
    <a class="pill" href="{TALKIXA_URL}" target="_blank" rel="noopener">Built at Talkixa &nearr;</a>
  </header>
  <h1>{heading}{business}</h1>
  <p class="sub">
    Checked against the WhatsApp Business Messaging Policy and WhatsApp Messaging Guidelines,
    last updated {html.escape(policy.POLICY_LAST_UPDATED)}.
    {html.escape(result.bot.source or "pasted spec")}
  </p>
  <div class="cards">{cards}</div>
  <div class="verdict" style="--sev:{accent}">{html.escape(risk)}</div>
  {traffic_strip}
  {risk_strip}
  {''.join(body)}
  <footer>
    <p>{html.escape(TALKIXA_LINE)} <a href="{TALKIXA_URL}" target="_blank" rel="noopener">talkixa.com</a></p>
    <p>{disclaimer}</p>
    <div class="links">{links}</div>
  </footer>
</div>
</body>
</html>
"""
    return page


def to_markdown_summary(result: Result) -> str:
    """A short summary for a pull-request comment or a GitHub job summary."""
    counts = result.counts
    lines = [
        f"### WhatsApp policy check: {result.score}/100 (grade {result.grade})",
        "",
        f"**{counts['critical']} critical, {counts['high']} high, "
        f"{counts['medium']} medium, {counts['low']} low**. {result.risk_line}",
        *(
            [f"Read {result.traffic.get('messages_in', 0):,} inbound and "
             f"{result.traffic.get('messages_out', 0):,} outbound messages across "
             f"{result.traffic.get('recipients', 0):,} numbers."]
            if result.traffic else []
        ),
        "",
    ]
    for finding in result.findings:
        lines.append(
            f"- **{SEVERITY_LABEL[finding.severity]}** {_md(finding.title)} "
            f"(`{finding.location.replace('`', '')}`): [{_md(finding.clause_obj.section)}]"
            f"({finding.clause_obj.link})"
        )
    assessments = result.template_assessments
    if assessments:
        lines += ["", "| Template | Declared | Likely category | Forecast |", "| --- | --- | --- | --- |"]
        for a in assessments:
            lines.append(
                f"| `{a.name}` | {a.declared_category} | {a.predicted_category} | "
                f"{a.verdict} ({a.score}) |"
            )
    return "\n".join(lines)


def _md(text: str) -> str:
    return text.replace("|", "\\|").replace("[", "\\[").replace("]", "\\]")


_SARIF_LEVEL = {"critical": "error", "high": "error", "medium": "warning", "low": "note"}


def to_sarif(result: Result) -> str:
    """SARIF 2.1.0, so GitHub code scanning shows findings on the spec file."""
    rule_index: dict[str, int] = {}
    descriptors = []
    for finding in result.findings:
        if finding.rule_id in rule_index:
            continue
        rule_index[finding.rule_id] = len(descriptors)
        clause = finding.clause_obj
        descriptors.append({
            "id": finding.rule_id,
            "name": finding.rule_id,
            "shortDescription": {"text": finding.title},
            "fullDescription": {"text": clause.quote},
            "helpUri": clause.link,
            "help": {"text": finding.fix},
            "defaultConfiguration": {"level": _SARIF_LEVEL[finding.severity]},
            "properties": {"tags": ["whatsapp", "policy"], "security-severity": {
                "critical": "9.0", "high": "7.0", "medium": "5.0", "low": "2.0"}[finding.severity]},
        })
    uri = result.bot.source or "bot.json"
    results = [
        {
            "ruleId": finding.rule_id,
            "ruleIndex": rule_index[finding.rule_id],
            "level": _SARIF_LEVEL[finding.severity],
            "message": {"text": f"{finding.title} ({finding.location}). Fix: {finding.fix}"},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": uri}}}],
            "partialFingerprints": {"wapc/v1": f"{finding.rule_id}:{finding.location}"},
        }
        for finding in result.findings
    ]
    doc = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {
                "name": TOOL_NAME, "version": VERSION,
                "informationUri": "https://github.com/Saferico/whatsapp-policy-checker",
                "rules": descriptors,
            }},
            "results": results,
        }],
    }
    return json.dumps(doc, indent=2, ensure_ascii=False)
