"""What changed between two runs: fixed, new and still open.

`wapc diff before after` takes two bot specs, template files or traffic logs, or two
JSON results saved with `wapc check --json`, and lines the findings up by rule and
place. It is the check a team runs on a pull request that edits the copy: did this
change fix something, and did it break something else.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


class DiffError(ValueError):
    """One side could not be read."""


@dataclass
class Diff:
    before: dict[str, Any]
    after: dict[str, Any]
    fixed: list[dict[str, Any]] = field(default_factory=list)
    new: list[dict[str, Any]] = field(default_factory=list)
    open: list[dict[str, Any]] = field(default_factory=list)

    @property
    def score_before(self) -> int | None:
        return (self.before.get("summary") or {}).get("score")

    @property
    def score_after(self) -> int | None:
        return (self.after.get("summary") or {}).get("score")

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": "wa-policy-check diff",
            "score_before": self.score_before,
            "score_after": self.score_after,
            "fixed": self.fixed,
            "new": self.new,
            "still_open": self.open,
        }


def _key(finding: dict[str, Any]) -> tuple[str, str]:
    return (str(finding.get("rule") or ""), str(finding.get("location") or ""))


def compare(before: dict[str, Any], after: dict[str, Any]) -> Diff:
    old = {}
    for finding in before.get("findings") or []:
        if isinstance(finding, dict):
            old.setdefault(_key(finding), finding)
    new = {}
    for finding in after.get("findings") or []:
        if isinstance(finding, dict):
            new.setdefault(_key(finding), finding)
    order = lambda f: (SEVERITY_ORDER.get(str(f.get("severity")), 9), str(f.get("rule")), str(f.get("location")))  # noqa: E731
    gone = {k: f for k, f in old.items() if k not in new}
    added = {k: f for k, f in new.items() if k not in old}
    still = [f for k, f in new.items() if k in old]
    # A step inserted above a finding renumbers its place ("step 3" becomes "step 4"). The same
    # rule with the same evidence is the same finding that moved, not one fixed and one new.
    by_evidence = {(k[0], str(f.get("evidence") or "")): k for k, f in gone.items() if f.get("evidence")}
    for key, finding in list(added.items()):
        match = by_evidence.pop((key[0], str(finding.get("evidence") or "")), None)
        if match and finding.get("evidence"):
            gone.pop(match, None)
            added.pop(key)
            still.append(finding)
    return Diff(
        before=before,
        after=after,
        fixed=sorted(gone.values(), key=order),
        new=sorted(added.values(), key=order),
        open=sorted(still, key=order),
    )


def result_from_path(path: str) -> dict[str, Any]:
    """A saved JSON result as is, or anything `wapc check` reads, checked now."""
    from . import cli, engine, model, traffic

    try:
        raw = Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise DiffError(f"cannot read {path}: {exc}") from exc
    stripped = raw.strip()
    if stripped.startswith("{"):
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            data = None
        if isinstance(data, dict) and data.get("tool", "").startswith("wa-policy-check") and "findings" in data:
            return data
    try:
        if traffic.looks_like_traffic(raw):
            return engine.check_traffic(traffic.loads(raw, source=path)).to_dict()
        return engine.check(cli._bot_from_text(raw, path)).to_dict()
    except (model.SpecError, traffic.TrafficError) as exc:
        raise DiffError(f"{path}: {exc}") from exc


def _line(finding: dict[str, Any]) -> str:
    return f"  {str(finding.get('severity', '')).upper():<8} {finding.get('title', '')}  [{finding.get('location', '')}]"


def to_text(diff: Diff) -> str:
    before, after = diff.score_before, diff.score_after
    lines = ["wa-policy-check diff",
             f"score: {before if before is not None else '-'} -> {after if after is not None else '-'}",
             f"fixed {len(diff.fixed)}, new {len(diff.new)}, still open {len(diff.open)}"]
    for title, items in (("New", diff.new), ("Fixed", diff.fixed), ("Still open", diff.open)):
        if items:
            lines += ["", f"{title}:"] + [_line(f) for f in items]
    return "\n".join(lines)


def to_markdown(diff: Diff) -> str:
    lines = ["### WhatsApp policy check: what this change did", "",
             f"Score **{diff.score_before} → {diff.score_after}**. "
             f"Fixed {len(diff.fixed)}, new {len(diff.new)}, still open {len(diff.open)}.", ""]
    for title, items in (("New", diff.new), ("Fixed", diff.fixed)):
        if items:
            lines += [f"**{title}**", ""]
            lines += [f"- `{f.get('severity')}` {f.get('title')} ({f.get('location')})" for f in items]
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"
