"""No spec? Answer a few questions and get the same report.

Ban-risk quizzes are how most owners first check their number, but they stop at a
traffic-light score. This one turns the answers into a bot spec and runs the full
rule set on it, so every finding still quotes the clause and says what to change.
The spec can be saved and edited, which is the bridge to `wapc check` later.

The questions are written for an owner, not an engineer. Each answer maps to a
field the rules already read (audience source, opt-in, STOP handling, the 24-hour
window, a route to a person, data collected, sending method, privacy policy),
so nothing here is a separate scoring scheme.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Question:
    id: str
    kind: str  # text | yesno | choice | number
    text: dict[str, str]
    options: tuple[tuple[str, dict[str, str]], ...] = ()
    ask_if: tuple[str, str] | None = None  # (question id, answer) that makes this one apply
    optional: bool = False

    def prompt(self, lang: str) -> str:
        return self.text.get(lang) or self.text["en"]

    def option_label(self, key: str, lang: str) -> str:
        for option, labels in self.options:
            if option == key:
                return labels.get(lang) or labels["en"]
        return key


YES_NO = (("yes", {"en": "Yes", "ar": "نعم"}), ("no", {"en": "No", "ar": "لا"}))

QUESTIONS: tuple[Question, ...] = (
    Question("business", "text", {"en": "Business name", "ar": "اسم النشاط التجاري"}),
    Question("country", "text", {"en": "Country you message customers in (for example EG, SA, US)",
                                 "ar": "الدولة التي تراسل فيها العملاء (مثل EG أو SA أو US)"}),
    Question("offer", "text", {"en": "What do you sell or offer, in a few words?",
                               "ar": "ماذا تبيع أو تقدم، في كلمات قليلة؟"}),
    Question("sender", "choice", {"en": "How do you send WhatsApp messages?",
                                  "ar": "كيف ترسل رسائل واتساب؟"},
             (("cloud_api", {"en": "WhatsApp Business Platform (Cloud API) or a provider built on it",
                             "ar": "منصة واتساب للأعمال (Cloud API) أو مزود يعمل عليها"}),
              ("business_app", {"en": "The WhatsApp Business app on a phone",
                                "ar": "تطبيق واتساب للأعمال على الهاتف"}),
              ("unofficial", {"en": "A bulk sender, WhatsApp Web automation, an extension or a modified app",
                              "ar": "برنامج إرسال جماعي أو أتمتة واتساب ويب أو إضافة متصفح أو تطبيق معدّل"}))),
    Question("first_contact", "yesno", {"en": "Do you message people before they write to you (offers, reminders, campaigns)?",
                                        "ar": "هل ترسل للناس قبل أن يراسلوك (عروض أو تذكيرات أو حملات)؟"}, YES_NO),
    Question("numbers", "choice", {"en": "Where did those phone numbers come from?",
                                   "ar": "من أين جاءت أرقام الهواتف هذه؟"},
             (("whatsapp_opt_in", {"en": "People agreed to get these WhatsApp messages from us (a form or message that names WhatsApp)",
                                   "ar": "وافق الناس على تلقي هذه الرسائل على واتساب منا (نموذج أو رسالة تذكر واتساب)"}),
              ("customers", {"en": "Customers gave the number when they bought, but nothing said WhatsApp",
                             "ar": "أعطى العملاء الرقم عند الشراء، دون ذكر واتساب"}),
              ("imported", {"en": "Old contacts, a spreadsheet or phone contacts",
                            "ar": "جهات اتصال قديمة أو ملف إكسل أو جهات الهاتف"}),
              ("purchased", {"en": "A bought, rented or scraped list",
                             "ar": "قائمة مشتراة أو مستأجرة أو مجمّعة من الإنترنت"})),
             ask_if=("first_contact", "yes")),
    Question("audience", "number", {"en": "About how many people get one of those sends?",
                                    "ar": "تقريبًا كم شخصًا يستلم الإرسالة الواحدة؟"},
             ask_if=("first_contact", "yes"), optional=True),
    Question("promo", "yesno", {"en": "Do those messages carry offers, discounts or ads?",
                                "ar": "هل تحتوي تلك الرسائل على عروض أو خصومات أو إعلانات؟"}, YES_NO,
             ask_if=("first_contact", "yes")),
    Question("stop", "yesno", {"en": "If someone replies STOP, do you stop messaging them, everywhere?",
                               "ar": "إذا رد أحد بكلمة STOP أو إلغاء، هل تتوقف عن مراسلته في كل القوائم؟"}, YES_NO),
    Question("late_text", "yesno", {"en": "Do you ever send a normal message (not an approved template) to someone who has not written in the last 24 hours?",
                                    "ar": "هل ترسل أحيانًا رسالة عادية (ليست قالبًا معتمدًا) لشخص لم يراسلك خلال آخر 24 ساعة؟"},
             YES_NO),
    Question("human", "yesno", {"en": "Can a customer reach a person from the chat?",
                                "ar": "هل يستطيع العميل الوصول لموظف من المحادثة؟"}, YES_NO),
    Question("sensitive", "choice", {"en": "Do you ask for any of these in the chat?",
                                     "ar": "هل تطلب أيًا من هذه في المحادثة؟"},
             (("none", {"en": "None of them", "ar": "لا شيء منها"}),
              ("card", {"en": "Full card number or CVV", "ar": "رقم البطاقة كاملًا أو رمز CVV"}),
              ("id", {"en": "National ID or passport number", "ar": "رقم الهوية أو جواز السفر"}),
              ("both", {"en": "Both", "ar": "كلاهما"}))),
    Question("privacy", "yesno", {"en": "Do you have a published privacy policy page?",
                                  "ar": "هل لديك صفحة سياسة خصوصية منشورة؟"}, YES_NO),
    Question("contact", "text", {"en": "Website or support email on your WhatsApp profile (optional)",
                                 "ar": "الموقع أو بريد الدعم الظاهر في ملف واتساب الخاص بك (اختياري)"}, optional=True),
    Question("sample", "text", {"en": "Paste one message you send (optional)",
                                "ar": "الصق رسالة واحدة ترسلها (اختياري)"}, optional=True),
)

BY_ID = {q.id: q for q in QUESTIONS}

AUDIENCE_SOURCE = {
    "whatsapp_opt_in": ("opt_in_form", True),
    "customers": ("customers", None),
    "imported": ("imported_contacts", None),
    "purchased": ("purchased_list", False),
}


class QuizError(ValueError):
    """An answer is missing or not one of the options."""


def applies(question: Question, answers: dict[str, Any]) -> bool:
    if not question.ask_if:
        return True
    other, wanted = question.ask_if
    return str(answers.get(other, "")).strip().lower() == wanted


def normalise(answers: dict[str, Any]) -> dict[str, Any]:
    """Validate answers and fold yes/no in either language to 'yes' or 'no'."""
    if not isinstance(answers, dict):
        raise QuizError("answers must be an object of question id -> answer")
    out: dict[str, Any] = {}
    for question in QUESTIONS:
        if not applies(question, {**answers, **out}):
            continue
        value = answers.get(question.id)
        if value is None or str(value).strip() == "":
            if question.optional:
                continue
            if question.kind == "text":
                out[question.id] = ""
                continue
            raise QuizError(f"missing answer: {question.id} ({question.prompt('en')})")
        text = str(value).strip()
        if question.kind == "yesno":
            folded = text.lower()
            if folded in {"yes", "y", "true", "1", "نعم", "ايوه", "أيوه", "اه"}:
                out[question.id] = "yes"
            elif folded in {"no", "n", "false", "0", "لا"}:
                out[question.id] = "no"
            else:
                raise QuizError(f"{question.id}: answer yes or no")
        elif question.kind == "choice":
            keys = [key for key, _ in question.options]
            if text in keys:
                out[question.id] = text
            elif text.isdigit() and 1 <= int(text) <= len(keys):
                out[question.id] = keys[int(text) - 1]
            else:
                raise QuizError(f"{question.id}: one of {', '.join(keys)}")
        elif question.kind == "number":
            digits = "".join(ch for ch in text if ch.isdigit())
            if not digits:
                raise QuizError(f"{question.id}: a number")
            out[question.id] = min(int(digits), 10 ** 9)
        else:
            out[question.id] = text[:2000]
    return out


def build_spec(answers: dict[str, Any]) -> dict[str, Any]:
    """A bot spec that says what the answers say, and nothing more."""
    a = normalise(answers)
    country = str(a.get("country") or "").strip()
    profile: dict[str, Any] = {"description": str(a.get("offer") or "")[:500]}
    if country:
        profile["operating_countries"] = [country[:60]]
    if a.get("privacy") == "yes":
        profile["privacy_policy_url"] = "provided (answered in the questionnaire)"
    contact = str(a.get("contact") or "").strip()[:200]
    if contact:
        profile["email" if "@" in contact else "website"] = contact
    if a.get("sender") == "unofficial":
        profile["sending_method"] = "bulk_sender"
    flows: list[dict[str, Any]] = [{
        "id": "inbound", "name": "Replies to customers", "trigger": "inbound_message",
        "nodes": [{"type": "send_text", "text": a.get("sample") or "Thanks for your message, we will reply shortly."}],
    }]
    if a.get("human") == "yes":
        flows[0]["nodes"].append({"type": "handoff", "text": "Talk to a person"})
    if a.get("first_contact") == "yes":
        source, collected = AUDIENCE_SOURCE[a["numbers"]]
        campaign: dict[str, Any] = {
            "id": "outbound", "name": "Messages you send first",
            "trigger": "broadcast" if a.get("promo") == "yes" else "api",
            "audience": {"source": source},
            "nodes": [{"type": "send_template", "template": "first_message"}],
        }
        if a.get("audience"):
            campaign["audience"]["size"] = a["audience"]
        if collected is not None:
            scope = ["marketing"] if a.get("promo") == "yes" else ["order_updates"]
            campaign["opt_in"] = {"collected": collected, **({"scope": scope} if collected else {})}
        flows.append(campaign)
    if a.get("late_text") == "yes":
        flows.append({"id": "late_followup", "name": "Follow-up after 24 hours", "trigger": "scheduled",
                      "nodes": [{"type": "send_text", "text": a.get("sample") or "Just checking in about your order."}]})
    if a.get("stop") == "yes":
        flows.append({"id": "stop", "name": "Opt-out", "trigger": "keyword",
                      "keywords": ["STOP", "UNSUBSCRIBE", "إلغاء", "توقف"],
                      "nodes": [{"type": "opt_out", "text": "You will not get further messages from us."}]})
    data_collection = []
    if a.get("sensitive") in {"card", "both"}:
        data_collection.append({"field": "card_number", "purpose": "payment"})
    if a.get("sensitive") in {"id", "both"}:
        data_collection.append({"field": "national_id", "purpose": "verification"})
    spec: dict[str, Any] = {
        "business": {"name": str(a.get("business") or "My business")[:120],
                     "channel": "business_app" if a.get("sender") == "business_app" else "cloud_api",
                     "profile": profile},
        "flows": flows,
        "_from_questionnaire": True,
    }
    if data_collection:
        spec["data_collection"] = data_collection
    templates = []
    if a.get("first_contact") == "yes":
        promo = a.get("promo") == "yes"
        templates.append({
            "name": "first_message", "language": "en",
            "category": "marketing" if promo else "utility",
            # The stand-in copy says only what the answers say: the STOP line is there when they said
            # they honour STOP, so the opt-out rules judge their answer, not our wording.
            "body": a.get("sample") or (
                ("Hi {{1}}, our new offers are in." + (" Reply STOP to opt out." if a.get("stop") == "yes" else ""))
                if promo else "Hi {{1}}, your order {{2}} is ready for pickup."),
            "examples": ["Mona", "1042"],
        })
    if templates:
        spec["templates"] = templates
    return spec


def answer_one(question: Question, reply: str) -> Any:
    """Check one answer on its own; raises QuizError when it does not fit."""
    probe = {q.id: ("yes" if q.kind == "yesno" else q.options[0][0] if q.options else "1" if q.kind == "number" else "x")
             for q in QUESTIONS}
    probe[question.id] = reply
    return normalise(probe).get(question.id)


def ask(input_fn=input, print_fn=print, lang: str = "en") -> dict[str, Any]:
    """Ask on a terminal; returns the answers."""
    answers: dict[str, Any] = {}
    for question in QUESTIONS:
        if not applies(question, answers):
            continue
        while True:
            print_fn("")
            print_fn(question.prompt(lang))
            for number, (key, _) in enumerate(question.options, start=1):
                print_fn(f"  {number}. {question.option_label(key, lang)}")
            reply = input_fn("> ").strip()
            if not reply and question.optional:
                break
            try:
                answers[question.id] = answer_one(question, reply)
                break
            except QuizError as exc:
                print_fn(f"  {exc}")
    return answers


def questions_payload(lang: str = "en") -> list[dict[str, Any]]:
    return [{
        "id": q.id, "kind": q.kind, "question": q.prompt(lang), "optional": q.optional,
        "ask_if": list(q.ask_if) if q.ask_if else None,
        "options": [{"value": key, "label": q.option_label(key, lang)} for key, _ in q.options],
    } for q in QUESTIONS]
