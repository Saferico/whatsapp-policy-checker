"""Reading real WhatsApp traffic instead of a hand-written description.

Two things a business already has on disk:

1. **A Cloud API webhook log.** The payloads Meta posts to your webhook, one JSON
   object per request (a JSON array, or JSONL with one payload per line). This
   carries inbound messages, delivery statuses, and the error codes Meta returns
   when a send breaks a rule.
2. **A send log.** One line per outbound message, in the small format documented
   in the README, or as CSV.

Nothing here calls Meta. It reads files.

Phone numbers are masked before they reach a finding: a report can end up in a
ticket, a screenshot or a chat, and a customer's full number does not belong
there.
"""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

WINDOW = timedelta(hours=24)
CONFIRM_GRACE = timedelta(minutes=5)

# An opt-out is a short message that *is* a stop request, not any message that contains
# the word: "cancel my order" (الغاء الطلب) and "don't stop the offers" are not opt-outs.
# Matching runs on normalised text (see _norm), so write these without hamza or tashkeel.
STOP_PHRASES = (
    "stop", "stop all", "stop please", "please stop", "stop messages", "stop messaging me",
    "stop promotions", "stop offers", "unsubscribe", "unsubscribe me", "opt out", "optout",
    "remove me", "remove me from the list",
    "الغاء", "الغاء الاشتراك", "الغي الاشتراك", "توقف", "ايقاف", "وقف",
    "وقف الرسايل", "وقف الرسائل", "وقف العروض", "ايقاف الرسائل", "ايقاف العروض",
    "مش عايز رسايل", "مش عايز رسائل", "ماتبعتليش تاني", "متبعتليش تاني", "شيلني من القايمه",
    # French, Spanish, Portuguese, German, Turkish and Hindi: the words people type to leave a list.
    "arrêt", "arret", "arrêter", "désabonner", "me désabonner", "désinscription", "désinscrire",
    "baja", "darme de baja", "dar de baja", "no más mensajes", "no mas mensajes", "cancelar suscripción",
    "parar", "sair", "descadastrar", "cancelar inscrição", "não quero mais mensagens",
    "stopp", "abmelden", "abbestellen", "austragen", "keine nachrichten mehr",
    "dur", "durdur", "abonelikten çık", "abonelikten cik", "mesaj istemiyorum",
    "बंद करो", "रोको", "अनसब्सक्राइब", "मैसेज मत भेजो", "मैसेज बंद करो",
)
START_PHRASES = (
    "start", "subscribe", "resume", "unstop", "opt in", "optin",
    "اشتراك", "اشترك", "تفعيل", "رجعني",
    "réabonner", "me réabonner", "alta", "darme de alta", "voltar a receber", "anmelden", "başlat", "शुरू करो",
)

CONFIRM_WORDS = (
    "unsubscrib", "opted out", "will not receive", "no further messages",
    "تم الغاء", "الغاء الاشتراك", "الغينا", "لغينا", "مش هتوصلك", "لن تصلك",
)

# Meta's own error for a recipient who turned off marketing from this business in the
# WhatsApp app. It is an opt-out that never appears as a "STOP" message.
MARKETING_OPT_OUT_CODE = 131050

# Cloud API error codes worth naming, worded after Meta's error-code reference
# (developers.facebook.com/documentation/business-messaging/whatsapp/support/error-codes).
ERROR_NOTES = {
    131047: "more than 24 hours since the recipient last replied (re-engagement)",
    131026: (
        "undeliverable: the number is not on WhatsApp, has not accepted the latest terms, "
        "or runs an outdated app"
    ),
    130429: "Cloud API throughput limit reached",
    131056: "pair rate limit: too many messages to the same number in a short time",
    131048: "spam rate limit: restrictions on how many messages this number can send",
    131049: "not delivered to maintain healthy ecosystem engagement (marketing frequency cap)",
    131050: "the recipient chose to stop receiving marketing messages from this business",
    132000: "template parameter count mismatch",
    132001: "template does not exist in this language or is not approved",
    132007: "template content violates a WhatsApp policy",
    132012: "template parameter format mismatch",
    132015: "template paused for low quality",
    132016: "template permanently disabled after repeated pauses",
    368: "the business account is restricted or disabled for violating a platform policy",
}

FREE_FORM_KINDS = {"text", "media", "image", "video", "audio", "document", "sticker",
                   "location", "contact", "interactive", "button", "reaction", "order"}


class TrafficError(ValueError):
    """The file is not a traffic log we can read."""


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def mask(number: str) -> str:
    """+12025550101 -> +120••••0101. Enough to recognise, not enough to dial."""
    cleaned = str(number or "").strip()
    if not cleaned:
        return "(unknown number)"
    if len(cleaned) <= 8:
        return cleaned[:2] + "•" * max(1, len(cleaned) - 4) + cleaned[-2:]
    return cleaned[:4] + "•" * (len(cleaned) - 8) + cleaned[-4:]


def parse_ts(value: Any) -> datetime:
    """Epoch seconds (webhook) or an ISO string (send log), always UTC-aware."""
    if isinstance(value, bool):
        raise TrafficError("a message has no timestamp")
    if isinstance(value, (int, float)):
        seconds = float(value)
        if seconds > 1e11:  # milliseconds, as some exporters write them
            seconds /= 1000
        return _from_epoch(seconds)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise TrafficError("a message has an empty timestamp")
        if re.fullmatch(r"\d{10}(\.\d+)?", text):
            return _from_epoch(float(text))
        if re.fullmatch(r"\d{13}", text):
            return _from_epoch(float(text) / 1000)
        cleaned = text.replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(cleaned)
        except ValueError as exc:
            raise TrafficError(f"cannot read the timestamp {text!r}") from exc
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    raise TrafficError("a message has no timestamp")


_AR_FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
_MARKS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")


def _norm(text: str) -> str:
    """Lowercase, fold Arabic letter variants, drop tashkeel and punctuation, squeeze spaces."""
    folded = _MARKS.sub("", (text or "").lower().translate(_AR_FOLD))
    folded = re.sub(r"[^\w\s]", " ", folded, flags=re.UNICODE)
    return " ".join(folded.split())


_STOP_SET = {_norm(p) for p in STOP_PHRASES}
_START_SET = {_norm(p) for p in START_PHRASES}


def is_stop_request(text: str) -> bool:
    """True when the whole message is a request to stop, in a few words at most."""
    norm = _norm(text)
    if not norm or len(norm.split()) > 6:
        return False
    if norm in _STOP_SET:
        return True
    # "STOP." / "stop pls" / "الغاء الاشتراك لو سمحت": the request plus a courtesy word.
    words = norm.split()
    for size in (3, 2, 1):
        head = " ".join(words[:size])
        if head in _STOP_SET and len(words) - size <= 2 and not _negated(words):
            tail = words[size:]
            if all(w in {"please", "pls", "plz", "now", "thanks", "thx", "لو", "سمحت", "بقي", "بقى",
                         "خلاص", "شكرا", "من", "فضلك", "por", "favor", "bitte", "danke",
                         "merci", "gracias", "obrigado", "lütfen", "lutfen", "kripya", "कृपया"} for w in tail):
                return True
    return False


def is_start_request(text: str) -> bool:
    norm = _norm(text)
    return bool(norm) and len(norm.split()) <= 3 and (norm in _START_SET or norm.split()[0] in _START_SET)


def _negated(words: list[str]) -> bool:
    return any(w in {"dont", "don", "not", "never", "no", "لا", "مش", "متوقفش", "ماتوقفش", "nicht", "não", "nao", "pas", "ne",
                                 "nunca", "jamais", "nein", "değil", "mat", "मत", "नहीं"} for w in words)


def _from_epoch(seconds: float) -> datetime:
    try:
        return datetime.fromtimestamp(seconds, tz=timezone.utc)
    except (OverflowError, OSError, ValueError) as exc:
        raise TrafficError(f"the timestamp {seconds!r} is out of range") from exc


def _first(mapping: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in mapping and mapping[key] not in (None, ""):
            return mapping[key]
    return None


def _lower_keys(mapping: dict[str, Any]) -> dict[str, Any]:
    return {str(key).strip().lower(): value for key, value in mapping.items()}


# --------------------------------------------------------------------------
# the event model
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Event:
    ts: datetime
    direction: str  # "in" | "out"
    number: str
    kind: str = "text"
    text: str = ""
    template: str = ""
    category: str = ""
    campaign: str = ""
    status: str = ""
    error_code: int | None = None
    error_title: str = ""
    message_id: str = ""

    @property
    def is_send(self) -> bool:
        """An outbound message, not a delivery status about one."""
        return self.direction == "out" and self.kind != "status"

    @property
    def is_template(self) -> bool:
        return self.kind == "template" or bool(self.template)

    @property
    def is_free_form(self) -> bool:
        return self.direction == "out" and not self.is_template and self.kind in FREE_FORM_KINDS

    @property
    def error_note(self) -> str:
        if self.error_code is None:
            return self.error_title
        return ERROR_NOTES.get(self.error_code, self.error_title)


@dataclass
class Traffic:
    events: list[Event] = field(default_factory=list)
    source: str = ""
    business: str = ""

    def __post_init__(self) -> None:
        self.events.sort(key=lambda event: event.ts)
        inbound: dict[str, list[Event]] = {}
        for event in self.events:
            if event.direction == "in":
                inbound.setdefault(event.number, []).append(event)
        self._inbound = inbound
        self._cache: dict[str, Any] = {}

    # -- basics ---------------------------------------------------------
    @property
    def inbound(self) -> list[Event]:
        return [event for event in self.events if event.direction == "in"]

    @property
    def outbound(self) -> list[Event]:
        """Every outbound event, statuses included."""
        return [event for event in self.events if event.direction == "out"]

    @property
    def sends(self) -> list[Event]:
        """One event per outbound message.

        A send log has one line per message. A webhook log only has statuses, and Meta
        posts several per message (sent, delivered, read, failed), so each message id
        counts once, at its earliest status. Counting every status made one message look
        like three and a late "read" receipt look like a new send.
        """
        if "sends" in self._cache:
            return self._cache["sends"]
        seen_ids = {event.message_id for event in self.events if event.is_send and event.message_id}
        result = [event for event in self.events if event.is_send]
        first_status: dict[str, Event] = {}
        anonymous: list[Event] = []
        for event in self.events:
            if event.direction != "out" or event.is_send:
                continue
            if not event.message_id:
                anonymous.append(event)
                continue
            if event.message_id in seen_ids:
                continue
            if event.message_id not in first_status or event.ts < first_status[event.message_id].ts:
                first_status[event.message_id] = event
        result.extend(first_status.values())
        # A status with no id cannot be matched; only a sent or failed one stands for a send.
        result.extend(e for e in anonymous if e.status.lower() in {"sent", "failed", ""})
        result.sort(key=lambda event: event.ts)
        self._cache["sends"] = result
        return result

    @property
    def message_count(self) -> int:
        return len(self.sends)

    @property
    def numbers(self) -> list[str]:
        return sorted({event.number for event in self.events if event.number})

    @property
    def first(self) -> datetime | None:
        return self.events[0].ts if self.events else None

    @property
    def last(self) -> datetime | None:
        return self.events[-1].ts if self.events else None

    @property
    def days(self) -> float:
        if not self.events:
            return 0.0
        return round((self.last - self.first).total_seconds() / 86400, 1)

    def last_inbound_before(self, number: str, moment: datetime) -> Event | None:
        best: Event | None = None
        for event in self._inbound.get(number, []):
            if event.ts <= moment:
                best = event
            else:
                break
        return best

    # -- analysis (cached: rules and the summary read the same numbers) --
    def window_violations(self) -> list[tuple[Event, Event | None]]:
        if "window" in self._cache:
            return self._cache["window"]
        found: list[tuple[Event, Event | None]] = []
        unknown: list[Event] = []
        start = self.first
        for event in self.outbound:
            if not event.is_free_form:
                continue
            previous = self.last_inbound_before(event.number, event.ts)
            if previous is not None and event.ts - previous.ts <= WINDOW:
                continue
            if start is not None and event.ts - start < WINDOW and (
                previous is None or previous.ts == start
            ):
                # The 24 hours before this send are not all in the log, so the customer's
                # message may simply be in the part that was not exported.
                unknown.append(event)
                continue
            found.append((event, previous))
        self._cache["window"] = found
        self._cache["window_unknown"] = unknown
        return found

    def window_unknown(self) -> list[Event]:
        """Free-form sends in the first 24 hours of the log with no inbound before them."""
        self.window_violations()
        return self._cache["window_unknown"]

    def opt_out_periods(self) -> dict[str, list[tuple[datetime, datetime | None]]]:
        """Number -> [(stopped at, restarted at or None)], from STOP and START messages."""
        if "periods" in self._cache:
            return self._cache["periods"]
        periods: dict[str, list[tuple[datetime, datetime | None]]] = {}
        for event in self.inbound:
            if not event.text:
                continue
            current = periods.setdefault(event.number, [])
            open_period = bool(current) and current[-1][1] is None
            if is_stop_request(event.text) and not open_period:
                current.append((event.ts, None))
            elif is_start_request(event.text) and open_period:
                current[-1] = (current[-1][0], event.ts)
        periods = {number: spans for number, spans in periods.items() if spans}
        self._cache["periods"] = periods
        return periods

    def opt_outs(self) -> dict[str, datetime]:
        """Number -> the first time it asked to stop."""
        return {number: spans[0][0] for number, spans in self.opt_out_periods().items()}

    def _stopped_at(self, number: str, moment: datetime) -> datetime | None:
        for stopped, restarted in self.opt_out_periods().get(number, []):
            if stopped < moment and (restarted is None or moment < restarted):
                return stopped
        return None

    def sends_after_opt_out(self) -> list[Event]:
        if "after_optout" in self._cache:
            return self._cache["after_optout"]
        found: list[Event] = []
        confirmed: set[tuple[str, datetime]] = set()
        for event in self.sends:
            asked = self._stopped_at(event.number, event.ts)
            if asked is None:
                continue
            key = (event.number, asked)
            if event.ts - asked <= CONFIRM_GRACE and key not in confirmed and (
                _is_confirmation(event.text) or not event.text
            ):
                confirmed.add(key)  # the one confirmation message is expected
                continue
            found.append(event)
        self._cache["after_optout"] = found
        return found

    def marketing_opt_out_errors(self) -> list[Event]:
        """Sends Meta refused because the person turned off this business's marketing."""
        return [event for event in self.events if event.error_code == MARKETING_OPT_OUT_CODE]

    def errors(self) -> dict[int, int]:
        counts: dict[int, int] = {}
        for event in self.events:
            if event.error_code is not None:
                counts[event.error_code] = counts.get(event.error_code, 0) + 1
        return counts

    def templates_by_category(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for event in self.sends:
            if event.is_template:
                key = event.category or "unknown"
                counts[key] = counts.get(key, 0) + 1
        return counts

    def cold_recipients(self) -> tuple[list[str], list[str]]:
        """(marketing recipients who never wrote in, all marketing recipients)."""
        marketing = [
            event for event in self.sends
            if event.is_template and (event.category or "").lower() == "marketing"
        ]
        recipients = {event.number for event in marketing if event.number}
        cold = [number for number in recipients if not self._inbound.get(number)]
        return sorted(cold), sorted(recipients)

    def repeat_without_reply(self, minimum: int = 5) -> dict[str, int]:
        counts: dict[str, int] = {}
        for event in self.sends:
            if event.number and not self._inbound.get(event.number):
                counts[event.number] = counts.get(event.number, 0) + 1
        return {number: count for number, count in counts.items() if count >= minimum}

    def summary(self) -> dict[str, Any]:
        window = self.window_violations()
        errors = self.errors()
        cold, marketing = self.cold_recipients()
        return {
            "messages_in": len(self.inbound),
            "messages_out": self.message_count,
            "recipients": len(self.numbers),
            "free_form_out": sum(1 for event in self.outbound if event.is_free_form),
            "typed_sends": sum(1 for event in self.outbound if event.kind != "status"),
            "window_unknown": len(self.window_unknown()),
            "templates_by_category": self.templates_by_category(),
            "window_violations": len(window),
            "window_violations_no_inbound": sum(1 for _, previous in window if previous is None),
            "opt_outs": len(self.opt_outs()),
            "sends_after_opt_out": len(self.sends_after_opt_out()),
            "marketing_recipients": len(marketing),
            "marketing_recipients_never_wrote_in": len(cold),
            "errors": {str(code): count for code, count in sorted(errors.items())},
            "first_event": self.first.isoformat() if self.first else None,
            "last_event": self.last.isoformat() if self.last else None,
            "days": self.days,
        }


def _is_confirmation(text: str) -> bool:
    lowered = _norm(text)
    return any(_norm(word) in lowered for word in CONFIRM_WORDS)


# --------------------------------------------------------------------------
# parsers
# --------------------------------------------------------------------------

def _event_from_send_record(record: dict[str, Any]) -> Event:
    data = _lower_keys(record)
    ts = _first(data, "ts", "timestamp", "time", "sent_at", "created_at", "date")
    if ts is None:
        raise TrafficError("a send record has no timestamp (ts or timestamp)")
    direction = str(_first(data, "direction", "dir", "type_of") or "out").lower()
    direction = "in" if direction.startswith("in") else "out"

    number = _first(data, "to", "recipient", "wa_id", "number", "phone", "msisdn")
    if direction == "in":
        number = _first(data, "from", "sender", "wa_id", "number", "phone", "msisdn") or number
    if not number:
        raise TrafficError("a send record has no recipient (to)")

    kind = str(_first(data, "type", "kind", "message_type") or "text").lower()
    template = _first(data, "template", "template_name")
    category = _first(data, "category", "template_category")
    if isinstance(template, dict):
        category = category or template.get("category")
        template = template.get("name") or template.get("template_name")
    if template and not kind:
        kind = "template"
    if template:
        kind = "template"

    error_code = _first(data, "error_code", "code", "error")
    if isinstance(error_code, str) and not error_code.strip().isdigit():
        error_code = None
    try:
        error_code = int(error_code) if error_code is not None else None
    except (TypeError, ValueError):
        error_code = None

    return Event(
        ts=parse_ts(ts),
        direction=direction,
        number=str(number).strip(),
        kind=kind,
        text=str(_first(data, "text", "body", "message", "content") or ""),
        template=str(template or ""),
        category=str(category or ""),
        campaign=str(_first(data, "campaign", "campaign_id", "batch") or ""),
        status=str(_first(data, "status", "delivery_status") or ""),
        error_code=error_code,
        error_title=str(_first(data, "error_title", "error_message", "reason") or ""),
        message_id=str(_first(data, "id", "message_id", "wamid") or ""),
    )


def _dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _events_from_webhook(payload: dict[str, Any]) -> list[Event]:
    events: list[Event] = []
    for entry in _dicts(payload.get("entry")):
        for change in _dicts(entry.get("changes")):
            value = change.get("value")
            if not isinstance(value, dict):
                continue
            for message in _dicts(value.get("messages")):
                kind = str(message.get("type") or "text")
                text = ""
                for key in ("text", "button", "interactive", "reaction"):
                    body = message.get(key)
                    if not isinstance(body, dict):
                        continue
                    # interactive replies nest the label one level down
                    for nested in ("button_reply", "list_reply"):
                        if isinstance(body.get(nested), dict):
                            body = body[nested]
                    text = str(body.get("body") or body.get("title") or body.get("text") or "")
                    if text:
                        break
                events.append(
                    Event(
                        ts=parse_ts(message.get("timestamp")),
                        direction="in",
                        number=str(message.get("from") or ""),
                        kind=kind,
                        text=text,
                        message_id=str(message.get("id") or ""),
                    )
                )
            for status in _dicts(value.get("statuses")):
                errors = status.get("errors")
                first_error = errors[0] if isinstance(errors, list) and errors and isinstance(errors[0], dict) else {}
                code = first_error.get("code")
                try:
                    code = int(code) if code is not None and not isinstance(code, bool) else None
                except (TypeError, ValueError):
                    code = None
                pricing = status.get("pricing") if isinstance(status.get("pricing"), dict) else {}
                events.append(
                    Event(
                        ts=parse_ts(status.get("timestamp")),
                        direction="out",
                        number=str(status.get("recipient_id") or ""),
                        kind="status",
                        category=str(pricing.get("category") or ""),
                        status=str(status.get("status") or ""),
                        error_code=code,
                        error_title=str(first_error.get("title") or first_error.get("message") or ""),
                        message_id=str(status.get("id") or ""),
                    )
                )
    return events


def _looks_like_webhook(obj: Any) -> bool:
    if isinstance(obj, dict):
        return "entry" in obj and isinstance(obj.get("entry"), (list, tuple))
    return False


def _looks_like_send_record(obj: Any) -> bool:
    if not isinstance(obj, dict):
        return False
    keys = {str(key).lower() for key in obj}
    has_time = bool(keys & {"ts", "timestamp", "time", "sent_at", "created_at"})
    has_target = bool(keys & {"to", "recipient", "wa_id", "from", "number", "phone", "msisdn"})
    return has_time and has_target


def _events_from_any(obj: Any) -> list[Event] | None:
    if isinstance(obj, list):
        events: list[Event] = []
        for item in obj:
            nested = _events_from_any(item)
            if nested is None:
                return None
            events.extend(nested)
        return events
    if isinstance(obj, dict):
        if _looks_like_webhook(obj):
            return _events_from_webhook(obj)
        if "data" in obj and isinstance(obj.get("data"), list) and not _looks_like_send_record(obj):
            return _events_from_any(obj["data"])
        if _looks_like_send_record(obj):
            return [_event_from_send_record(obj)]
    return None


def _parse_csv(text: str) -> list[Event]:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise TrafficError("the CSV has no header row")
    headers = {name.strip().lower() for name in reader.fieldnames if name}
    if not headers & {"ts", "timestamp", "time", "sent_at"}:
        raise TrafficError("the CSV needs a ts or timestamp column")
    if not headers & {"to", "recipient", "wa_id", "from", "number", "phone"}:
        raise TrafficError("the CSV needs a to (or from) column")
    events = []
    for row in reader:
        if not any(value for value in row.values() if value):
            continue
        events.append(_event_from_send_record({k: v for k, v in row.items() if k}))
    return events


def detect(text: str) -> str:
    """'webhook', 'sendlog', 'csv' or 'unknown' for a blob of text."""
    stripped = (text or "").strip().lstrip("\ufeff")
    if not stripped:
        return "unknown"
    if stripped[:1] in "{[":
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            data = None  # probably JSONL: fall through to the line-based check
        if data is not None:
            if _looks_like_webhook(data):
                return "webhook"
            if isinstance(data, list) and data and all(_looks_like_webhook(item) for item in data):
                return "webhook"
            if _looks_like_send_record(data):
                return "sendlog"
            if isinstance(data, list) and data and _looks_like_send_record(data[0]):
                return "sendlog"
            return "unknown"
    first_line = stripped.splitlines()[0]
    if first_line.startswith("{"):
        try:
            first = json.loads(first_line)
        except json.JSONDecodeError:
            return "unknown"
        if _looks_like_webhook(first):
            return "webhook"
        if _looks_like_send_record(first):
            return "sendlog"
        return "unknown"
    if "," not in first_line:
        return "unknown"
    # Compare whole column names: "buttons" holds "ts" and "to" as letters, and a template
    # sheet is not a send log.
    try:
        columns = {cell.strip().strip('"').lower() for cell in next(csv.reader([first_line]))}
    except (csv.Error, StopIteration):
        return "unknown"
    if columns & {"ts", "timestamp", "time", "sent_at"} and columns & {
        "to", "recipient", "wa_id", "from", "number", "phone"
    }:
        return "csv"
    return "unknown"


def looks_like_traffic(text: str) -> bool:
    return detect(text) in {"webhook", "sendlog", "csv"}


def loads(text: str, source: str = "") -> Traffic:
    """Parse a blob of text (file contents or a paste)."""
    kind = detect(text)
    stripped = (text or "").strip().lstrip("\ufeff")
    if kind == "unknown":
        raise TrafficError(
            "this does not look like a Cloud API webhook log or a send log. "
            "A webhook log is a JSON object with an 'entry' array; a send log is "
            "one JSON object per line with 'ts' and 'to'."
        )
    events: list[Event] = []
    if kind == "csv":
        events = _parse_csv(stripped)
    elif kind == "webhook":
        try:
            data = json.loads(stripped)
            parsed = _events_from_any(data)
        except json.JSONDecodeError:
            parsed = []
            for line in stripped.splitlines():
                line = line.strip().rstrip(",")
                if not line:
                    continue
                try:
                    item = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise TrafficError(
                        f"one line of the JSONL log is not valid JSON: {exc.msg}"
                    ) from exc
                nested = _events_from_any(item)
                if nested:
                    parsed.extend(nested)
        events = parsed or []
    else:  # sendlog, possibly JSONL
        try:
            data = json.loads(stripped)
            parsed = _events_from_any(data) or []
            events = parsed
        except json.JSONDecodeError:
            for number, line in enumerate(stripped.splitlines(), start=1):
                line = line.strip().rstrip(",")
                if not line or line in "[]":
                    continue
                try:
                    item = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise TrafficError(
                        f"line {number} of the log is not valid JSON: {exc.msg}"
                    ) from exc
                if isinstance(item, dict) and _looks_like_send_record(item):
                    events.append(_event_from_send_record(item))

    if not events:
        if any(f'"{name}"' in stripped for name in (
                "account_update", "account_alerts", "message_template_status_update",
                "message_template_quality_update", "template_category_update", "phone_number_quality_update")):
            raise TrafficError(
                "the log parsed, but it holds account and template events, not messages. "
                "Read it with `wapc health`."
            )
        raise TrafficError("the log parsed, but it contains no messages")
    return Traffic(events=events, source=source)


def load(path: str | Path) -> Traffic:
    path = Path(path)
    if not path.exists():
        raise TrafficError(f"no such file: {path}")
    if path.is_dir():
        raise TrafficError(f"{path} is a folder; pass a log file")
    return loads(path.read_text(encoding="utf-8-sig"), source=str(path))
