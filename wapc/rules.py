"""The rule engine's rules.

Each rule reads the parsed bot spec and returns findings. A finding names the
policy clause it comes from (so the report can quote the exact words), the
place in the bot it applies to, the offending line, and a concrete fix.

Design rules for contributors:

* One rule, one policy clause. If a check is not tied to published policy
  text, it does not belong in this file.
* Prefer a narrow, explainable match over a broad clever one. A false alarm
  teaches a business owner to ignore the tool.
* Every fix must be something the owner can do this afternoon.
"""

from __future__ import annotations

import functools
import re
from dataclasses import dataclass
from typing import Callable, Iterable

from . import lexicons, policy, verticals
from . import templates as tpl
from .model import Bot, Flow, Template

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
SEVERITY_LABEL = {
    "critical": "Critical",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
}


@dataclass(frozen=True)
class Finding:
    rule_id: str
    title: str
    severity: str
    clause: str
    location: str
    evidence: str
    fix: str
    note: str = ""

    @property
    def clause_obj(self) -> policy.Clause:
        return policy.get(self.clause)


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    severity: str
    clause: str
    run: Callable[[Bot], list[Finding]]
    tags: tuple[str, ...] = ()


# --------------------------------------------------------------------------
# matching helpers
# --------------------------------------------------------------------------

_ASCII = re.compile(r"^[\x00-\x7f]+$")

# Arabic is written many ways: hamza forms, alef maqsura, taa marbuta, tashkeel and
# tatweel. Each letter of a keyword matches all of its spellings, and diacritics may
# sit between letters, so "إلغاء", "الغاء" and "إِلْغَاء" are one keyword. The match
# runs on the original text, so snippets keep the customer's own spelling.
_AR_VARIANTS = {
    "ا": "اأإآٱ", "أ": "اأإآٱ", "إ": "اأإآٱ", "آ": "اأإآٱ", "ٱ": "اأإآٱ",
    "ى": "ىيئ", "ي": "يىئ", "ئ": "ئيى",
    "ة": "ةه", "ه": "هة",
    "و": "وؤ", "ؤ": "ؤو",
    "ك": "كک", "ک": "کك", "ی": "یيى",
}
_AR_MARKS = "[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]*"
_AR_LETTER = "\u0600-\u06ff"


def _arabic_regex(phrase: str) -> str:
    parts = []
    for char in phrase:
        if char in _AR_VARIANTS:
            parts.append(f"[{_AR_VARIANTS[char]}]")
        elif char.isspace():
            parts.append(r"\s+")
            continue
        else:
            parts.append(re.escape(char))
        parts.append(_AR_MARKS)
    return "".join(parts)


def _phrase_regex(phrase: str) -> re.Pattern[str]:
    if _ASCII.match(phrase):
        escaped = re.escape(phrase).replace(r"\ ", r"\s+")
        return re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", re.IGNORECASE)
    # Arabic: allow the attached prefixes (و ف ب ل ك ال) but not a longer word around it.
    body = _arabic_regex(phrase)
    return re.compile(
        rf"(?<![{_AR_LETTER}a-z0-9])(?:[وفبلك]?(?:ال)?)?{body}", re.IGNORECASE
    )


_PATTERN_CACHE: dict[str, re.Pattern[str]] = {}


def _pattern(phrase: str) -> re.Pattern[str]:
    pattern = _PATTERN_CACHE.get(phrase)
    if pattern is None:
        pattern = _phrase_regex(phrase)
        _PATTERN_CACHE[phrase] = pattern
    return pattern


_FOLD = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ئ": "ي", "ی": "ي", "ة": "ه",
    "ؤ": "و", "ک": "ك",
})
_FOLD_MARKS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")


@functools.lru_cache(maxsize=512)
def _folded(text: str) -> str:
    """Lowercased, Arabic variants folded, marks dropped, whitespace squeezed. Every
    regex match below is also a substring match here, so this is a cheap pre-check."""
    return " ".join(_FOLD_MARKS.sub("", text.lower().translate(_FOLD)).split())


def find_phrases(text: str, phrases: Iterable[str]) -> list[str]:
    """Every phrase from `phrases` that appears in `text`, in list order."""
    if not text:
        return []
    folded = _folded(text)
    hits = []
    for phrase in phrases:
        if _folded(phrase) not in folded:
            continue
        if _pattern(phrase).search(text):
            hits.append(phrase)
    return hits


def snippet(text: str, phrase: str, width: int = 110) -> str:
    """The sentence-ish fragment around a hit, for showing in the report."""
    match = _pattern(phrase).search(text)
    if not match:
        return _first_line(text, width)
    start = max(0, match.start() - width // 2)
    end = min(len(text), match.end() + width // 2)
    fragment = " ".join(text[start:end].split())
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(text) else ""
    return f"{prefix}{fragment}{suffix}"


def _first_line(text: str, width: int = 120) -> str:
    cleaned = " ".join((text or "").split())
    if not cleaned:
        return "(no text)"
    return cleaned[:width] + ("..." if len(cleaned) > width else "")


def _unit_hits(bot: Bot, phrases: Iterable[str]) -> list[tuple[str, str, str]]:
    """(location, matched phrase, snippet) for every copy unit that hits."""
    found = []
    for unit in bot.text_units():
        for phrase in find_phrases(unit.text, phrases):
            found.append((unit.location, phrase, snippet(unit.text, phrase)))
    return found


def _grouped(
    hits: Iterable[tuple[str, str, str]],
    *,
    rule_id: str,
    title: str,
    severity: str,
    clause: str,
    fix: str,
    note: str = "",
) -> list[Finding]:
    """One finding per location, listing every phrase that matched there."""
    grouped: dict[str, list[tuple[str, str]]] = {}
    for location, phrase, text in hits:
        grouped.setdefault(location, []).append((phrase, text))

    findings = []
    for location, items in grouped.items():
        phrases = ", ".join(f'"{phrase}"' for phrase, _ in items)
        findings.append(
            Finding(
                rule_id=rule_id,
                title=title,
                severity=severity,
                clause=clause,
                location=location,
                evidence=f"{items[0][1]}\nmatched: {phrases}",
                fix=fix,
                note=note,
            )
        )
    return findings


def _profile_blob(bot: Bot) -> str:
    parts = [bot.business_name]
    for key, value in bot.profile.items():
        if isinstance(value, str):
            parts.append(value)
        elif isinstance(value, (list, tuple)):
            parts.extend(str(item) for item in value)
    return "\n".join(part for part in parts if part)


def _profile_contact(bot: Bot) -> str:
    return bot.profile_value(
        "email", "support_email", "website", "url", "phone", "support_phone"
    )


PROMO_PHRASES = (
    "% off", "discount", "coupon", "promo code", "sale ends", "buy now",
    "shop now", "limited time", "flash sale", "special offer", "deal of the day",
    "free delivery", "free shipping", "win a", "giveaway", "cashback", "new arrivals",
    "don't miss", "exclusive offer", "best price", "upgrade now", "order now",
    "check out our", "you may also like", "recommended for you",
    "خصم", "عرض خاص", "كوبون", "تخفيضات", "اطلب الآن", "اشتري دلوقتي", "شحن مجاني",
    "لفترة محدودة", "عروض", "توصيل مجاني",
)


PROMO_PHRASES = tuple(PROMO_PHRASES) + tuple(lexicons.terms("promo"))


def _is_promotional(text: str) -> bool:
    return bool(find_phrases(text, PROMO_PHRASES)) or bool(
        re.search(r"(?<![\w.])\d{1,3}\s?%", text)
    )


OPT_OUT_WORDS = (
    "stop", "unsubscribe", "opt out", "opt-out", "stop promotions", "stop offers",
    "إلغاء", "توقف", "إيقاف", "الغاء الاشتراك", "وقف العروض",
) + tuple(lexicons.terms("opt_out"))
OPT_OUT_LINES = (
    "reply stop", "send stop", "reply with stop", "text stop", "type stop",
    "reply unsubscribe", "to unsubscribe", "to opt out", "stop promotions",
    "اكتب إلغاء", "للإلغاء", "ابعت إلغاء", "اكتب توقف", "لإيقاف الرسائل", "لإلغاء الاشتراك",
    "ابعت stop", "اكتب stop", "أرسل stop", "ارسل stop", "رد بـ stop", "رد بكلمة stop", "أرسل إلغاء",
    "ارسل الغاء", "ابعت الغاء", "اكتب الغاء",
    "répondez stop", "envoyez stop", "pour vous désabonner", "responda stop", "envíe baja",
    "responda baixa", "envie sair", "antworten sie stopp", "zum abmelden", "dur yazın",
    "iptal yazın", "abonelikten çıkmak için",
    "रोकने के लिए stop", "stop भेजें", "बंद करने के लिए", "अनसब्सक्राइब करने के लिए",
)


def _has_opt_out(bot: Bot) -> bool:
    for flow in bot.flows:
        words = " ".join(flow.keywords)
        if flow.trigger == "keyword" and find_phrases(words, OPT_OUT_WORDS):
            return True
        for node in flow.nodes:
            if node.type in {"opt_out", "unsubscribe", "stop"}:
                return True
            if find_phrases(node.text, OPT_OUT_LINES):
                return True
            if any(find_phrases(option, OPT_OUT_WORDS) for option in node.options):
                return True
    for template in bot.templates:
        if find_phrases(template.body + "\n" + template.footer, OPT_OUT_LINES):
            return True
        if any(
            button.type == "quick_reply" and find_phrases(button.text, OPT_OUT_WORDS)
            for button in template.buttons
        ):
            return True
    return False


def _has_escalation(bot: Bot) -> bool:
    for flow in bot.flows:
        if find_phrases(
            " ".join(flow.keywords), ("human", "agent", "support", "موظف", "دعم")
        ):
            return True
        for node in flow.nodes:
            if node.type in {"handoff", "human_handoff", "transfer", "agent_handoff", "escalate"}:
                return True
            if find_phrases(node.text, ESCALATION_LINES):
                return True
            if any(find_phrases(option, ESCALATION_LINES + ("human", "agent", "موظف"))
                   for option in node.options):
                return True
    for template in bot.templates:
        if any(button.type == "phone_number" for button in template.buttons):
            return True
    return False


ESCALATION_LINES = (
    "talk to a human", "speak to an agent", "talk to an agent", "customer service",
    "call us on", "call us at", "email us at", "support form", "live agent",
    "تحويل لموظف", "كلم موظف", "التحدث مع موظف", "خدمة العملاء", "اتصل بنا",
) + tuple(lexicons.terms("escalation"))


def detected_verticals(bot: Bot) -> dict[str, tuple[str, str]]:
    """vertical key -> (location, snippet) for the first hit."""
    hits: dict[str, tuple[str, str]] = {}
    units = list(bot.text_units())
    profile_blob = _profile_blob(bot)
    for vertical in verticals.VERTICALS:
        for phrase in find_phrases(profile_blob, vertical.keywords):
            hits[vertical.key] = ("business profile", snippet(profile_blob, phrase))
            break
        if vertical.key in hits:
            continue
        for unit in units:
            phrase = next(iter(find_phrases(unit.text, vertical.keywords)), None)
            if phrase:
                hits[vertical.key] = (unit.location, snippet(unit.text, phrase))
                break
    for declared in bot.declared_verticals:
        if declared in verticals.VERTICALS_BY_KEY and declared not in hits:
            hits[declared] = ("business profile (declared vertical)", declared)
    return hits


def _marketing_flows(bot: Bot) -> list[Flow]:
    return [flow for flow in bot.flows if flow.is_outbound]


# --------------------------------------------------------------------------
# rules: opt-in and opt-out
# --------------------------------------------------------------------------

COLD_SOURCES = {
    "purchased", "purchased_list", "purchased-list", "bought", "scraped",
    "scraping", "imported", "imported_contacts", "rented", "cold", "cold_list",
    "directory", "harvested",
}


def rule_opt_in(bot: Bot) -> list[Finding]:
    findings = []
    for flow in bot.flows:
        if not flow.is_outbound:
            continue
        where = f'flow "{flow.name}" ({flow.trigger}, audience: {flow.audience_source})'
        if flow.audience_source in COLD_SOURCES:
            findings.append(
                Finding(
                    rule_id="opt_in_missing",
                    title="Outbound campaign built on a list you did not collect on WhatsApp",
                    severity="critical",
                    clause="opt_in",
                    location=where,
                    evidence=f"audience source: {flow.audience_source}",
                    fix=(
                        "Stop sending to this list until each number has its own opt-in record. "
                        "Collect consent at the point of capture, for example a checkbox that "
                        'says: "Send me offers and updates from my business on WhatsApp. Message '
                        'and data rates may apply. Reply STOP to opt out." Store the number, the '
                        "timestamp, the page or message where it was given, and the exact wording "
                        "the person agreed to. Re-confirm the old list with one template that asks "
                        "them to reply YES before you market to them again."
                    ),
                )
            )
        elif flow.opt_in_collected is False:
            findings.append(
                Finding(
                    rule_id="opt_in_missing",
                    title="Broadcast flow with opt-in switched off",
                    severity="critical",
                    clause="opt_in",
                    location=where,
                    evidence="opt_in.collected = false",
                    fix=(
                        "Add the opt-in step before the first send: capture consent with its "
                        "wording, timestamp and source, and gate the flow on it. A number in your "
                        "CRM is not an opt-in for WhatsApp."
                    ),
                )
            )
        elif flow.opt_in_collected is None:
            findings.append(
                Finding(
                    rule_id="opt_in_missing",
                    title="No opt-in evidence recorded for an outbound flow",
                    severity="high",
                    clause="opt_in",
                    location=where,
                    evidence="the spec has no opt_in block for this flow",
                    fix=(
                        "Record the consent this flow relies on in the spec: "
                        '"opt_in": {"collected": true, "proof": "checkout checkbox, 2026-11-02, '
                        'version 3", "scope": ["marketing", "order_updates"]}. If you cannot point '
                        "to a record per number, treat it as no consent and send a re-confirmation "
                        "template first."
                    ),
                )
            )
        elif flow.opt_in_scope and "marketing" not in flow.opt_in_scope:
            findings.append(
                Finding(
                    rule_id="opt_in_scope",
                    title="Opt-in scope does not cover marketing",
                    severity="medium",
                    clause="opt_in",
                    location=where,
                    evidence=f"opt_in.scope = {list(flow.opt_in_scope)}",
                    fix=(
                        "The consent on file is narrower than what this flow sends. Either send "
                        "only what the scope covers (order updates, appointment reminders), or ask "
                        "for marketing consent separately."
                    ),
                )
            )
    return findings


def _promotional_copy(bot: Bot) -> list:
    """Copy units that read as a promotion, for a file that has no flows at all."""
    return [unit for unit in bot.text_units() if _is_promotional(unit.text)]


def rule_opt_out(bot: Bot) -> list[Finding]:
    if not (_marketing_flows(bot) or any(t.category == "marketing" for t in bot.templates)):
        # Pasted copy with no spec: judge the copy itself rather than staying silent.
        findings = []
        for unit in _promotional_copy(bot):
            if find_phrases(unit.text, OPT_OUT_LINES):
                continue
            findings.append(
                Finding(
                    rule_id="opt_out_missing",
                    title="Promotional copy with no way to stop",
                    severity="medium",
                    clause="opt_out",
                    location=unit.location,
                    evidence=snippet(unit.text, next(iter(find_phrases(unit.text, PROMO_PHRASES)), unit.text[:1])),
                    fix=(
                        'Add the stop instruction to the message itself: "Reply STOP to opt out." '
                        "Every marketing message needs a way out in the same thread, not on a page "
                        "somewhere else."
                    ),
                    note=(
                        "Judged from the copy alone: this file has no flows, so the tool cannot see "
                        "whether your bot already handles STOP elsewhere."
                    ),
                )
            )
        return findings
    if _has_opt_out(bot):
        return []
    if bot.templates_only and not bot.flows:
        # A template export or the editor holds no flows, so the tool cannot see how STOP is
        # handled; the per-template stop-line rule judges what it can see.
        return []
    return [
        Finding(
            rule_id="opt_out_missing",
            title="Nothing in the bot handles an opt-out request",
            severity="critical",
            clause="opt_out",
            location="bot-wide",
            evidence="no opt-out keyword, node or 'reply STOP' line anywhere in the spec",
            fix=(
                "Add a keyword flow that fires on STOP, UNSUBSCRIBE, إلغاء and توقف, suppresses the "
                "number in every audience, and replies once: \"You are unsubscribed and will not "
                'receive further messages from us. Reply START to opt back in." Then put "Reply '
                'STOP to opt out" in every marketing template.'
            ),
        )
    ]


# --------------------------------------------------------------------------
# rules: templates and the 24-hour window
# --------------------------------------------------------------------------

FREEFORM_TYPES = {
    "send_text", "send_message", "text", "send_image", "send_video", "send_audio",
    "send_document", "send_media", "media", "image", "video", "document", "audio",
    "send_sticker", "send_location", "interactive", "send_buttons", "send_list",
    "buttons", "list", "send_interactive", "send_product", "send_catalog",
}
# A step of this kind waits for the customer. Their reply opens a new 24-hour window,
# so free-form steps after it are allowed.
WAITS_FOR_REPLY = {
    "collect", "wait", "wait_for_reply", "wait_reply", "ask", "question", "input",
    "menu_reply", "await_reply",
}


def rule_freeform_outside_window(bot: Bot) -> list[Finding]:
    findings = []
    for flow in bot.flows:
        if not flow.is_outbound:
            continue
        freeform = []
        for node in flow.nodes:
            if node.type in WAITS_FOR_REPLY:
                break
            if node.type in FREEFORM_TYPES:
                freeform.append(node)
        if not freeform:
            continue
        first = freeform[0]
        findings.append(
            Finding(
                rule_id="freeform_outside_window",
                title="Free-form message sent on a trigger the customer did not start",
                severity="critical",
                clause="24h_window",
                location=f'flow "{flow.name}" ({flow.trigger})',
                evidence=(
                    _first_line(first.text) if first.text.strip()
                    else f"{first.type} step with no template"
                ),
                fix=(
                    "A flow that starts on a schedule, an API call or a broadcast is outside the "
                    "24-hour window, so every send in it must be an approved template (images, "
                    "buttons and lists included). Convert these steps to a template, or move them "
                    "after a step that waits for the customer's reply."
                ),
                note=(
                    f"{len(freeform)} free-form step(s) before the customer replies."
                    if len(freeform) > 1
                    else ""
                ),
            )
        )
    return findings


def rule_template_purpose(bot: Bot) -> list[Finding]:
    findings = []
    for template in bot.templates:
        if template.category not in {"utility", "authentication"}:
            continue
        text = template.all_text()
        if not _is_promotional(text):
            continue
        promo = PROMO_PHRASES
        hits = find_phrases(text, promo)
        findings.append(
            Finding(
                rule_id="template_purpose",
                title=f'Template "{template.name}" is filed as {template.category} but sells',
                severity="high",
                clause="template_purpose",
                location=f'template "{template.name}" ({template.category})',
                evidence=snippet(text, hits[0]) if hits else _first_line(text),
                fix=(
                    "Utility and authentication templates are approved for one purpose. Either "
                    "strip the offer and keep the factual update, or submit the copy as a "
                    "marketing template. A rejected or paused template blocks the flow that "
                    "depends on it."
                ),
            )
        )
    return findings


# --------------------------------------------------------------------------
# rules: automation needs a way out
# --------------------------------------------------------------------------

def rule_escalation(bot: Bot) -> list[Finding]:
    if not bot.flows or _has_escalation(bot):
        return []
    contact = _profile_contact(bot)
    severity = "medium" if contact else "high"
    return [
        Finding(
            rule_id="escalation_missing",
            title="Automation with no route to a person",
            severity=severity,
            clause="escalation",
            location="bot-wide",
            evidence=(
                "no handoff node and no 'talk to a human' path in any flow"
                + ("" if contact else "; the profile has no phone, email or website either")
            ),
            fix=(
                'Add one escalation step to every automated flow: a "Talk to a human" option that '
                "opens a chat assignment, plus the support phone or email in the message. Keep it "
                "reachable in one tap from the first reply, not after five menus."
            ),
        )
    ]


# --------------------------------------------------------------------------
# rules: data
# --------------------------------------------------------------------------

CARD_FIELDS = (
    "card", "card_number", "cardnumber", "pan", "cvv", "cvc", "security_code",
    "expiry", "expiry_date", "credit_card", "debit_card", "iban", "account_number",
    "bank_account", "pin", "wallet_pin",
)

ID_FIELDS = (
    "national_id", "national_id_number", "id_number", "id_card", "passport",
    "passport_number", "ssn", "social_security", "emirates_id", "iqama",
    "residence_permit", "driver_license", "license_number", "birth_certificate",
)

CARD_ASKS = (
    "card number", "credit card number", "debit card number", "cvv", "cvc",
    "security code on the back", "full card details", "send your card",
    "send us your card", "share your card details", "bank account number", "iban",
    "your pin", "card details here", "enter your card", "رقم الكارت", "بيانات الكارت",
    "कार्ड नंबर भेजें", "पूरा कार्ड नंबर", "सीवीवी", "एटीएम पिन",
)

ID_ASKS = (
    "send a photo of your id", "send your id", "upload your passport",
    "passport number", "national id number", "id card photo", "your ssn",
    "social security number", "emirates id", "residence permit number",
    "صورة البطاقة", "رقم البطاقة",
    "आधार नंबर भेजें", "आधार कार्ड की फोटो", "पैन कार्ड की फोटो", "पासपोर्ट नंबर",
)

PAYMENT_FIX = (
    "Remove the field. Send a payment link from your payment provider instead, so the card is "
    'entered on their page and never touches the chat: "Here is your secure payment link for '
    'order #1042: <link> (valid 30 minutes)." If you must take payment in the thread, use a '
    "provider's in-chat payment button, not a typed card number."
)

ID_FIX = (
    "Move identity checks to a flow with consent and a retention limit: a signed upload link "
    "that states why the document is needed, who sees it and when it is deleted. Do not collect "
    "the number or a photo of the document as chat text."
)


# Meta's template review: "Requesting partial identifiers (ex: last 4 digits of their Social
# Security number) is OK." A request that says it wants only the last digits is not a finding.
PARTIAL_ID = re.compile(
    r"(?:last|final)\s+(?:4|four|3|three|2|two)\b|\b(?:4|four)\s+(?:last|final)\b"
    r"|آخر\s+(?:4|٤|أربع|اربع|3|٣|ثلاث)|(?:derniers|últimos|ultimos|letzten|son)\s+(?:4|3|quatre|cuatro|quatro|vier|dört)"
    r"|(?:आखिरी|आख़िरी|अंतिम)\s+(?:4|चार|3|तीन)|(?:4|चार)\s+अंक",
    re.IGNORECASE,
)


def _full_identifier_hits(bot: Bot, phrases: Iterable[str]) -> list[tuple[str, str, str]]:
    """Copy hits for an identifier request, minus the ones that ask only for the last digits."""
    found = []
    for unit in bot.text_units():
        for phrase in find_phrases(unit.text, phrases):
            at = unit.text.lower().find(phrase.lower())
            window = unit.text[max(0, at - 60): at + len(phrase) + 30] if at >= 0 else unit.text
            if PARTIAL_ID.search(window):
                continue
            found.append((unit.location, phrase, snippet(unit.text, phrase)))
    return found


def rule_payment_data(bot: Bot) -> list[Finding]:
    findings = []
    for item in bot.data_collection:
        field = str(item.get("field") or "").lower().replace("-", "_").replace(" ", "_")
        if field in CARD_FIELDS:
            findings.append(
                Finding(
                    rule_id="payment_data",
                    title="The bot collects full card or bank details in chat",
                    severity="critical",
                    clause="sensitive_identifiers",
                    location=f"data_collection.{field}",
                    evidence=f"field: {field}",
                    fix=PAYMENT_FIX,
                )
            )
    findings.extend(
        _grouped(
            _full_identifier_hits(bot, CARD_ASKS),
            rule_id="payment_data",
            title="Message copy asks for card or bank details",
            severity="critical",
            clause="sensitive_identifiers",
            fix=PAYMENT_FIX,
        )
    )
    return findings


def rule_id_data(bot: Bot) -> list[Finding]:
    findings = []
    for item in bot.data_collection:
        field = str(item.get("field") or "").lower().replace("-", "_").replace(" ", "_")
        if field in ID_FIELDS:
            findings.append(
                Finding(
                    rule_id="id_data",
                    title="The bot collects identity documents",
                    severity="high",
                    clause="sensitive_identifiers",
                    location=f"data_collection.{field}",
                    evidence=f"field: {field}",
                    fix=ID_FIX,
                )
            )
    findings.extend(
        _grouped(
            _full_identifier_hits(bot, ID_ASKS),
            rule_id="id_data",
            title="Message copy asks for an identity document",
            severity="high",
            clause="sensitive_identifiers",
            fix=ID_FIX,
        )
    )
    return findings


def rule_privacy_policy(bot: Bot) -> list[Finding]:
    if bot.profile_value("privacy_policy_url", "privacy_url", "privacy"):
        return []
    if not (bot.data_collection or _marketing_flows(bot)):
        return []
    return [
        Finding(
            rule_id="privacy_policy",
            title="No published privacy policy linked anywhere in the bot",
            severity="high",
            clause="privacy_policy",
            location="business profile",
            evidence="profile.privacy_policy_url is missing",
            fix=(
                "Publish a privacy policy that names WhatsApp as a channel, what you collect, "
                "why, how long you keep it and how someone asks you to delete it. Add it to the "
                'business profile and to the first message of any flow that collects data: "How '
                'we handle your data: <link>".'
            ),
        )
    ]


DATA_REUSE_PHRASES = (
    "retarget", "retargeting", "lookalike audience", "custom audience",
    "upload your contacts to facebook", "sell your data", "share your data with partners",
    "add you to our ad audience", "sync whatsapp contacts to crm", "enrich your profile",
    "for advertising purposes", "build audiences from whatsapp",
)


def rule_data_reuse(bot: Bot) -> list[Finding]:
    return _grouped(
        _unit_hits(bot, DATA_REUSE_PHRASES),
        rule_id="data_reuse",
        title="Copy suggests WhatsApp data is reused for ads or profiling",
        severity="high",
        clause="data_reuse",
        fix=(
            "Delete the claim. WhatsApp profile and messaging data may only be used to support "
            "the conversation. Keep ad audiences built from your own website or CRM consent, not "
            "from WhatsApp activity."
        ),
    )


HEALTH_PHRASES = (
    "symptoms", "diagnosis", "diagnose", "prescription", "lab results", "test results",
    "medical records", "medical history", "dosage", "blood test", "x-ray", "telemedicine",
    "patient file", "sick note", "treatment plan",
    "أعراض", "اعراض", "الجرعة", "جرعة", "روشتة", "تحاليل", "نتيجة التحليل",
)


def rule_health(bot: Bot) -> list[Finding]:
    return _grouped(
        _unit_hits(bot, HEALTH_PHRASES),
        rule_id="health_data",
        title="Health information is requested or sent in chat",
        severity="high",
        clause="health_data",
        fix=(
            "Replace the request with a booking step that collects only what a booking needs "
            "(name, time, branch). Keep clinical detail in a system built for it, and tell the "
            "person where that happens."
        ),
        note=(
            "This clause applies where local rules restrict health data to systems with "
            "heightened requirements. In practice, keep clinical detail out of chat."
        ),
    )


CROSS_CUSTOMER_PHRASES = (
    "share your details with other customers", "we will post your order in the group",
    "other buyers can see your number", "forward your message to another customer",
    "we share customer chats", "post screenshots of orders", "public group so other buyers",
)


def rule_cross_customer(bot: Bot) -> list[Finding]:
    findings = _grouped(
        _unit_hits(bot, CROSS_CUSTOMER_PHRASES),
        rule_id="cross_customer",
        title="One customer's chat content reaches another customer",
        severity="high",
        clause="cross_customer",
        fix=(
            "Remove it. Keep each thread separate. If you need a group for logistics, use order "
            "numbers and no personal detail, and never forward a customer's message or "
            "screenshot to someone else."
        ),
    )
    for flow in bot.flows:
        for node in flow.nodes:
            if node.type in {"forward", "forward_to_customer", "share_chat"}:
                findings.append(
                    Finding(
                        rule_id="cross_customer",
                        title="A step forwards a customer chat to someone else",
                        severity="high",
                        clause="cross_customer",
                        location=f'flow "{flow.name}" ({node.type})',
                        evidence=f"node type: {node.type}",
                        fix=(
                            "Delete the forward step. Route the content to your own team inbox "
                            "instead of to another customer."
                        ),
                    )
                )
    return findings


# --------------------------------------------------------------------------
# rules: verticals
# --------------------------------------------------------------------------

def rule_prohibited_vertical(bot: Bot) -> list[Finding]:
    findings = []
    for key, (location, text) in detected_verticals(bot).items():
        vertical = verticals.VERTICALS_BY_KEY[key]
        if vertical.regulated:
            continue  # handled by the regulated-vertical rules with more nuance
        findings.append(
            Finding(
                rule_id="prohibited_vertical",
                title=f"Promotes a prohibited category: {vertical.label}",
                severity="critical",
                clause="prohibited_goods",
                location=location,
                evidence=text,
                fix=(
                    f"Remove {vertical.label.lower()} from WhatsApp messaging and from the "
                    "catalog. Section 4 lists it as prohibited on WhatsApp for Business "
                    "regardless of any licence you hold locally. If the product is core to the "
                    "business, sell it on your website and keep WhatsApp for support that does "
                    "not promote it."
                ),
                note=f'Policy list item: "{vertical.policy_item}".',
            )
        )
    return findings


def rule_regulated_vertical(bot: Bot) -> list[Finding]:
    findings = []
    for key, (location, text) in detected_verticals(bot).items():
        vertical = verticals.VERTICALS_BY_KEY[key]
        if not vertical.regulated:
            continue
        countries = bot.operating_countries
        if not countries:
            findings.append(
                Finding(
                    rule_id="regulated_country",
                    title=f"{vertical.label} is a regulated vertical and the target countries are unknown",
                    severity="medium",
                    clause="regulated_countries",
                    location=location,
                    evidence=(
                        f"declared vertical: {vertical.key}" if text == vertical.key else text
                    ),
                    fix=(
                        'Add "operating_countries" to the profile so this can be checked '
                        "properly, and keep messaging inside the countries Meta allows for this "
                        "vertical."
                    ),
                    note=f'Policy list item: "{vertical.policy_item}".',
                )
            )
        else:
            allowed = {name.lower() for name in vertical.allowed_countries}
            outside = [c for c in countries if verticals.country_name(c).lower() not in allowed]
            if outside:
                findings.append(
                    Finding(
                        rule_id="regulated_country",
                        title=f"{vertical.label} messaging is not allowed in {', '.join(outside)}",
                        severity="high",
                        clause="regulated_countries",
                        location=location,
                        evidence=f"operating countries: {', '.join(countries)}\n{text}",
                        fix=(
                            "Stop messaging about this vertical into the countries listed, or "
                            "move that audience to a channel where it is allowed. The allowed "
                            "country list is short and specific; check it before every campaign."
                        ),
                        note=(
                            "Allowed countries for this vertical: "
                            f"{', '.join(vertical.allowed_countries)}."
                        ),
                    )
                )

        age_gated = any(
            node.type in {"age_gate", "age_check"}
            or find_phrases(node.text, ("18+", "over 18", "are you 18", "confirm your age"))
            for flow in bot.flows
            for node in flow.nodes
        ) or bool(find_phrases(_profile_blob(bot), ("18+", "over 18")))
        if not age_gated:
            findings.append(
                Finding(
                    rule_id="regulated_age",
                    title=f"No age gate before messaging about {vertical.label.lower()}",
                    severity="high",
                    clause="regulated_age",
                    location=location,
                    evidence=text,
                    fix=(
                        "Add an age gate before the first marketing message: ask once, store the "
                        "answer with a timestamp, and suppress anyone under 18 from these "
                        "audiences. Meta requires this for every regulated vertical."
                    ),
                )
            )

        if bot.channel == "business_app":
            findings.append(
                Finding(
                    rule_id="regulated_business_app",
                    title=f"{vertical.label} may not be messaged on the WhatsApp Business App",
                    severity="high",
                    clause="regulated_business_app",
                    location=location,
                    evidence=f"channel: {bot.channel}",
                    fix=(
                        "Move this messaging to the WhatsApp Business Platform (Cloud API) with a "
                        "provider, or keep the Business App for support that does not mention the "
                        "regulated product."
                    ),
                )
            )

        if key == "gambling" and not bot.profile.get("meta_gambling_permission"):
            findings.append(
                Finding(
                    rule_id="gambling_permission",
                    title="Online gambling promotion without Meta's permission on file",
                    severity="critical",
                    clause="gambling_permission",
                    location=location,
                    evidence=text,
                    fix=(
                        "Do not run gambling promotion until Meta has granted permission through "
                        "the application form, and until you can show the licence for each country "
                        'you message. Record the approval in the profile as '
                        '"meta_gambling_permission": true with its reference.'
                    ),
                )
            )
    return findings


# --------------------------------------------------------------------------
# rules: identity, deception, other prohibited content
# --------------------------------------------------------------------------

IMPERSONATION_PHRASES = (
    "official whatsapp", "whatsapp support team", "whatsapp verification team",
    "meta support", "facebook security", "account verification team",
    "we are the official", "authorized by whatsapp", "authorised by whatsapp",
    "your whatsapp account will be closed", "whatsapp rewards",
)


def rule_impersonation(bot: Bot) -> list[Finding]:
    return _grouped(
        _unit_hits(bot, IMPERSONATION_PHRASES),
        rule_id="impersonation",
        title="Copy claims to be WhatsApp, Meta, or an official representative",
        severity="high",
        clause="impersonation",
        fix=(
            "Say who you are in plain words, and link your own website. A business may describe "
            "itself as an official partner only with the agreement that allows it, and never as "
            "WhatsApp or Meta."
        ),
    )


def rule_deception(bot: Bot) -> list[Finding]:
    return _grouped(
        _unit_hits(bot, verticals.DECEPTION_PHRASES),
        rule_id="deceptive_copy",
        title="Pressure or prize wording that reads as a scam",
        severity="high",
        clause="prohibited_goods",
        fix=(
            "Rewrite as a plain statement of fact with the real deadline and the real "
            'consequence, for example: "Your order #1042 ships today. Tracking: <link>." If there '
            "is a genuine deadline, say the date, not a countdown."
        ),
        note=(
            "Section 4 prohibits services that are fraudulent, misleading, deceptive or that exert "
            "undue pressure; the Messaging Guidelines add fraud and spam."
        ),
    )


def rule_offensive(bot: Bot) -> list[Finding]:
    return _grouped(
        _unit_hits(bot, verticals.OFFENSIVE_TERMS),
        rule_id="offensive_content",
        title="Sexually explicit or nude content",
        severity="high",
        clause="offensive",
        fix=(
            "Remove it. This content is prohibited on WhatsApp for Business whatever the product "
            "or campaign."
        ),
    )


def rule_discrimination(bot: Bot) -> list[Finding]:
    return _grouped(
        _unit_hits(bot, verticals.DISCRIMINATION_PHRASES),
        rule_id="discrimination",
        title="Copy excludes people by a personal characteristic",
        severity="high",
        clause="discrimination",
        fix=(
            "Remove it. Target by need and behaviour, not by nationality, gender, religion or "
            "age, and state eligibility only where the law requires it (for example a legal age "
            "limit)."
        ),
    )


def rule_political(bot: Bot) -> list[Finding]:
    return _grouped(
        _unit_hits(bot, verticals.POLITICAL_PHRASES),
        rule_id="political_use",
        title="Political, campaign or security-agency use",
        severity="critical",
        clause="political",
        fix=(
            "Remove it. Political parties, candidates, campaigns and law enforcement cannot use "
            "the WhatsApp Business Platform. If you run messaging for a government body, it must "
            "go through a Solution Provider."
        ),
    )


def rule_news(bot: Bot) -> list[Finding]:
    return _grouped(
        _unit_hits(bot, verticals.NEWS_PHRASES),
        rule_id="news_page",
        title="News publisher registration",
        severity="medium",
        clause="news_page",
        fix=(
            "If publishing news is the main business, register the page as a News Page through "
            "Facebook before messaging on WhatsApp."
        ),
    )


# --------------------------------------------------------------------------
# rules: profile and volume
# --------------------------------------------------------------------------

def rule_profile_contact(bot: Bot) -> list[Finding]:
    if bot.text_only or bot.templates_only or _profile_contact(bot):
        return []
    return [
        Finding(
            rule_id="profile_contact",
            title="Business profile has no support contact",
            severity="medium",
            clause="profile_contact",
            location="business profile",
            evidence="no email, website or phone in the profile",
            fix=(
                "Add a monitored support email, your website and a phone number to the profile, "
                "and keep them current. This is the first thing a reviewer checks and the first "
                "thing a worried customer looks for."
            ),
        )
    ]


def rule_bulk_volume(bot: Bot) -> list[Finding]:
    findings = []
    for flow in bot.flows:
        if not flow.is_outbound:
            continue
        if flow.audience_size is None or flow.audience_size < 5000:
            continue
        if flow.opt_in_collected:
            continue
        findings.append(
            Finding(
                rule_id="bulk_risk",
                title=f"One flow sends to {flow.audience_size:,} people without proven consent",
                severity="medium",
                clause="bulk_messaging",
                location=f'flow "{flow.name}"',
                evidence=f"audience size: {flow.audience_size:,}",
                fix=(
                    "Send in small batches to people you can prove opted in, and watch the block "
                    "and report rate between batches. A large blast to a list you cannot evidence "
                    "is the fastest route to a quality rating drop and a restriction."
                ),
            )
        )
    return findings


# --------------------------------------------------------------------------
# rules: template review (structure, limits, category)
# --------------------------------------------------------------------------

def _tloc(template: Template, part: str = "") -> str:
    base = f'template "{template.name}" ({template.category})'
    return f"{base} {part}".strip()


def rule_template_variables(bot: Bot) -> list[Finding]:
    findings = []
    for template in bot.templates:
        problems = []
        body_problems = tpl.variable_problems(template.body, part="body")
        if template.category == "authentication":
            # Meta's own authentication text is "{{1}} is your verification code.", so a
            # leading code placeholder is the preset, not a dangling parameter.
            body_problems = [p for p in body_problems if "dangling" not in p]
        problems += body_problems
        problems += tpl.variable_problems(template.header, part="header")
        if len(tpl.variables(template.header)) > 1:
            problems.append("header: more than one placeholder (the header takes one)")
        if tpl.variables(template.footer):
            problems.append("footer: placeholders are not allowed in the footer")
        if not problems:
            continue
        findings.append(
            Finding(
                rule_id="template_variables",
                title=f'Template "{template.name}" has placeholder errors Meta rejects',
                severity="high",
                clause="template_variables",
                location=_tloc(template),
                evidence="\n".join(problems),
                fix=(
                    "Number placeholders {{1}}, {{2}}, {{3}} in order with no gaps, keep at least "
                    "a few words around each one, and never open or close the message with one: "
                    'write "Hi {{1}}, your order {{2}} ships today." rather than "{{1}} {{2}}". '
                    "Give a sample value for every placeholder when you submit."
                ),
            )
        )
    return findings


def rule_template_samples(bot: Bot) -> list[Finding]:
    findings = []
    for template in bot.templates:
        count = len(set(tpl.variables(template.body) + tpl.variables(template.header)))
        # Only for Meta's own template JSON, where samples are part of the submission.
        if not template.meta_format or not count or template.examples:
            continue
        findings.append(
            Finding(
                rule_id="template_samples",
                title=f'Template "{template.name}" has placeholders but no sample values',
                severity="low",
                clause="template_variables",
                location=_tloc(template),
                evidence=f"{count} placeholder(s), no examples in the spec",
                fix=(
                    "Add a realistic sample for each placeholder (a real-looking name, order "
                    'number and date, not "test"). Reviewers judge the template by the samples, '
                    'and in this tool you can record them as "examples": ["Mona", "#1042"].'
                ),
            )
        )
    for template in bot.templates:
        if template.meta_format and template.header_format in {"image", "video", "document"} and not template.header_sample:
            findings.append(
                Finding(
                    rule_id="template_samples",
                    title=f'Template "{template.name}" has a {template.header_format} header with no sample file',
                    severity="low",
                    clause="template_variables",
                    location=_tloc(template),
                    evidence="HEADER has no example.header_handle",
                    fix=(
                        "Upload a sample with Meta's Resumable Upload API and put the handle it returns in the "
                        'header: "example": {"header_handle": ["<handle>"]}. Meta needs a sample file to review a '
                        "media header."
                    ),
                )
            )
    return findings


def rule_template_limits(bot: Bot) -> list[Finding]:
    findings = []
    L = tpl.LIMITS
    for template in bot.templates:
        problems = []
        if len(template.body) > L["body"]:
            problems.append(f"body is {len(template.body)} characters (limit {L['body']})")
        if not template.body.strip() and template.category != "authentication":
            problems.append("body is empty (the body is the one required part)")
        if template.header_format == "text" and len(template.header) > L["header"]:
            problems.append(f"header is {len(template.header)} characters (limit {L['header']})")
        if len(template.footer) > L["footer"]:
            problems.append(f"footer is {len(template.footer)} characters (limit {L['footer']})")
        if template.header_format == "location" and template.category == "authentication":
            problems.append("a location header in an authentication template (only utility and marketing take one)")
        kinds = [b.type for b in template.buttons]
        if len(kinds) > L["buttons"]:
            problems.append(f"{len(kinds)} buttons (limit {L['buttons']})")
        if kinds.count("url") > L["url_buttons"]:
            problems.append(f"{kinds.count('url')} URL buttons (limit {L['url_buttons']})")
        if kinds.count("phone_number") > L["phone_buttons"]:
            problems.append(f"{kinds.count('phone_number')} phone buttons (limit {L['phone_buttons']})")
        if kinds.count("copy_code") > L["copy_code_buttons"]:
            problems.append(f"{kinds.count('copy_code')} copy-code buttons (limit 1)")
        quick = [i for i, k in enumerate(kinds) if k == "quick_reply"]
        if quick and len(quick) != len(kinds):
            if quick != list(range(quick[0], quick[0] + len(quick))):
                problems.append("quick-reply buttons are mixed in between other buttons; group them")
        for number, button in enumerate(template.buttons, start=1):
            if len(button.text) > L["button_text"]:
                problems.append(
                    f'button {number} text is {len(button.text)} characters (limit {L["button_text"]})'
                )
            if button.type == "url" and button.url:
                if len(button.url) > L["url_length"]:
                    problems.append(f"button {number} URL is longer than {L['url_length']} characters")
                url_vars = tpl.variables(button.url)
                if len(url_vars) > 1:
                    problems.append(f"button {number} URL has {len(url_vars)} placeholders (one allowed)")
                elif url_vars and not button.url.rstrip().endswith("}}"):
                    problems.append(f"button {number} URL placeholder must be at the very end")
        if not problems:
            continue
        findings.append(
            Finding(
                rule_id="template_limits",
                title=f'Template "{template.name}" breaks Meta\'s size or button limits',
                severity="high",
                clause="template_limits",
                location=_tloc(template),
                evidence="\n".join(problems),
                fix=(
                    "Cut the part that is over the limit. Move long detail to a link page and keep "
                    "the template to the one thing the customer needs now. Use at most 2 URL "
                    "buttons and 1 phone button, and put quick replies together."
                ),
            )
        )
    return findings


def rule_template_format(bot: Bot) -> list[Finding]:
    findings = []
    for template in bot.templates:
        problems = []
        for part, text in (("header", template.header), ("footer", template.footer)):
            if not text:
                continue
            if tpl.EMOJI.search(text):
                problems.append(f"{part} has an emoji")
            if "\n" in text:
                problems.append(f"{part} has a line break")
            if re.search(r"[*_~`]", text):
                problems.append(f"{part} has formatting markup (* _ ~ `)")
        for number, button in enumerate(template.buttons, start=1):
            label = button.text or ""
            if tpl.EMOJI.search(label):
                problems.append(f"button {number} label has an emoji")
            if tpl.variables(label):
                problems.append(f"button {number} label has a placeholder (labels are fixed text)")
            if re.search(r"[*~`]", label) or "\n" in label:
                problems.append(f"button {number} label has formatting markup or a line break")
        if not tpl.NAME_OK.match(template.name):
            problems.append(
                f'name "{template.name}" must be lowercase letters, numbers and underscores only'
            )
        body = template.body or ""
        for mark in ("*", "~", "```"):
            if body.count(mark) % 2:
                problems.append(f"body has an unmatched {mark} formatting marker")
        if re.search(r"\n\s*\n\s*\n", body):
            problems.append("body has more than one blank line in a row")
        emoji_count = len(tpl.EMOJI.findall(body))
        if emoji_count > 10:
            problems.append(f"body has {emoji_count} emoji; reviewers read heavy emoji as spam")
        if not problems:
            continue
        findings.append(
            Finding(
                rule_id="template_format",
                title=f'Template "{template.name}" has formatting that review rejects',
                severity="medium",
                clause="template_limits",
                location=_tloc(template),
                evidence="\n".join(problems),
                fix=(
                    "Keep the header and footer to one plain line with no emoji or markup, name "
                    "the template in snake_case (order_shipped_v2), close every *bold* and "
                    "~strike~ marker, and keep emoji to a few."
                ),
            )
        )
    return findings


def rule_template_links(bot: Bot) -> list[Finding]:
    findings = []
    for template in bot.templates:
        urls = tpl.URL.findall(template.all_text()) + [b.url for b in template.buttons if b.url]
        bad = [u for u in urls if any(
            re.search(rf"(?:^|//|\.){re.escape(host)}(?:/|$)", u.lower()) for host in tpl.SHORTENERS
        )]
        if not bad:
            continue
        findings.append(
            Finding(
                rule_id="template_links",
                title=f'Template "{template.name}" uses a link shortener',
                severity="medium",
                clause="template_spam",
                location=_tloc(template),
                evidence="\n".join(bad[:3]),
                fix=(
                    "Use a full link on your own domain (https://yourshop.com/track/1042). A "
                    "shortened link hides where it goes, which is what scam messages do, and "
                    "reviewers and users treat it that way."
                ),
            )
        )
    return findings


def rule_template_category(bot: Bot) -> list[Finding]:
    findings = []
    for template in bot.templates:
        where = _tloc(template)
        otp = tpl.is_otp_like(template)
        if otp and template.category in {"marketing", "utility"}:
            findings.append(
                Finding(
                    rule_id="template_category",
                    title=f'Template "{template.name}" sends a passcode but is not an authentication template',
                    severity="high",
                    clause="template_otp",
                    location=where,
                    evidence=snippet(template.all_text(), next(iter(find_phrases(
                        template.all_text(), tpl.OTP_WORDS)), "code")),
                    fix=(
                        "Create it as an authentication template from Meta's template library, "
                        "with a copy-code or one-tap button. A marketing or utility template that "
                        "carries a passcode is rejected."
                    ),
                )
            )
        if template.category == "authentication":
            problems = []
            text = template.all_text()
            if template.body.strip() and not otp:
                problems.append("does not send a one-time passcode")
            if tpl.URL.search(text) or any(b.type == "url" for b in template.buttons):
                problems.append("has a URL")
            if tpl.EMOJI.search(text):
                problems.append("has emoji")
            if template.header_format in {"image", "video", "document"}:
                problems.append(f"has a {template.header_format} header")
            if _is_promotional(text):
                problems.append("has promotional wording")
            if template.buttons and not any(b.type in {"otp", "copy_code"} for b in template.buttons):
                problems.append("has no copy-code or one-tap passcode button")
            long_samples = [e for e in template.examples if len(e) > tpl.LIMITS["auth_param"]]
            if long_samples:
                problems.append(f"a parameter sample is over {tpl.LIMITS['auth_param']} characters")
            if problems:
                findings.append(
                    Finding(
                        rule_id="template_category",
                        title=f'Authentication template "{template.name}" carries content it may not',
                        severity="high",
                        clause="template_auth",
                        location=where,
                        evidence="; ".join(problems),
                        fix=(
                            "Keep an authentication template to the code and its expiry: "
                            '"{{1}} is your verification code. For your security, do not share '
                            'this code." No links, no media, no emoji, no offers.'
                        ),
                    )
                )
        if template.category == "utility" and tpl.is_generic(template):
            findings.append(
                Finding(
                    rule_id="template_category",
                    title=f'Utility template "{template.name}" is too generic to be utility',
                    severity="medium",
                    clause="template_unclear",
                    location=where,
                    evidence=_first_line(template.body),
                    fix=(
                        "Say what the message is about and tie it to the customer's own order, "
                        'booking or account: "Your order {{1}} has shipped and arrives {{2}}." A '
                        "greeting or a bare placeholder is filed as marketing."
                    ),
                )
            )
    return findings


def rule_template_duplicates(bot: Bot) -> list[Finding]:
    seen: dict[tuple[str, str, str], str] = {}
    findings = []
    for template in bot.templates:
        if template.category == "authentication" or not template.body.strip():
            continue
        key = (" ".join(template.body.split()).lower(), template.footer.strip().lower(), template.language)
        if key in seen:
            findings.append(
                Finding(
                    rule_id="template_duplicate",
                    title=f'Template "{template.name}" repeats the text of "{seen[key]}"',
                    severity="medium",
                    clause="template_spam",
                    location=_tloc(template),
                    evidence=_first_line(template.body),
                    fix=(
                        "Meta rejects a template whose body and footer match one you already "
                        "have. Reuse the existing template, or change the wording."
                    ),
                )
            )
        else:
            seen[key] = template.name
    return findings


def rule_template_opt_out_hint(bot: Bot) -> list[Finding]:
    findings = []
    for template in bot.templates:
        if template.category != "marketing" or tpl.is_otp_like(template):
            continue
        has_button = any(
            b.type == "quick_reply" and find_phrases(b.text, OPT_OUT_WORDS)
            for b in list(template.buttons) + [b for card in template.cards for b in card.buttons]
        )
        if has_button or find_phrases(template.body + "\n" + template.footer, OPT_OUT_LINES):
            continue
        findings.append(
            Finding(
                rule_id="template_opt_out_hint",
                title=f'Marketing template "{template.name}" gives no way to stop',
                severity="low",
                clause="opt_out",
                location=_tloc(template),
                evidence="no STOP line in the footer and no stop button",
                fix=(
                    'End the body with "Reply STOP to opt out": a limited-time offer takes no footer and no '
                    "quick-reply button. People who can stop easily block and report less."
                ) if template.offer_text is not None else (
                    'Add a quick-reply button "Stop promotions" (or the footer "Reply STOP to '
                    'opt out") and wire it to your opt-out flow. People who can stop in one tap '
                    "block and report less, and blocks are what lower your quality rating."
                ),
            )
        )
    return findings


def rule_template_status(bot: Bot) -> list[Finding]:
    findings = []
    names = {t.name for t in bot.templates}
    for flow in bot.flows:
        for index, node in enumerate(flow.nodes, start=1):
            if not node.template:
                continue
            where = f'flow "{flow.name}" step {index} ({node.label})'
            template = bot.template(node.template)
            if template is None:
                if bot.templates:  # only meaningful when the spec lists templates at all
                    findings.append(
                        Finding(
                            rule_id="template_status",
                            title=f'Flow uses template "{node.template}" that the spec does not define',
                            severity="low",
                            clause="template_purpose",
                            location=where,
                            evidence=f"known templates: {', '.join(sorted(names)) or 'none'}",
                            fix="Add the template to the spec so its copy and category are checked too.",
                        )
                    )
                continue
            if template.status in {"rejected", "paused", "disabled", "pending", "in_appeal", "pending_deletion"}:
                findings.append(
                    Finding(
                        rule_id="template_status",
                        title=f'Flow sends template "{template.name}", which is {template.status}',
                        severity="high",
                        clause="template_purpose",
                        location=where,
                        evidence=f"template status: {template.status}",
                        fix=(
                            "Only approved templates can start a conversation. Fix and resubmit "
                            "the template, or switch the step to an approved one; a paused "
                            "template usually means recipients blocked or reported it."
                        ),
                    )
                )
    return findings


# --------------------------------------------------------------------------
# rules: how the messages are sent, and the account's health signals
# --------------------------------------------------------------------------

UNOFFICIAL_METHODS = {
    "unofficial", "unofficial_api", "gb_whatsapp", "gbwhatsapp", "whatsapp_plus", "fm_whatsapp",
    "modded", "mod", "web_automation", "whatsapp_web_automation", "browser_extension",
    "chrome_extension", "bulk_sender", "selenium", "puppeteer", "baileys", "whatsapp_web_js",
    "wppconnect", "venom", "yowsup", "emulator",
}


def rule_sending_method(bot: Bot) -> list[Finding]:
    raw = bot.profile.get("sending_method") or bot.profile.get("send_via") or bot.extra.get("sending_method") or ""
    method = str(raw).strip().lower().replace(" ", "_").replace("-", "_").replace(".", "_")
    if not method or method not in UNOFFICIAL_METHODS:
        return []
    return [
        Finding(
            rule_id="unofficial_client",
            title="Messages are sent through an unofficial client or automation tool",
            severity="critical",
            clause="guidelines_automation",
            location="business profile (sending_method)",
            evidence=f"sending_method: {raw}",
            fix=(
                "Move sending to the WhatsApp Business Platform (Cloud API), directly or through a "
                "provider. Modified apps, WhatsApp Web scripts and bulk-sender extensions are the "
                "most common reason a number is banned outright, with no appeal, whatever the "
                "message says."
            ),
        )
    ]


def rule_quality_signals(bot: Bot) -> list[Finding]:
    findings = []
    rating = str(bot.profile.get("quality_rating") or "").strip().lower()
    if rating in {"low", "red"}:
        findings.append(
            Finding(
                rule_id="quality_signals",
                title="Quality rating is low: the number is close to a messaging limit cut",
                severity="high",
                clause="enforcement",
                location="business profile (quality_rating)",
                evidence=f"quality_rating: {rating}",
                fix=(
                    "Pause marketing sends for a few days, send only to people who messaged you "
                    "in the last 30 days, and fix the findings above before you resume. Low "
                    "quality comes from blocks and reports, so the cure is fewer unwanted "
                    "messages, not new wording."
                ),
            )
        )
    elif rating in {"medium", "yellow"}:
        findings.append(
            Finding(
                rule_id="quality_signals",
                title="Quality rating is medium: blocks and reports are rising",
                severity="medium",
                clause="enforcement",
                location="business profile (quality_rating)",
                evidence=f"quality_rating: {rating}",
                fix=(
                    "Cut send frequency, remove people who have not engaged in 90 days, and add a "
                    "stop button to every marketing template."
                ),
            )
        )
    block_rate = bot.profile.get("block_rate")
    try:
        rate = float(str(block_rate).rstrip("%")) if block_rate is not None else None
    except ValueError:
        rate = None
    if rate is not None and rate >= 2:
        findings.append(
            Finding(
                rule_id="quality_signals",
                title=f"{rate:g}% of recipients block or report your messages",
                severity="high" if rate >= 5 else "medium",
                clause="enforcement",
                location="business profile (block_rate)",
                evidence=f"block_rate: {block_rate}",
                fix=(
                    "Stop the campaign with the highest block rate first. Check its audience "
                    "consent, how often it sends, and whether the first line says who you are "
                    "and why you are writing."
                ),
            )
        )
    return findings


# --------------------------------------------------------------------------
# registry
# --------------------------------------------------------------------------

RULES: tuple[Rule, ...] = (
    Rule("opt_in_missing", "Opt-in", "critical", "opt_in", rule_opt_in),
    Rule("opt_out_missing", "Opt-out", "critical", "opt_out", rule_opt_out),
    Rule("freeform_outside_window", "24-hour window", "critical", "24h_window", rule_freeform_outside_window),
    Rule("payment_data", "Sensitive identifiers", "critical", "sensitive_identifiers", rule_payment_data),
    Rule("prohibited_vertical", "Prohibited goods and services", "critical", "prohibited_goods", rule_prohibited_vertical),
    Rule("political_use", "Political use", "critical", "political", rule_political),
    Rule("regulated_verticals", "Regulated verticals", "high", "regulated_verticals", rule_regulated_vertical),
    Rule("template_purpose", "Template purpose", "high", "template_purpose", rule_template_purpose),
    Rule("escalation_missing", "Human escalation", "high", "escalation", rule_escalation),
    Rule("id_data", "Sensitive identifiers", "high", "sensitive_identifiers", rule_id_data),
    Rule("privacy_policy", "Privacy", "high", "privacy_policy", rule_privacy_policy),
    Rule("data_reuse", "Data use", "high", "data_reuse", rule_data_reuse),
    Rule("health_data", "Health data", "high", "health_data", rule_health),
    Rule("cross_customer", "Customer privacy", "high", "cross_customer", rule_cross_customer),
    Rule("impersonation", "Impersonation", "high", "impersonation", rule_impersonation),
    Rule("deceptive_copy", "Deceptive copy", "high", "prohibited_goods", rule_deception),
    Rule("offensive_content", "Offensive content", "high", "offensive", rule_offensive),
    Rule("discrimination", "Discrimination", "high", "discrimination", rule_discrimination),
    Rule("news_page", "News publishers", "medium", "news_page", rule_news),
    Rule("profile_contact", "Business profile", "medium", "profile_contact", rule_profile_contact),
    Rule("bulk_risk", "Bulk messaging", "medium", "bulk_messaging", rule_bulk_volume),
    Rule("unofficial_client", "Sending method", "critical", "guidelines_automation", rule_sending_method),
    Rule("quality_signals", "Account health", "high", "enforcement", rule_quality_signals),
    Rule("template_variables", "Template placeholders", "high", "template_variables", rule_template_variables),
    Rule("template_limits", "Template limits", "high", "template_limits", rule_template_limits),
    Rule("template_category", "Template category", "high", "template_otp", rule_template_category),
    Rule("template_status", "Template status", "high", "template_purpose", rule_template_status),
    Rule("template_format", "Template formatting", "medium", "template_limits", rule_template_format),
    Rule("template_links", "Template links", "medium", "template_spam", rule_template_links),
    Rule("template_duplicate", "Duplicate templates", "medium", "template_spam", rule_template_duplicates),
    Rule("template_samples", "Template samples", "low", "template_variables", rule_template_samples),
    Rule("template_opt_out_hint", "Stop button", "low", "opt_out", rule_template_opt_out_hint),
)



# --------------------------------------------------------------------------
# rules: v1.0 coverage for the policy sections that had no rule of their own
# --------------------------------------------------------------------------

COMMERCE_NODE_TYPES = {"catalog", "order", "checkout", "payment", "cart", "invoice", "product"}
COMMERCE_INTENT_WORDS = (
    "order", "catalog", "checkout", "payment", "cart", "buy", "shop", "store",
    "طلب", "شراء", "سلة", "دفع", "commande", "pedido", "compra", "bestellung",
    "sipariş", "satın",
)

AGE_GATED_VERTICALS = {
    "alcohol", "tobacco", "gambling", "adult", "dating", "firearms",
    "currency", "lending", "drugs", "medical",
}


def _commerce_flows(bot: Bot) -> list[Flow]:
    """Flows that sell something: a catalog, order, checkout or payment step."""
    flows: list[Flow] = []
    for flow in bot.flows:
        for node in flow.nodes:
            if node.type.lower() in COMMERCE_NODE_TYPES:
                flows.append(flow)
                break
            template = bot.template(node.template) if node.template else None
            if template and any(button.type == "catalog" for button in template.buttons):
                flows.append(flow)
                break
    return flows


def _flow_copy(bot: Bot, flow: Flow) -> str:
    parts = [flow.name, " ".join(flow.keywords)]
    for node in flow.nodes:
        parts.append(node.text)
        if node.template:
            template = bot.template(node.template)
            if template:
                parts.append(template.all_text())
    return "\n".join(part for part in parts if part)


def rule_commerce_terms(bot: Bot) -> list[Finding]:
    """Section: WhatsApp Commerce Features. A shop that sells in chat has to say
    what it charges, when it delivers and how returns work."""
    findings: list[Finding] = []
    for flow in _commerce_flows(bot):
        copy = _flow_copy(bot, flow)
        missing = [
            (topic, label)
            for topic, label in (
                ("price", "the price and the currency"),
                ("delivery", "the delivery time or pickup terms"),
                ("returns", "the return or refund terms"),
            )
            if not lexicons.has(copy, topic)
        ]
        if not missing:
            continue
        findings.append(
            Finding(
                rule_id="commerce_terms",
                title="Commerce flow without the terms a buyer needs before paying",
                severity="high",
                clause="commerce_policy",
                location=f'flow "{flow.name}"',
                evidence="nothing in this flow's copy states " + " or ".join(label for _, label in missing),
                fix=(
                    "Before the checkout step, state in the same chat: the price and the currency, "
                    "the delivery or pickup time, and the return or refund terms. WhatsApp's commerce "
                    "policy points at Meta's Commerce Policy for what may be sold at all, so check the "
                    f"item against it too ({policy.COMMERCE_POLICY_URL}). Put the terms in a template "
                    "so they survive the 24-hour window, and keep them in the customer's language."
                ),
                note="The policy sentence for this section is one line; the selling rules themselves live in Meta's Commerce Policy.",
            )
        )
    return findings


def rule_commerce_prohibited(bot: Bot) -> list[Finding]:
    """Section: WhatsApp Commerce Features. Items that cannot be sold through
    catalog and payments at all."""
    topics = ("counterfeit", "live_animals", "recalled", "stolen")
    hits = []
    for unit in bot.text_units():
        for topic in topics:
            phrase = lexicons.has(unit.text, topic)
            if phrase:
                hits.append((unit.location, phrase, snippet(unit.text, phrase)))
    return _grouped(
        hits,
        rule_id="commerce_prohibited",
        title="Commerce copy offering goods Meta does not allow to be sold",
        severity="critical",
        clause="commerce_policy",
        fix=(
            "Take these items out of the catalog and out of the copy. Meta's Commerce Policy bars "
            f"counterfeit and stolen goods, live animals and recalled products ({policy.COMMERCE_POLICY_URL}), "
            "and a catalog that carries them puts the whole number at risk, not only the listing. "
            "If you sell refurbished goods, say so plainly and show the warranty instead of "
            "describing them as new."
        ),
    )


def rule_opt_in_best_practice(bot: Bot) -> list[Finding]:
    """Section: Best Practices for Opt-In. Consent that does not name the
    categories it covers is the usual reason a broadcast reads as spam."""
    findings: list[Finding] = []
    for flow in _marketing_flows(bot):
        if flow.opt_in_collected is not True:
            continue  # the opt-in rules already cover missing consent
        scope = tuple(flow.opt_in_scope)
        if not scope:
            findings.append(
                Finding(
                    rule_id="opt_in_best_practice",
                    title="Consent recorded without the message categories it covers",
                    severity="medium",
                    clause="opt_in_best_practice",
                    location=f'flow "{flow.name}"',
                    evidence="opt_in.collected = true, but no opt_in.scope",
                    fix=(
                        'Record what the person agreed to receive: "opt_in": {"collected": true, '
                        '"scope": ["order_updates", "offers"]}. Meta asks for an opt-in that names the '
                        "categories you will send, and a consent that only says yes to messages is the "
                        "one that gets reported as spam when the first offer arrives."
                    ),
                )
            )
        elif len(scope) > 1:
            copy = _flow_copy(bot, flow)
            if not lexicons.has(copy, "consent_value"):
                findings.append(
                    Finding(
                        rule_id="opt_in_best_practice",
                        title="One consent covering several categories, with nothing telling people what they get",
                        severity="low",
                        clause="opt_in_best_practice",
                        location=f'flow "{flow.name}"',
                        evidence=f"opt_in.scope = {list(scope)}, and the flow copy never names what is being sent",
                        fix=(
                            "Say what they are signing up for at the moment of consent (order updates, "
                            "offers, appointment reminders) and how to stop one category without losing "
                            "the others. That is the difference between a list people stay on and one "
                            "that gets blocked."
                        ),
                    )
                )
    return findings


def rule_legal_gating(bot: Bot) -> list[Finding]:
    """Section 3: messages gated per legal age and geography."""
    hits = detected_verticals(bot)
    gated = {key: value for key, value in hits.items() if key in AGE_GATED_VERTICALS}
    if not gated:
        return []
    findings: list[Finding] = []
    copy = bot.all_copy() + "\n" + _profile_blob(bot)
    if not lexicons.has(copy, "age_gate"):
        key, (location, text) = next(iter(gated.items()))
        findings.append(
            Finding(
                rule_id="legal_gating",
                title=f"{key.replace('_', ' ')} messaging with no age gate anywhere in the flow",
                severity="high",
                clause="legal_gating",
                location=location,
                evidence=text,
                fix=(
                    "Add an age gate before the first message that mentions the product: ask for a date "
                    "of birth, refuse under-18s in the flow, and log the answer. Keep the refusal message "
                    "neutral (no product detail). Meta asks for messages gated per legal age and "
                    "geographic requirement, and this is the check a reviewer runs first on an "
                    "age-restricted vertical."
                ),
            )
        )
    if not bot.operating_countries:
        findings.append(
            Finding(
                rule_id="legal_gating",
                title="Age-restricted vertical with no countries declared",
                severity="medium",
                clause="legal_gating",
                location="business profile",
                evidence="profile has no operating countries",
                fix=(
                    'Add the countries you message to the spec ("countries": ["EG", "SA"]) so the '
                    "regulated-vertical check can tell you where this vertical is allowed. Without it "
                    "there is no way to gate geography, and Section 5 allows these verticals only in "
                    "listed countries."
                ),
            )
        )
    return findings


def rule_template_purpose_drift(bot: Bot) -> list[Finding]:
    """Section 2: a template is approved for one designated purpose."""
    uses: dict[str, list[Flow]] = {}
    for flow in bot.flows:
        for node in flow.nodes:
            if node.template:
                uses.setdefault(node.template, []).append(flow)
    findings: list[Finding] = []
    for name, flows in uses.items():
        triggers = {flow.trigger for flow in flows}
        outbound = [flow for flow in flows if flow.is_outbound]
        inbound = [flow for flow in flows if not flow.is_outbound]
        template = bot.template(name)
        if len(triggers) > 1 and outbound and inbound:
            findings.append(
                Finding(
                    rule_id="template_purpose_drift",
                    title="One template driving both a campaign and a service reply",
                    severity="medium",
                    clause="platform_terms",
                    location=f'template "{name}"',
                    evidence=(
                        "used by: "
                        + "; ".join(f'{flow.name} ({flow.trigger})' for flow in flows)
                    ),
                    fix=(
                        f'Split "{name}" into two templates: one for the campaign, one for the service '
                        "reply. Meta approves a template for its designated purpose, and a campaign "
                        "template that also answers customers is the pattern reviewers read as "
                        "marketing in a service thread."
                    ),
                )
            )
        if template and template.category in {"utility", "authentication"} and outbound:
            if any(lexicons.has(_flow_copy(bot, flow), "price") or _is_promotional(_flow_copy(bot, flow)) for flow in outbound):
                findings.append(
                    Finding(
                        rule_id="template_purpose_drift",
                        title=f"{template.category} template used to promote",
                        severity="high",
                        clause="platform_terms",
                        location=f'template "{name}"',
                        evidence=f"category {template.category}, sent by {outbound[0].name} ({outbound[0].trigger})",
                        fix=(
                            "Move the offer into a marketing template and keep this one to the transaction "
                            "it was approved for. A utility or authentication template carrying an offer is "
                            "a policy finding for Meta and a rejection at review."
                        ),
                    )
                )
    return findings


def rule_template_utility_specific(bot: Bot) -> list[Finding]:
    """Template docs: a utility template has to be about a specific transaction."""
    findings: list[Finding] = []
    for template in bot.templates:
        if template.category != "utility":
            continue
        body = template.all_text()
        if re.search(r"\d", body):
            continue
        if re.search(r"(order|booking|invoice|appointment|ticket|shipment|طلب|حجز|فاتورة|موعد|commande|pedido|bestellung|sipariş)", body, re.I):
            continue
        findings.append(
            Finding(
                rule_id="template_utility_specific",
                title="Utility template with no transaction in it",
                severity="medium",
                clause="template_utility",
                location=f'template "{template.name}"',
                evidence=_first_line(body),
                fix=(
                    "A utility template is approved for a specific transaction, so name it: the order or "
                    "booking number, the amount, the date. Without one of those, review reads it as "
                    "marketing and reclassifies it, and marketing rates and rules then apply."
                ),
            )
        )
    return findings



def rule_spam_fraud(bot: Bot) -> list[Finding]:
    """Messaging Guidelines: fraud and spam. The copy that gets a number reported
    and, at scale, removed."""
    hits = []
    for unit in bot.text_units():
        phrase = lexicons.has(unit.text, "fraud")
        if phrase:
            hits.append((unit.location, phrase, snippet(unit.text, phrase)))
    return _grouped(
        hits,
        rule_id="spam_fraud",
        title="Fraud or bait copy",
        severity="critical",
        clause="guidelines_spam",
        fix=(
            "Delete this line. Prize claims, guaranteed returns, and requests for card or bank details "
            "are the messages people report, and reports are what Meta acts on before it reads anything "
            "else. If a promotion is real, name the prize, the rules and the closing date, and never ask "
            "for payment or account details in the same message."
        ),
    )


def rule_threatening(bot: Bot) -> list[Finding]:
    """Template review rejects threats of legal action or public shaming, and so do recipients."""
    hits = []
    for unit in bot.text_units():
        phrase = lexicons.has(unit.text, "threat")
        if phrase:
            hits.append((unit.location, phrase, snippet(unit.text, phrase)))
    return _grouped(
        hits,
        rule_id="threatening_content",
        title="Copy threatens legal action or public shaming",
        severity="high",
        clause="template_threat",
        fix=(
            "State the fact and the next step without the threat: \"Your payment of {{1}} was due on "
            "{{2}}. Pay here or reply to agree a new date.\" Collections law in most countries forbids "
            "shaming and naming, and Meta's template review rejects it."
        ),
    )


EU_UK = {
    "at", "be", "bg", "hr", "cy", "cz", "dk", "ee", "fi", "fr", "de", "gr", "hu", "ie", "it", "lv", "lt",
    "lu", "mt", "nl", "pl", "pt", "ro", "sk", "si", "es", "se", "is", "li", "no", "gb", "uk", "eu",
    "austria", "belgium", "bulgaria", "croatia", "cyprus", "czechia", "czech republic", "denmark",
    "estonia", "finland", "france", "germany", "greece", "hungary", "ireland", "italy", "latvia",
    "lithuania", "luxembourg", "malta", "netherlands", "poland", "portugal", "romania", "slovakia",
    "slovenia", "spain", "sweden", "iceland", "liechtenstein", "norway", "united kingdom",
    "great britain", "england", "scotland", "wales", "northern ireland", "european union",
}


def _countries(bot: Bot) -> set[str]:
    raw = bot.profile.get("operating_countries") or bot.profile.get("countries") or bot.extra.get("countries") or []
    if isinstance(raw, str):
        raw = [raw]
    return {str(item).strip().lower() for item in raw if isinstance(item, (str, int)) and str(item).strip()} \
        if isinstance(raw, (list, tuple)) else set()


def rule_consent_proof(bot: Bot) -> list[Finding]:
    """Where the law puts the proof of consent on the business, an opt-in needs a record."""
    countries = _countries(bot)
    if not countries:
        return []
    laws = []
    if countries & EU_UK:
        laws.append(("law_gdpr", "GDPR (EU, EEA and UK)"))
    if countries & {"br", "brazil", "brasil"}:
        laws.append(("law_lgpd", "LGPD (Brazil)"))
    if countries & {"in", "india"}:
        laws.append(("law_dpdp", "DPDP Act (India)"))
    if not laws:
        return []
    findings = []
    for flow in _marketing_flows(bot):
        if flow.opt_in_collected is not True:
            continue  # no consent at all is the opt-in rule's finding
        if flow.opt_in_record:
            continue
        for clause_key, name in laws:
            fix = (
                f"Keep a record of each opt-in for {name}: the number, the date and time, where it was "
                "given (the form, the checkbox wording, the message) and what it covers, and the date of any "
                'opt-out. Then note it in the spec: "opt_in": {"collected": true, "scope": [...], '
                '"record": "consent log in the CRM"}. The law puts the proof on you, not on the customer.'
            )
            if clause_key == "law_gdpr":
                finding = Finding(rule_id="consent_proof", title="Consent with no record, for a country where you must prove it",
                                  severity="medium", clause="law_gdpr", location=f'flow "{flow.name}"',
                                  evidence=f"operating countries include {name}; opt_in has no record", fix=fix)
            elif clause_key == "law_lgpd":
                finding = Finding(rule_id="consent_proof", title="Consent with no record, for a country where you must prove it",
                                  severity="medium", clause="law_lgpd", location=f'flow "{flow.name}"',
                                  evidence=f"operating countries include {name}; opt_in has no record", fix=fix)
            else:
                finding = Finding(rule_id="consent_proof", title="Consent with no record, for a country where you must prove it",
                                  severity="medium", clause="law_dpdp", location=f'flow "{flow.name}"',
                                  evidence=f"operating countries include {name}; opt_in has no record", fix=fix)
            findings.append(finding)
    return findings


CAROUSEL_BUTTON_TYPES = {"quick_reply", "url", "phone_number"}


def rule_template_carousel(bot: Bot) -> list[Finding]:
    """Media card carousel templates: Meta's own limits for the cards."""
    findings = []
    for template in bot.templates:
        if not template.carousel:
            continue
        problems = []
        cards = template.cards
        if not 2 <= len(cards) <= 10:
            problems.append(f"{len(cards)} card(s); a carousel takes 2 to 10")
        if template.category != "marketing":
            problems.append(f"category is {template.category}; carousels are marketing only")
        if len({card.kinds for card in cards}) > 1:
            problems.append("the cards do not all have the same components")
        button_shapes = {tuple(b.type for b in card.buttons) for card in cards}
        if len(button_shapes) > 1:
            problems.append("the cards do not all have the same buttons in the same order")
        for number, card in enumerate(cards, start=1):
            where = f"card {number}"
            if card.header_format not in {"image", "video"}:
                problems.append(f"{where}: the header must be an image or a video")
            elif not card.has_sample:
                problems.append(f"{where}: the {card.header_format} header has no example.header_handle")
            if len(card.body) > 160:
                problems.append(f"{where}: body is {len(card.body)} characters; the limit is 160")
            if len(card.buttons) > 2:
                problems.append(f"{where}: {len(card.buttons)} buttons; a card takes 2")
            for button in card.buttons:
                if button.type not in CAROUSEL_BUTTON_TYPES:
                    problems.append(f"{where}: a {button.type} button; cards take quick reply, URL or phone buttons")
                if len(button.text) > 25:
                    problems.append(f'{where}: button "{button.text[:30]}" is over 25 characters')
                if button.type == "phone_number" and len(button.phone_number) > 20:
                    problems.append(f"{where}: the phone number is over 20 characters")
                if button.type == "url" and tpl.variables(button.url) and not re.search(r"\{\{[^{}]+\}\}$", button.url):
                    problems.append(f"{where}: the URL variable must be at the end of the URL")
        if problems:
            findings.append(Finding(
                rule_id="template_carousel",
                title=f'Carousel template "{template.name}" breaks Meta\'s card rules',
                severity="high",
                clause="template_carousel",
                location=_tloc(template),
                evidence="\n".join(problems[:12]),
                fix=(
                    "Give every card the same parts in the same order: an image or video header with a sample "
                    "file, a card body of at most 160 characters if one card has one, and the same one or two "
                    "buttons (quick reply, URL or phone, labels of 25 characters or fewer). Use 2 to 10 cards and "
                    "the marketing category."
                ),
            ))
    return findings


def rule_template_offer(bot: Bot) -> list[Finding]:
    """Limited-time offer templates: Meta's own limits."""
    findings = []
    for template in bot.templates:
        if template.offer_text is None:
            continue
        problems = []
        if template.category != "marketing":
            problems.append(f"category is {template.category}; limited-time offers are marketing only")
        if template.footer.strip():
            problems.append("has a footer; limited-time offer templates take none")
        if template.header_format and template.header_format not in {"image", "video"}:
            problems.append(f"a {template.header_format} header; the header may only be an image or a video")
        if not template.offer_text.strip():
            problems.append("the offer text is empty")
        elif len(template.offer_text) > 16:
            problems.append(f"the offer text is {len(template.offer_text)} characters; the limit is 16")
        if len(template.body) > 600:
            problems.append(f"body is {len(template.body)} characters; the limit is 600")
        for button in template.buttons:
            if button.type == "copy_code" and len(button.example) > 15:
                problems.append("the offer code sample is over 15 characters")
            if button.type == "url" and len(button.text) > 25:
                problems.append(f'URL button "{button.text[:30]}" is over 25 characters')
        if problems:
            findings.append(Finding(
                rule_id="template_offer",
                title=f'Limited-time offer template "{template.name}" breaks Meta\'s offer rules',
                severity="high",
                clause="template_lto",
                location=_tloc(template),
                evidence="\n".join(problems),
                fix=(
                    "Keep the offer line to 16 characters, the body to 600, the offer code sample to 15, and a URL "
                    "button label to 25. Use the marketing category, no footer, and an image or video header if any."
                ),
            ))
    return findings


RULES = RULES + (
    Rule("commerce_terms", "Commerce terms", "high", "commerce_policy", rule_commerce_terms),
    Rule("commerce_prohibited", "Commerce items", "critical", "commerce_policy", rule_commerce_prohibited),
    Rule("opt_in_best_practice", "Opt-in categories", "medium", "opt_in_best_practice", rule_opt_in_best_practice),
    Rule("legal_gating", "Age and geography gating", "high", "legal_gating", rule_legal_gating),
    Rule("template_purpose_drift", "Template purpose", "medium", "platform_terms", rule_template_purpose_drift),
    Rule("template_utility_specific", "Utility template content", "medium", "template_utility", rule_template_utility_specific),
    Rule("spam_fraud", "Fraud and spam", "critical", "guidelines_spam", rule_spam_fraud),
    Rule("threatening_content", "Threats", "high", "template_threat", rule_threatening),
    Rule("consent_proof", "Proof of consent", "medium", "law_gdpr", rule_consent_proof),
    Rule("template_carousel", "Carousel templates", "high", "template_carousel", rule_template_carousel),
    Rule("template_offer", "Limited-time offers", "high", "template_lto", rule_template_offer),
)

RULES_BY_ID = {rule.id: rule for rule in RULES}
