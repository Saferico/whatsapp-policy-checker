"""Measure the template forecast against Meta's real decisions on your own templates.

The paid checkers publish one agreement figure from a benchmark nobody else can
see. There is no public dataset of Meta's review decisions, so a figure like that
cannot be checked. What every business does have is its own history: the template
list from `GET /<WABA_ID>/message_templates` carries each template's `status`
(APPROVED, REJECTED, ...), `rejected_reason`, `category` and, when Meta moved it,
`previous_category`. The `message_template_status_update` webhook carries the same
decisions as events.

`wapc bench` runs the forecast on those templates *with the decision hidden*, then
compares: how many rejections it saw coming, how many approvals it wrongly
flagged, and whether it named the category Meta ended up filing each one under.
The number it prints is measured on your templates, by you, and can be re-run.

Ground truth, from Meta's fields:
- review outcome: REJECTED is a rejection; APPROVED, PAUSED, DISABLED, FLAGGED and
  REINSTATED passed review (pauses come later, from recipients' feedback).
  PENDING, IN_APPEAL, DELETED and anything else are left out.
- category: when `previous_category` is present, the template was submitted as
  that and Meta filed it as `category`; the forecast runs on the submitted one.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import engine, model
from . import templates as tpl

REVIEW_PASSED = {"approved", "paused", "disabled", "flagged", "reinstated", "active", "unpaused", "locked"}
REVIEW_REJECTED = {"rejected"}
SMALL_SAMPLE = 30

# Which of our rule families answer which of Meta's rejection reasons.
REASON_RULES = {
    "INVALID_FORMAT": {"template_variables", "template_limits", "template_format", "template_samples",
                       "template_carousel", "template_offer"},
    "PROMOTIONAL": {"template_purpose", "template_purpose_drift", "template_category", "template_utility_specific"},
    "INCORRECT_CATEGORY": {"template_purpose", "template_purpose_drift", "template_category",
                           "template_utility_specific"},
    "TAG_CONTENT_MISMATCH": {"template_purpose", "template_purpose_drift", "template_category",
                             "template_utility_specific"},
    "SCAM": {"deceptive_copy", "spam_fraud", "impersonation", "payment_data", "id_data", "template_links"},
    "ABUSIVE_CONTENT": {"offensive_content", "threatening_content", "discrimination", "deceptive_copy", "spam_fraud",
                        "prohibited_vertical", "commerce_prohibited", "political_use"},
}


class BenchError(ValueError):
    """The file holds no templates with a review decision."""


@dataclass
class Case:
    name: str
    language: str
    outcome: str  # "rejected" | "approved"
    reason: str  # Meta's rejected_reason, upper case, or ""
    submitted_category: str
    final_category: str
    predicted_verdict: str = ""
    predicted_category: str = ""
    predicted_reason: str = ""
    rules: list[str] = field(default_factory=list)

    @property
    def predicted_rejection(self) -> bool:
        return self.predicted_verdict == "fail"

    @property
    def rejected(self) -> bool:
        return self.outcome == "rejected"


@dataclass
class BenchResult:
    cases: list[Case]
    skipped: int = 0
    source: str = ""

    # -- review outcome -------------------------------------------------
    @property
    def tp(self) -> int:
        return sum(1 for c in self.cases if c.rejected and c.predicted_rejection)

    @property
    def fn(self) -> int:
        return sum(1 for c in self.cases if c.rejected and not c.predicted_rejection)

    @property
    def fp(self) -> int:
        return sum(1 for c in self.cases if not c.rejected and c.predicted_rejection)

    @property
    def tn(self) -> int:
        return sum(1 for c in self.cases if not c.rejected and not c.predicted_rejection)

    @staticmethod
    def _ratio(part: int, whole: int) -> float | None:
        return round(part / whole, 4) if whole else None

    @property
    def accuracy(self) -> float | None:
        return self._ratio(self.tp + self.tn, len(self.cases))

    @property
    def precision(self) -> float | None:
        return self._ratio(self.tp, self.tp + self.fp)

    @property
    def recall(self) -> float | None:
        return self._ratio(self.tp, self.tp + self.fn)

    @property
    def specificity(self) -> float | None:
        return self._ratio(self.tn, self.tn + self.fp)

    @property
    def balanced_accuracy(self) -> float | None:
        if self.recall is None or self.specificity is None:
            return None
        return round((self.recall + self.specificity) / 2, 4)

    @property
    def f1(self) -> float | None:
        p, r = self.precision, self.recall
        if not p or not r:
            return 0.0 if (p is not None and r is not None) else None
        return round(2 * p * r / (p + r), 4)

    # -- category -------------------------------------------------------
    @property
    def category_cases(self) -> list[Case]:
        return [c for c in self.cases if c.final_category]

    @property
    def category_accuracy(self) -> float | None:
        cases = self.category_cases
        return self._ratio(sum(1 for c in cases if c.predicted_category == c.final_category), len(cases))

    @property
    def recategorised(self) -> list[Case]:
        return [c for c in self.category_cases if c.final_category != c.submitted_category]

    @property
    def recategorised_caught(self) -> int:
        return sum(1 for c in self.recategorised if c.predicted_category == c.final_category)

    # -- by reason ------------------------------------------------------
    def by_reason(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for case in self.cases:
            if not case.rejected:
                continue
            key = case.reason or "UNKNOWN"
            row = out.setdefault(key, {"rejected": 0, "caught": 0, "matching_rule": 0})
            row["rejected"] += 1
            if case.predicted_rejection:
                row["caught"] += 1
            if set(case.rules) & REASON_RULES.get(key, set()):
                row["matching_rule"] += 1
        return out

    @property
    def reason_cases(self) -> list[Case]:
        """Rejections that were caught and for which Meta gave a reason code."""
        return [c for c in self.cases if c.rejected and c.predicted_rejection and c.reason]

    @property
    def reason_accuracy(self) -> float | None:
        cases = self.reason_cases
        return self._ratio(sum(1 for c in cases if c.predicted_reason == c.reason), len(cases))

    def misses(self, limit: int = 20) -> list[Case]:
        return [c for c in self.cases if c.rejected and not c.predicted_rejection][:limit]

    def false_alarms(self, limit: int = 20) -> list[Case]:
        return [c for c in self.cases if not c.rejected and c.predicted_rejection][:limit]

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": "wa-policy-check bench",
            "source": self.source,
            "templates_scored": len(self.cases),
            "templates_skipped": self.skipped,
            "review": {
                "rejected_by_meta": self.tp + self.fn,
                "approved_by_meta": self.tn + self.fp,
                "confusion": {"tp": self.tp, "fp": self.fp, "tn": self.tn, "fn": self.fn},
                "accuracy": self.accuracy,
                "balanced_accuracy": self.balanced_accuracy,
                "precision": self.precision,
                "recall": self.recall,
                "specificity": self.specificity,
                "f1": self.f1,
            },
            "category": {
                "scored": len(self.category_cases),
                "accuracy": self.category_accuracy,
                "recategorised_by_meta": len(self.recategorised),
                "recategorised_caught": self.recategorised_caught,
            },
            "reason_code": {"scored": len(self.reason_cases), "accuracy": self.reason_accuracy},
            "by_reason": self.by_reason(),
            "misses": [_case_dict(c) for c in self.misses()],
            "false_alarms": [_case_dict(c) for c in self.false_alarms()],
            "small_sample": len(self.cases) < SMALL_SAMPLE,
            "definitions": {
                "positive": "a template Meta rejected",
                "predicted_positive": "the forecast says fail",
                "category_truth": "Meta's category after review (previous_category -> category when moved)",
            },
        }


def _case_dict(case: Case) -> dict[str, Any]:
    return {
        "template": case.name,
        "language": case.language,
        "meta_outcome": case.outcome,
        "meta_reason": case.reason,
        "forecast": case.predicted_verdict,
        "forecast_reason": case.predicted_reason,
        "rules": case.rules,
        "submitted_category": case.submitted_category,
        "final_category": case.final_category,
        "predicted_category": case.predicted_category,
    }


# --------------------------------------------------------------------------
# reading decisions
# --------------------------------------------------------------------------

def _template_records(data: Any) -> list[dict[str, Any]]:
    """Template objects from an API export, a list, a spec, or labelled JSONL rows."""
    if isinstance(data, list):
        out = []
        for item in data:
            out.extend(_template_records(item))
        return out
    if not isinstance(data, dict):
        return []
    if isinstance(data.get("data"), list):
        return _template_records(data["data"])
    if isinstance(data.get("templates"), list):
        return _template_records(data["templates"])
    if isinstance(data.get("template"), dict):
        # labelled row: {"template": {...}, "outcome": "...", "reason": "...", "final_category": "..."}
        record = dict(data["template"])
        for key, target in (("outcome", "status"), ("status", "status"), ("reason", "rejected_reason"),
                            ("rejected_reason", "rejected_reason"), ("final_category", "_final_category")):
            if data.get(key) not in (None, ""):
                record[target] = data[key]
        return [record]
    if "name" in data and ("components" in data or "body" in data or "text" in data):
        return [data]
    return []


def _status_events(data: Any) -> dict[tuple[str, str], dict[str, str]]:
    """(name, language) -> latest decision, from message_template_status_update webhooks."""
    found: dict[tuple[str, str], dict[str, str]] = {}
    items = data if isinstance(data, list) else [data]
    for item in items:
        if not isinstance(item, dict):
            continue
        for entry in item.get("entry") or [] if isinstance(item.get("entry"), list) else []:
            if not isinstance(entry, dict):
                continue
            for change in entry.get("changes") or [] if isinstance(entry.get("changes"), list) else []:
                if not isinstance(change, dict):
                    continue
                value = change.get("value")
                if not isinstance(value, dict):
                    continue
                key = (str(value.get("message_template_name") or ""),
                       str(value.get("message_template_language") or ""))
                if "new_category" in value:
                    # template_category_update: Meta moved the template to another category.
                    slot = found.setdefault(key, {})
                    slot["previous_category"] = str(value.get("previous_category") or "")
                    slot["new_category"] = str(value.get("new_category") or "")
                    continue
                if "event" not in value:
                    continue
                found.setdefault(key, {}).update({
                    "status": str(value.get("event") or ""),
                    "rejected_reason": str(value.get("reason") or ""),
                    "category": str(value.get("message_template_category") or ""),
                })
    return found


def parse(text: str) -> tuple[list[dict[str, Any]], dict[tuple[str, str], dict[str, str]]]:
    """Template records and webhook decisions from JSON or JSONL text."""
    stripped = (text or "").strip().lstrip("\ufeff")
    if not stripped:
        raise BenchError("the file is empty")
    if model.looks_like_template_csv(stripped):
        try:
            return _template_records(model.templates_from_csv(stripped)), {}
        except model.SpecError as exc:
            raise BenchError(str(exc)) from exc
    try:
        chunks = [json.loads(stripped)]
    except json.JSONDecodeError:
        chunks = []
        for number, line in enumerate(stripped.splitlines(), start=1):
            line = line.strip().rstrip(",")
            if not line or line in "[]":
                continue
            try:
                chunks.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise BenchError(f"line {number} is not valid JSON: {exc.msg}") from exc
    records: list[dict[str, Any]] = []
    events: dict[tuple[str, str], dict[str, str]] = {}
    for chunk in chunks:
        records.extend(_template_records(chunk))
        events.update(_status_events(chunk))
    return records, events


# --------------------------------------------------------------------------
# running
# --------------------------------------------------------------------------

def run(text: str, source: str = "", extra_text: str | None = None) -> BenchResult:
    """Score the forecast. `extra_text` may hold webhook status events for the same templates."""
    records, events = parse(text)
    if extra_text:
        more_records, more_events = parse(extra_text)
        records.extend(more_records)
        events.update(more_events)
    if not records:
        raise BenchError(
            "no templates found. Export them with GET /<WABA_ID>/message_templates "
            "(fields name,language,category,previous_category,status,rejected_reason,components) "
            "and pass that file."
        )

    cases: list[Case] = []
    skipped = 0
    for index, raw in enumerate(records):
        if not isinstance(raw, dict):
            skipped += 1
            continue
        name = str(raw.get("name") or f"template_{index + 1}")
        language = str(raw.get("language") or "")
        decision = events.get((name, language)) or events.get((name, "")) or {}
        status = str(raw.get("status") or "").strip().lower()
        if status not in REVIEW_REJECTED | REVIEW_PASSED:
            # A snapshot taken while the template was still in review: the webhook knows more.
            status = str(decision.get("status") or "").strip().lower()
        if status in REVIEW_REJECTED:
            outcome = "rejected"
        elif status in REVIEW_PASSED:
            outcome = "approved"
        else:
            skipped += 1
            continue
        reason = str(raw.get("rejected_reason") or decision.get("rejected_reason") or "").strip().upper()
        if reason in {"NONE", "NULL"}:
            reason = ""

        final = str(raw.get("_final_category") or decision.get("new_category")
                    or raw.get("category") or decision.get("category") or "").strip().lower()
        submitted = str(raw.get("previous_category") or decision.get("previous_category")
                        or "").strip().lower() or final

        # The forecast must not see the answer: no status, no reason, the submitted category.
        blind = copy.deepcopy(raw)
        for key in ("status", "rejected_reason", "previous_category", "_final_category", "quality_score", "id"):
            blind.pop(key, None)
        if submitted:
            blind["category"] = submitted
        try:
            bot = model.Bot.from_dict({"templates": [blind]}, source=source)
        except model.SpecError:
            skipped += 1
            continue
        result = engine.check(bot)
        assessment = result.template_assessments[0] if result.template_assessments else None
        if assessment is None:
            skipped += 1
            continue
        template = bot.templates[0]
        marker = f'template "{template.name}"'
        rules = sorted({f.rule_id for f in result.findings if f.location.startswith(marker)})
        cases.append(Case(
            name=name,
            language=language,
            outcome=outcome,
            reason=reason,
            submitted_category=submitted,
            final_category=final if outcome == "approved" else "",
            predicted_verdict=assessment.verdict,
            predicted_category=tpl.predicted_category(template),
            predicted_reason=assessment.likely_reason,
            rules=rules,
        ))
    if not cases:
        raise BenchError(
            "none of the templates has a review decision (APPROVED or REJECTED). "
            "Include the status field in the export."
        )
    return BenchResult(cases=cases, skipped=skipped, source=source)


def load(path: str | Path, events_path: str | Path | None = None) -> BenchResult:
    path = Path(path)
    if not path.is_file():
        raise BenchError(f"no such file: {path}")
    extra = Path(events_path).read_text(encoding="utf-8-sig") if events_path else None
    return run(path.read_text(encoding="utf-8-sig"), source=str(path), extra_text=extra)


# --------------------------------------------------------------------------
# output
# --------------------------------------------------------------------------

def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def to_text(result: BenchResult) -> str:
    lines = [
        "wa-policy-check bench: the template forecast against Meta's own decisions",
        f"source:   {result.source or 'stdin'}",
        f"scored:   {len(result.cases)} templates ({result.tp + result.fn} rejected, "
        f"{result.tn + result.fp} approved by Meta); {result.skipped} skipped (no final decision)",
        "",
        f"Review outcome     accuracy {_pct(result.accuracy)}   balanced {_pct(result.balanced_accuracy)}",
        f"                   caught {result.tp} of {result.tp + result.fn} rejections (recall {_pct(result.recall)}), "
        f"{result.fp} false alarm(s) on {result.tn + result.fp} approvals (precision {_pct(result.precision)})",
    ]
    if result.category_cases:
        lines.append(
            f"Category           {_pct(result.category_accuracy)} named the category Meta filed it under; "
            f"Meta moved {len(result.recategorised)}, the forecast saw {result.recategorised_caught} of those coming"
        )
    if result.reason_cases:
        lines.append(
            f"Reason code        {_pct(result.reason_accuracy)} of the caught rejections got Meta's own reason code "
            f"({len(result.reason_cases)} with a code)"
        )
    reasons = result.by_reason()
    if reasons:
        lines += ["", "By Meta's rejection reason:"]
        for reason, row in sorted(reasons.items(), key=lambda item: -item[1]["rejected"]):
            lines.append(
                f"  {reason:<22} {row['caught']}/{row['rejected']} caught, "
                f"{row['matching_rule']} by the rule family for that reason"
            )
    misses = result.misses()
    if misses:
        lines += ["", "Rejections the forecast missed (read these first: they are what to add rules for):"]
        for case in misses:
            lines.append(f"  {case.name} [{case.language}] Meta: {case.reason or 'no reason given'}; "
                         f"forecast: {case.predicted_verdict}")
    alarms = result.false_alarms()
    if alarms:
        lines += ["", "Approved templates the forecast would have failed:"]
        for case in alarms:
            lines.append(f"  {case.name} [{case.language}] rules: {', '.join(case.rules) or '-'}")
    if len(result.cases) < SMALL_SAMPLE:
        lines += ["", f"Only {len(result.cases)} templates with a decision: with fewer than {SMALL_SAMPLE}, one template "
                  "moves these figures a lot. Treat them as examples, not a rate."]
    lines += [
        "",
        "Measured on these templates only. Meta's review changes over time and judges things no",
        "published rule describes; re-run this after every batch of decisions.",
    ]
    return "\n".join(lines)


def to_json(result: BenchResult) -> str:
    return json.dumps(result.to_dict(), indent=2, ensure_ascii=False)


def to_markdown(result: BenchResult) -> str:
    review = result.to_dict()["review"]
    lines = [
        "### Template forecast vs Meta's decisions",
        "",
        f"{len(result.cases)} templates: {review['rejected_by_meta']} rejected, {review['approved_by_meta']} approved by Meta.",
        "",
        "| Measure | Value |",
        "| --- | --- |",
        f"| Accuracy | {_pct(result.accuracy)} |",
        f"| Balanced accuracy | {_pct(result.balanced_accuracy)} |",
        f"| Rejections caught (recall) | {result.tp} of {result.tp + result.fn} ({_pct(result.recall)}) |",
        f"| Precision | {_pct(result.precision)} |",
        f"| Category named correctly | {_pct(result.category_accuracy)} |",
    ]
    return "\n".join(lines)
