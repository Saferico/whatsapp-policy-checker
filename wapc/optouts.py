"""The suppression list: every number that asked to stop, from the log you already have.

People stop a business in three ways that reach a webhook log:

- they reply STOP (or إلغاء, BAJA, DUR ...) to a message, read by the traffic module;
- they turn off this business's marketing in WhatsApp itself, which Meta reports in the
  `user_preferences` webhook (category `marketing_messages`, value `stop` or `resume`);
- Meta refuses a marketing send with error 131050 because they already did.

`wapc optouts LOG` lines the three up per number and writes the list a sender loads
before the next campaign: who is out of everything, who is out of marketing only, and
since when. A later START or `resume` is honoured.
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from . import traffic


class OptOutError(ValueError):
    """The log could not be read."""


@dataclass
class OptOut:
    number: str
    scope: str  # "all" (replied STOP) | "marketing" (WhatsApp's own setting or error 131050)
    source: str
    since: datetime
    resumed: datetime | None = None

    @property
    def active(self) -> bool:
        return self.resumed is None

    def to_dict(self) -> dict[str, Any]:
        return {"number": self.number, "scope": self.scope, "source": self.source,
                "since": self.since.isoformat(), "resumed": self.resumed.isoformat() if self.resumed else "",
                "active": self.active}


def _preferences(text: str) -> list[tuple[str, str, datetime]]:
    """(number, stop|resume, when) from user_preferences webhooks, in file order."""
    out = []
    stripped = text.strip()
    try:
        chunks = [json.loads(stripped)]
    except json.JSONDecodeError:
        chunks = []
        for line in stripped.splitlines():
            line = line.strip().rstrip(",")
            if line.startswith("{"):
                try:
                    chunks.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    queue = list(chunks)
    while queue:
        item = queue.pop(0)
        if isinstance(item, list):
            queue[:0] = item
            continue
        if not isinstance(item, dict):
            continue
        for entry in item.get("entry") if isinstance(item.get("entry"), list) else []:
            if not isinstance(entry, dict):
                continue
            for change in entry.get("changes") if isinstance(entry.get("changes"), list) else []:
                if not isinstance(change, dict) or change.get("field") != "user_preferences":
                    continue
                value = change.get("value") if isinstance(change.get("value"), dict) else {}
                prefs = value.get("user_preferences")
                for pref in prefs if isinstance(prefs, list) else []:
                    if not isinstance(pref, dict) or pref.get("category") != "marketing_messages":
                        continue
                    number = str(pref.get("wa_id") or pref.get("user_id") or "").strip()
                    action = str(pref.get("value") or "").strip().lower()
                    try:
                        when = datetime.fromtimestamp(int(pref.get("timestamp")), tz=timezone.utc)
                    except (TypeError, ValueError, OverflowError, OSError):
                        continue
                    if number and action in {"stop", "resume"}:
                        out.append((number, action, when))
    return out


def collect(text: str) -> list[OptOut]:
    found: list[OptOut] = []
    log = None
    try:
        log = traffic.loads(text, source="opt-outs")
    except traffic.TrafficError:
        log = None
    if log is not None:
        for number, spans in log.opt_out_periods().items():
            for stopped, restarted in spans:
                found.append(OptOut(number, "all", "replied STOP", stopped, restarted))
        for event in log.marketing_opt_out_errors():
            found.append(OptOut(event.number, "marketing", "Meta refused a marketing send (131050)", event.ts))
    open_pref: dict[str, OptOut] = {}
    for number, action, when in sorted(_preferences(text), key=lambda item: item[2]):
        if action == "stop" and number not in open_pref:
            record = OptOut(number, "marketing", "turned off marketing in WhatsApp", when)
            open_pref[number] = record
            found.append(record)
        elif action == "resume" and number in open_pref:
            open_pref.pop(number).resumed = when
    if log is None and not found:
        raise OptOutError("no messages and no user_preferences events in this file")
    return sorted(found, key=lambda o: (o.number, o.since))


def suppression(records: list[OptOut]) -> list[OptOut]:
    """One line per number that is still out: 'all' wins over 'marketing'."""
    best: dict[str, OptOut] = {}
    for record in records:
        if not record.active:
            continue
        current = best.get(record.number)
        if current is None or (record.scope == "all" and current.scope != "all") or (
                record.scope == current.scope and record.since < current.since):
            best[record.number] = record
    return sorted(best.values(), key=lambda o: o.number)


def to_csv(records: list[OptOut]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["number", "scope", "since", "source", "resumed"])
    for record in records:
        writer.writerow([record.number, record.scope, record.since.isoformat(), record.source,
                         record.resumed.isoformat() if record.resumed else ""])
    return out.getvalue()
