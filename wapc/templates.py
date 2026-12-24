"""Template rules: the checks Meta's template review runs before a template is approved.

The policy page says what a template may be used for. Meta's developer docs say
what a template must look like to be approved at all: variable syntax, length
limits, button counts, and the category rules that decide whether a "utility"
template is billed and reviewed as marketing. Those are the rules here.

Each check names the documentation page it comes from (see the template_* clauses
in policy.py). A template that fails here is usually rejected within minutes of
submission, so these findings are about getting approved, not about getting banned.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .model import Bot, Template

# Imported lazily by rules.py to avoid a cycle; these helpers are re-exported there.

VAR = re.compile(r"\{\{\s*([^{}]*?)\s*\}\}")
OPEN_CLOSE = re.compile(r"\{\{|\}\}")
URL = re.compile(r"(?:https?://|www\.)[^\s<>()\"']+", re.IGNORECASE)
EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\u2B00-\u2BFF\uFE0F]"
)
SHORTENERS = (
    "bit.ly", "tinyurl.com", "goo.gl", "t.co", "ow.ly", "is.gd", "buff.ly", "cutt.ly",
    "rb.gy", "shorturl.at", "tiny.cc", "rebrand.ly", "s.id", "t.ly", "v.gd", "lnkd.in",
    "shorte.st", "adf.ly", "bl.ink", "short.io",
)
OTP_WORDS = (
    "otp", "one-time password", "one time password", "verification code",
    "security code", "login code", "passcode", "your code is", "confirmation code",
    "رمز التحقق", "كود التحقق", "رمز الدخول", "كود التفعيل", "رمز التفعيل",
)
GENERIC_BODIES = (
    "hi", "hello", "hey", "hello there", "hi there", "congratulations", "congrats",
    "thank you", "thanks", "good morning", "good evening", "مرحبا", "اهلا", "أهلا",
    "السلام عليكم", "مبروك", "شكرا",
)
NAME_OK = re.compile(r"^[a-z0-9_]{1,512}$")

LIMITS = {
    "body": 1024,
    "header": 60,
    "footer": 60,
    "button_text": 40,
    "buttons": 10,
    "url_buttons": 2,
    "phone_buttons": 1,
    "copy_code_buttons": 1,
    "url_length": 2000,
    "auth_param": 15,
}


@dataclass
class TemplateAssessment:
    """One template's predicted review outcome."""

    name: str
    declared_category: str
    predicted_category: str
    verdict: str  # pass | warn | fail
    score: int
    reasons: list[str] = field(default_factory=list)
    likely_reason: str = ""  # the rejected_reason code Meta would most likely give, when the forecast is fail

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "declared_category": self.declared_category,
            "predicted_category": self.predicted_category,
            "verdict": self.verdict,
            "score": self.score,
            "reasons": self.reasons,
            "likely_meta_reason": self.likely_reason,
        }


def variables(text: str) -> list[str]:
    return [match.group(1) for match in VAR.finditer(text or "")]


def words_without_variables(text: str) -> list[str]:
    return [w for w in VAR.sub(" ", text or "").split() if re.search(r"\w", w)]


def is_otp_like(template: Template) -> bool:
    from .rules import find_phrases

    text = template.all_text()
    if find_phrases(text, OTP_WORDS):
        return True
    # A copy-code button in a marketing template is usually a coupon, not a passcode.
    return template.category != "marketing" and any(b.type == "otp" for b in template.buttons)


def is_generic(template: Template) -> bool:
    body = VAR.sub("", template.body or "")
    cleaned = re.sub(r"[\W_]+", " ", body, flags=re.UNICODE).strip().lower()
    if not cleaned:
        return bool(template.body.strip())  # only placeholders
    return cleaned in GENERIC_BODIES


def predicted_category(template: Template) -> str:
    """What Meta's classifier is likely to file this template as."""
    from .rules import _is_promotional

    if is_otp_like(template):
        return "authentication"
    if template.category == "authentication":
        return "authentication"
    if _is_promotional(template.all_text()) or is_generic(template):
        return "marketing"
    return template.category or "marketing"


def variable_problems(text: str, *, part: str) -> list[str]:
    """Plain-language list of what is wrong with the {{ }} placeholders in `text`."""
    problems: list[str] = []
    if not text:
        return problems
    opens = text.count("{{")
    closes = text.count("}}")
    single = re.findall(r"(?<!\{)\{(?!\{)[^{}]*\}(?!\})", text)
    if opens != closes or single:
        problems.append(f"{part}: mismatched curly braces (use {{{{1}}}}, two on each side)")
    names = variables(text)
    if not names:
        return problems
    positional = [n for n in names if n.isdigit()]
    named = [n for n in names if not n.isdigit()]
    for name in named:
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", name):
            problems.append(
                f"{part}: placeholder {{{{{name}}}}} has spaces, capitals or symbols such as #, $ or %"
            )
    if positional and named:
        problems.append(f"{part}: mixes numbered and named placeholders; use one style")
    if positional:
        numbers = [int(n) for n in positional]
        unique = sorted(set(numbers))
        if unique and (unique[0] != 1 or unique != list(range(1, len(unique) + 1))):
            problems.append(
                f"{part}: placeholders must run {{{{1}}}}, {{{{2}}}}, {{{{3}}}} with no gaps; found "
                + ", ".join(f"{{{{{n}}}}}" for n in unique)
            )
        elif numbers != sorted(numbers) and len(numbers) == len(unique):
            problems.append(f"{part}: placeholders appear out of order")
    stripped = text.strip()
    if VAR.match(stripped) or re.search(r"\{\{[^{}]*\}\}$", stripped):
        problems.append(f"{part}: starts or ends with a placeholder (a dangling parameter)")
    if re.search(r"\}\}\s*\{\{", text):
        problems.append(f"{part}: two placeholders sit next to each other with no words between")
    word_count = len(words_without_variables(text))
    if len(names) >= 2 and word_count < 2 * len(names):
        problems.append(
            f"{part}: {len(names)} placeholders for {word_count} words; Meta rejects templates "
            "that are mostly variables"
        )
    return problems


# Rule families whose findings Meta's template review rejects for (INVALID_FORMAT, SCAM,
# ABUSIVE_CONTENT, PROMOTIONAL content in the wrong place, sensitive identifiers, duplicates).
REVIEW_REJECT_RULES = {
    "template_variables", "template_limits", "template_category", "template_duplicate",
    "payment_data", "id_data", "deceptive_copy", "spam_fraud", "impersonation",
    "offensive_content", "discrimination", "prohibited_vertical", "commerce_prohibited",
    "political_use", "gambling_permission", "threatening_content", "template_carousel", "template_offer",
}


# The rejected_reason code each rule family most likely answers to (Meta's codes, from the
# message_template_status_update webhook). Our mapping, not Meta's: Meta gives the code.
META_REASON_BY_RULE = {
    "template_variables": "INVALID_FORMAT", "template_limits": "INVALID_FORMAT",
    "template_format": "INVALID_FORMAT", "template_samples": "INVALID_FORMAT",
    "template_carousel": "INVALID_FORMAT", "template_offer": "INVALID_FORMAT",
    "template_category": "INCORRECT_CATEGORY",
    "spam_fraud": "SCAM", "deceptive_copy": "SCAM", "impersonation": "SCAM",
    "payment_data": "SCAM", "id_data": "SCAM",
    "offensive_content": "ABUSIVE_CONTENT", "threatening_content": "ABUSIVE_CONTENT",
    "discrimination": "ABUSIVE_CONTENT", "prohibited_vertical": "ABUSIVE_CONTENT",
    "commerce_prohibited": "ABUSIVE_CONTENT", "political_use": "ABUSIVE_CONTENT",
    "gambling_permission": "ABUSIVE_CONTENT",
}
_REASON_PRIORITY = ("SCAM", "ABUSIVE_CONTENT", "INCORRECT_CATEGORY", "INVALID_FORMAT")


def assess(bot: Bot, findings: list) -> list[TemplateAssessment]:
    """Per-template verdict from the findings that point at that template."""
    out: list[TemplateAssessment] = []
    weights = {"critical": 40, "high": 25, "medium": 10, "low": 3}
    for template in bot.templates:
        marker = f'template "{template.name}"'
        mine = [f for f in findings if f.location.startswith(marker)]
        score = 100 - sum(weights.get(f.severity, 0) for f in mine)
        score = max(0, min(100, score))
        # Only findings that Meta's template review acts on predict a rejection. Selling in a
        # utility template is re-filed as marketing and stays approved (Meta's categorization
        # docs), and a missing opt-out flow is a policy problem, not a review one.
        rejecting = [f for f in mine if f.severity in {"critical", "high"} and f.rule_id in REVIEW_REJECT_RULES]
        likely = ""
        if rejecting:
            verdict = "fail"
            codes = {META_REASON_BY_RULE.get(f.rule_id, "") for f in rejecting}
            likely = next((code for code in _REASON_PRIORITY if code in codes), "")
        elif mine:
            verdict = "warn"
        else:
            verdict = "pass"
        predicted = predicted_category(template)
        reasons = [f.title for f in mine]
        if predicted != template.category and not any(
            f.rule_id in {"template_purpose", "template_category"} for f in mine
        ):
            reasons.append(f"likely filed as {predicted}, not {template.category}")
        out.append(
            TemplateAssessment(
                name=template.name,
                declared_category=template.category,
                predicted_category=predicted,
                verdict=verdict,
                score=score,
                reasons=reasons,
                likely_reason=likely,
            )
        )
    return out
