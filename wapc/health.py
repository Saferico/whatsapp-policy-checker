"""Account health from the webhooks Meta already sends you.

Paid WhatsApp dashboards sell an alert feed: "your number was restricted",
"template X dropped to red", "Meta will move template Y to marketing on the 5th".
Every one of those comes from a webhook that Meta sends to your own endpoint. This
module reads a saved webhook log (the same file `wapc scan` reads) and turns the
account-level events into a current state and a timeline, with what to do next.

Fields read, from Meta's webhook reference pages:
- account_update: event ACCOUNT_RESTRICTION (restriction_info[].restriction_type,
  expiration, remediation), ACCOUNT_VIOLATION (violation_info.violation_type),
  DISABLED_UPDATE (ban_info.waba_ban_state DISABLE | REINSTATE | SCHEDULE_FOR_DISABLE,
  waba_ban_date), ACCOUNT_DELETED, ACCOUNT_OFFBOARDED.
- account_alerts: alert_type, alert_severity (CRITICAL | WARNING | INFORMATIONAL),
  alert_status, alert_description.
- account_review_update: decision.
- message_template_status_update: event (PAUSED, DISABLED, FLAGGED, REJECTED, ...)
  and reason.
- message_template_quality_update: previous_quality_score, new_quality_score
  (GREEN | YELLOW | RED | UNKNOWN).
- template_category_update: an impending change carries correct_category and
  category_update_timestamp; a completed one carries previous_category and
  new_category.
- phone_number_quality_update: event, old_limit, current_limit,
  max_daily_conversations_per_business (TIER_50 ... TIER_UNLIMITED).

Nothing here calls Meta. It reads the file you give it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}

HEALTH_FIELDS = {
    "account_update", "account_alerts", "account_review_update",
    "message_template_status_update", "message_template_quality_update",
    "template_category_update", "phone_number_quality_update",
}

RESTRICTION_TEXT = {
    "RESTRICTED_BIZ_INITIATED_MESSAGING": "you cannot start conversations (templates to people who have not written first)",
    "RESTRICTED_CUSTOMER_INITIATED_MESSAGING": "you cannot reply to customers who write to you",
    "RESTRICTED_ADD_PHONE_NUMBER_ACTION": "you cannot add phone numbers to the account",
    "RESTRICTED_UTILITY_TEMPLATES": "you cannot send utility templates",
    "RESTRICTED_DIRECT_SEND_UTILITY_TEMPLATES": "you cannot send utility templates directly",
    "RESTRICTED_BUSINESS_INITIATED_CALLING": "you cannot place calls",
    "RESTRICTED_USER_INITIATED_CALLING": "customers cannot call you",
    "RESTRICTED_USER_INITIATED_CALLING_CALL_BUTTON_HIDDEN": "the call button is hidden from customers",
    "RESTRICTED_BIZ_INITIATED_AND_USER_INITIATED_CALLING": "calling is off in both directions",
}

TIER_SIZE = {"TIER_NOT_SET": 0, "TIER_50": 50, "TIER_250": 250, "TIER_1K": 1000, "TIER_2K": 2000,
             "TIER_10K": 10000, "TIER_100K": 100000, "TIER_UNLIMITED": 10 ** 9}

POLICY_URL = "https://business.whatsapp.com/policy"
ENFORCEMENT_URL = "https://developers.facebook.com/documentation/business-messaging/whatsapp/policy-enforcement/"


class HealthError(ValueError):
    """The file holds no account or template health events."""


@dataclass
class Alert:
    severity: str
    kind: str
    subject: str
    message: str
    action: str
    at: int | None = None
    active: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {"severity": self.severity, "kind": self.kind, "subject": self.subject, "message": self.message,
                "action": self.action, "at": _iso(self.at), "active": self.active}


@dataclass
class Health:
    alerts: list[Alert] = field(default_factory=list)
    events_read: int = 0
    templates: dict[str, dict[str, str]] = field(default_factory=dict)
    account_state: str = "ok"
    messaging_limit: str = ""
    source: str = ""

    @property
    def active(self) -> list[Alert]:
        return sorted((a for a in self.alerts if a.active), key=lambda a: (SEVERITY_ORDER[a.severity], -(a.at or 0)))

    @property
    def worst(self) -> str:
        active = self.active
        return active[0].severity if active else "ok"

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": "wa-policy-check health",
            "source": self.source,
            "events_read": self.events_read,
            "account_state": self.account_state,
            "messaging_limit": self.messaging_limit,
            "worst": self.worst,
            "active": [a.to_dict() for a in self.active],
            "history": [a.to_dict() for a in sorted(self.alerts, key=lambda a: a.at or 0)],
            "templates": self.templates,
        }


def _iso(ts: int | None) -> str:
    if not ts:
        return ""
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except (OverflowError, OSError, ValueError):
        return ""


def _int(value: Any) -> int | None:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if 0 < number < 10 ** 11 else None


def _changes(data: Any):
    """(field, value, time) for every change in a webhook payload, list or JSONL chunk."""
    if isinstance(data, list):
        for item in data:
            yield from _changes(item)
        return
    if not isinstance(data, dict):
        return
    entries = data.get("entry")
    if isinstance(entries, list):
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            when = _int(entry.get("time"))
            changes = entry.get("changes")
            for change in changes if isinstance(changes, list) else []:
                if isinstance(change, dict) and isinstance(change.get("value"), dict):
                    yield str(change.get("field") or ""), change["value"], when
        return
    # a bare change object: {"field": ..., "value": {...}}
    if isinstance(data.get("value"), dict) and data.get("field"):
        yield str(data["field"]), data["value"], _int(data.get("time"))


def parse(text: str) -> list[tuple[str, dict, int | None]]:
    stripped = (text or "").strip().lstrip("\ufeff")
    if not stripped:
        raise HealthError("the file is empty")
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
                raise HealthError(f"line {number} is not valid JSON: {exc.msg}") from exc
    out = []
    for chunk in chunks:
        out.extend(c for c in _changes(chunk) if c[0] in HEALTH_FIELDS)
    # Keep file order for events without a timestamp; sort the rest by time.
    return sorted(out, key=lambda c: c[2] or 0)


def _template_key(value: dict) -> str:
    name = str(value.get("message_template_name") or value.get("message_template_id") or "template")
    language = str(value.get("message_template_language") or "")
    return f"{name} [{language}]" if language else name


def assess(changes: list[tuple[str, dict, int | None]], now: int | None = None, source: str = "") -> Health:
    health = Health(events_read=len(changes), source=source)
    now = now or int(datetime.now(tz=timezone.utc).timestamp())
    restrictions: dict[str, Alert] = {}

    def add(alert: Alert) -> Alert:
        health.alerts.append(alert)
        return alert

    def retire(kind: str, subject: str) -> None:
        for alert in health.alerts:
            if alert.kind == kind and alert.subject == subject:
                alert.active = False

    for name, value, when in changes:
        if name == "account_update":
            event = str(value.get("event") or "").upper()
            if event == "ACCOUNT_RESTRICTION":
                items = value.get("restriction_info")
                for item in items if isinstance(items, list) else []:
                    if not isinstance(item, dict):
                        continue
                    kind = str(item.get("restriction_type") or "RESTRICTED")
                    expires = _int(item.get("expiration"))
                    what = RESTRICTION_TEXT.get(kind, kind.lower().replace("_", " "))
                    remediation = str(item.get("remediation") or "").strip()
                    alert = add(Alert(
                        severity="critical", kind="restriction", subject=kind,
                        message=f"Meta restricted the account: {what}" + (f", until {_iso(expires)}" if expires else ""),
                        action=(remediation[:300] + " " if remediation else "")
                        + "Stop the sends that caused it, then appeal in Business Support Home if you think it is "
                        "wrong. `wapc appeal` drafts the letter.",
                        at=when, active=not (expires and expires < now),
                    ))
                    restrictions[kind] = alert
                    health.account_state = "restricted"
            elif event == "ACCOUNT_VIOLATION":
                info = value.get("violation_info") if isinstance(value.get("violation_info"), dict) else {}
                violation = str(info.get("violation_type") or "unspecified")
                add(Alert(
                    severity="high", kind="violation", subject=violation,
                    message=f"Meta recorded a policy violation on the account: {violation}",
                    action=f"Read the policy section for {violation.lower().replace('_', ' ')} at {POLICY_URL} and "
                    "remove the content or flow it applies to. Repeat violations lead to restrictions.",
                    at=when,
                ))
            elif event == "DISABLED_UPDATE":
                info = value.get("ban_info") if isinstance(value.get("ban_info"), dict) else {}
                state = str(info.get("waba_ban_state") or "").upper()
                date = str(info.get("waba_ban_date") or "")[:40]
                if state == "REINSTATE":
                    retire("ban", "account")
                    health.account_state = "ok" if health.account_state == "disabled" else health.account_state
                    add(Alert(severity="info", kind="reinstated", subject="account",
                              message="Meta reinstated the account", action="Nothing to do.", at=when, active=False))
                elif state in {"DISABLE", "SCHEDULE_FOR_DISABLE"}:
                    scheduled = state == "SCHEDULE_FOR_DISABLE"
                    health.account_state = "scheduled for disable" if scheduled else "disabled"
                    add(Alert(
                        severity="critical", kind="ban", subject="account",
                        message=("Meta scheduled the account to be disabled" if scheduled
                                 else "Meta disabled the account") + (f" ({date})" if date else ""),
                        action="Request a review in Business Support Home. `wapc appeal` drafts the letter; fix "
                        "what the report flags before you send it.",
                        at=when,
                    ))
            elif event in {"ACCOUNT_DELETED", "ACCOUNT_OFFBOARDED"}:
                health.account_state = event.lower().replace("account_", "")
                add(Alert(severity="high", kind="account", subject="account",
                          message=f"The account was {health.account_state}",
                          action="Check with whoever manages the account in Business Manager.", at=when))
        elif name == "account_alerts":
            info = value.get("alert_info") if isinstance(value.get("alert_info"), dict) else value
            level = str(info.get("alert_severity") or "").upper()
            kind = str(info.get("alert_type") or "ALERT")
            status = str(info.get("alert_status") or "ACTIVE").upper()
            severity = {"CRITICAL": "high", "WARNING": "medium"}.get(level, "info")
            description = str(info.get("alert_description") or "").strip()[:300]
            retire("alert", kind)
            add(Alert(severity=severity, kind="alert", subject=kind,
                      message=f"Meta alert {kind.lower().replace('_', ' ')}" + (f": {description}" if description else ""),
                      action="Follow the step in the alert." if description else "Open Business Support Home.",
                      at=when, active=status == "ACTIVE" and severity != "info"))
        elif name == "account_review_update":
            decision = str(value.get("decision") or "").upper()
            if decision:
                bad = decision in {"REJECTED", "DEFERRED"}
                add(Alert(severity="high" if bad else "info", kind="account_review", subject="account",
                          message=f"Account policy review: {decision.lower()}",
                          action="Fix what the policy report flags and request another review." if bad else "Nothing to do.",
                          at=when, active=bad))
        elif name == "message_template_status_update":
            key = _template_key(value)
            event = str(value.get("event") or "").upper()
            reason = str(value.get("reason") or "").upper()
            slot = health.templates.setdefault(key, {})
            slot["status"] = event
            retire("template_status", key)
            if event in {"PAUSED", "DISABLED", "FLAGGED", "REJECTED", "LOCKED", "LIMIT_EXCEEDED"}:
                severity = {"DISABLED": "high", "PAUSED": "high", "REJECTED": "medium"}.get(event, "medium")
                action = {
                    "PAUSED": "Recipients blocked or reported it. Stop sending it, change the copy and the audience, "
                    "then wait for the pause to end (3 hours the first time, 6 the second).",
                    "DISABLED": "It was paused too often and is now off for good. Write a new template; check it "
                    "with `wapc check` first.",
                    "FLAGGED": "Its quality is low; it will be paused if it stays low. Send it only to people who "
                    "asked for it.",
                    "REJECTED": "Run `wapc check` on it to see which rule it breaks, fix it, and resubmit.",
                }.get(event, "Open WhatsApp Manager to see why.")
                add(Alert(severity=severity, kind="template_status", subject=key,
                          message=f"Template {key} is {event.lower()}" + (f" ({reason.lower()})" if reason and reason != "NONE" else ""),
                          action=action, at=when))
        elif name == "message_template_quality_update":
            key = _template_key(value)
            new = str(value.get("new_quality_score") or "").upper()
            old = str(value.get("previous_quality_score") or "").upper()
            health.templates.setdefault(key, {})["quality"] = new
            retire("template_quality", key)
            if new in {"RED", "YELLOW"}:
                add(Alert(
                    severity="high" if new == "RED" else "medium", kind="template_quality", subject=key,
                    message=f"Template {key} quality went {old.lower() or '?'} to {new.lower()}",
                    action="Fewer sends to people who did not ask, a clear reason in the first line, and an "
                    "easy opt-out. A red template is paused if it keeps getting blocked.",
                    at=when,
                ))
        elif name == "template_category_update":
            key = _template_key(value)
            correct = str(value.get("correct_category") or "").upper()
            new = str(value.get("new_category") or "").upper()
            previous = str(value.get("previous_category") or "").upper()
            slot = health.templates.setdefault(key, {})
            if correct:
                due = _int(value.get("category_update_timestamp"))
                add(Alert(
                    severity="medium", kind="category_change", subject=key,
                    message=f"Meta will move template {key} from {new.lower()} to {correct.lower()}"
                    + (f" on {_iso(due)}" if due else ""),
                    action="It will be billed and capped as marketing from then. Remove the selling part to keep "
                    "it utility, or split it into two templates.",
                    at=when, active=not (due and due < now),
                ))
            elif previous and new:
                retire("category_change", key)
                slot["category"] = new
                add(Alert(severity="info", kind="category_changed", subject=key,
                          message=f"Meta moved template {key} from {previous.lower()} to {new.lower()}",
                          action="Price it as the new category.", at=when, active=False))
        elif name == "phone_number_quality_update":
            limit = str(value.get("max_daily_conversations_per_business") or value.get("current_limit") or "").upper()
            old = str(value.get("old_limit") or "").upper()
            number = str(value.get("display_phone_number") or "number")
            if limit:
                health.messaging_limit = limit
            if old and limit and TIER_SIZE.get(limit, 0) < TIER_SIZE.get(old, 0):
                add(Alert(severity="high", kind="limit_down", subject=number,
                          message=f"Messaging limit for {number} dropped from {old} to {limit}",
                          action="Fewer people can be messaged per day now. Check the number's quality rating in WhatsApp Manager and stop sends to people who did not ask.", at=when))
            elif old and limit and TIER_SIZE.get(limit, 0) > TIER_SIZE.get(old, 0):
                retire("limit_down", number)
    return health


def run(text: str, source: str = "", now: int | None = None) -> Health:
    changes = parse(text)
    if not changes:
        raise HealthError(
            "no account or template health events in this file. Subscribe your webhook to account_update, "
            "account_alerts, message_template_status_update, message_template_quality_update, "
            "template_category_update and phone_number_quality_update, and save what it receives."
        )
    return assess(changes, now=now, source=source)


def load(path: str | Path, now: int | None = None) -> Health:
    path = Path(path)
    return run(path.read_text(encoding="utf-8-sig"), source=str(path), now=now)


def to_text(health: Health) -> str:
    lines = ["wa-policy-check health: what Meta's own webhooks say about this account",
             f"source:   {health.source or '-'}",
             f"events:   {health.events_read}",
             f"account:  {health.account_state}" + (f"   messaging limit: {health.messaging_limit}" if health.messaging_limit else ""),
             ""]
    active = health.active
    if not active:
        lines.append("Nothing open. No restriction, ban, paused template or quality drop is active in this log.")
    else:
        lines.append(f"Open now ({len(active)}), worst first:")
        for alert in active:
            when = f" [{_iso(alert.at)}]" if alert.at else ""
            lines.append(f"  {alert.severity.upper():8} {alert.message}{when}")
            lines.append(f"           {alert.action}")
    closed = [a for a in health.alerts if not a.active]
    if closed:
        lines += ["", f"Closed or past ({len(closed)}):"]
        for alert in sorted(closed, key=lambda a: a.at or 0)[-15:]:
            lines.append(f"  {_iso(alert.at) or '-':20} {alert.message}")
    lines += ["", f"Enforcement rules: {ENFORCEMENT_URL}"]
    return "\n".join(lines)


def to_json(health: Health) -> str:
    return json.dumps(health.to_dict(), ensure_ascii=False, indent=2)
