"""The web UI and JSON API: paste a bot spec, get the report.

Runs on the standard library only. Everything stays on the machine that runs
it: there is no outbound call anywhere in this file, and nothing pasted is
stored. It is safe to host publicly as a free service: request bodies are
capped, every response carries strict security headers, and input is never
executed or written to disk.

Endpoints:
  GET  /            the form (add ?lang=ar for Arabic)
  POST /check       form or JSON {"spec": "..."} -> HTML report
  POST /api/check   JSON spec, or {"spec": "..."} -> JSON result
  POST /api/fix     JSON spec -> {"changes", "manual", "score_before", "score_after", "spec"}
  POST /api/bench   {"export": <template export>, "events": <webhook log, optional>}
                    -> how often the forecast matched Meta's own decisions
  POST /api/health  a webhook log -> open restrictions, bans, paused or red templates
  GET  /editor      the template editor: phone preview, live forecast, Meta-ready JSON
  POST /api/editor  {"fields": {...}, "lang": ".."} -> what the editor shows
  GET  /quiz        the questionnaire, for owners with no spec (POST /quiz -> report page)
  GET  /api/quiz    the questions; POST {"answers": {...}} -> JSON result and the spec built
  GET  /api/rules   every rule and its clause
  GET  /health      "ok"
  GET/POST /webhook and GET /dashboard: only with serve --webhook-log (see receiver.py)
"""

from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import engine, fixer, i18n, model, pdf, policy, report, traffic, webui
from .rules import RULES

MAX_BODY = 1_000_000  # 1 MB is far more than any bot spec; anything bigger is refused
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; "
        "connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
    "Cross-Origin-Resource-Policy": "same-origin",
}

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "samples" / "nile-home-bot.json"

FORM_CSS = """
body { margin:0; background:#fbfbfc; color:#101828;
  font:15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif; }
.wrap { max-width: 900px; margin: 0 auto; padding: 34px 24px 60px; }
header.top { display:flex; align-items:baseline; justify-content:space-between; gap:16px; flex-wrap:wrap; margin-bottom:26px; }
.brand { font-weight:700; font-size:19px; letter-spacing:-0.01em; }
.brand span { color:#667085; font-weight:500; }
.pill { font-size:12.5px; border:1px solid #e4e7ec; background:#fff; border-radius:999px;
  padding:5px 11px; color:#667085; text-decoration:none; }
h1 { font-size:26px; margin:0 0 8px; letter-spacing:-0.02em; }
.sub { color:#667085; margin:0 0 22px; font-size:14px; max-width:70ch; }
textarea { width:100%; min-height:340px; padding:14px; border:1px solid #d0d5dd; border-radius:10px;
  font:13px/1.5 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; background:#fff; color:#101828; }
.row { display:flex; align-items:center; gap:14px; margin-top:14px; flex-wrap:wrap; }
button { background:#101828; color:#fff; border:0; border-radius:8px; padding:11px 18px;
  font-size:14.5px; font-weight:600; cursor:pointer; }
button:hover { background:#1d2939; }
button.ghost { background:#fff; color:#101828; border:1px solid #d0d5dd; }
button.ghost:hover { background:#f2f4f7; }
.hint { color:#667085; font-size:13px; }
footer { margin-top:34px; border-top:1px solid #e4e7ec; padding-top:16px; color:#667085; font-size:13px; }
footer a { color:#175cd3; text-decoration:none; }
.err { background:#fef3f2; border:1px solid #fecdca; color:#b42318; padding:11px 13px;
  border-radius:8px; margin-bottom:16px; }
"""


def _sample_text() -> str:
    if SAMPLE_PATH.exists():
        return SAMPLE_PATH.read_text(encoding="utf-8")
    return "{\n  \"business\": {\"name\": \"My shop\"},\n  \"flows\": []\n}\n"


FORM_AR = {
    "h1": "رقمك هيتقفل بسبب البوت ده؟",
    "sub": (
        "الصق فلوهات البوت والقوالب والرسائل كـ JSON، أو الصق قوالب Meta زي ما هي من WhatsApp "
        "Manager أو الـ API، أو الصق نص الرسائل بس. الأداة بتطلع اللي بيكسر سياسة واتساب للأعمال، "
        "وبتقتبس البند، وبتديك الحل. مجانية بالكامل، ومفيش أي حاجة بتتحفظ أو بتتبعت لأي مكان."
    ),
    "button": "افحص البوت",
    "fix": "صلّح أوتوماتيك",
    "hint": "من الترمينال:",
}


def form_page(message: str = "", spec: str | None = None, lang: str = "en") -> str:
    ar = lang == "ar"
    spec = _sample_text() if spec is None else spec
    banner = f'<div class="err">{html.escape(message)}</div>' if message else ""
    h1 = FORM_AR["h1"] if ar else "Will this bot get your number restricted?"
    sub = FORM_AR["sub"] if ar else (
        "Paste your bot's flows, templates and message copy as JSON (schema in the README), "
        "Meta's template JSON as it comes from WhatsApp Manager or the API, a Cloud API webhook "
        "log, a send log, or plain message text. The tool flags what breaks the WhatsApp Business "
        "Messaging Policy and Meta's template review rules, quotes the clause, and gives you the "
        "rewrite. A log is read as traffic: real timestamps and Meta's own error codes. Free, and "
        "nothing you paste is stored or sent anywhere."
    )
    switch = (
        '<a class="pill" href="/">English</a>' if ar else '<a class="pill" href="/?lang=ar">العربية</a>'
    )
    direction = ' dir="rtl"' if ar else ""
    return f"""<!doctype html>
<html lang="{'ar' if ar else 'en'}"{direction}><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>wa-policy-check</title><style>{FORM_CSS}</style></head>
<body><div class="wrap">
<header class="top">
  <div class="brand">wa-policy-check <span>WhatsApp policy checker</span></div>
  <div class="row" style="margin:0">{switch}
  <a class="pill" href="{report.TALKIXA_URL}" target="_blank" rel="noopener">Built at Talkixa &nearr;</a></div>
</header>
<h1>{html.escape(h1)}</h1>
<p class="sub">{html.escape(sub)}</p>
{banner}
<form method="post" action="/check">
  <input type="hidden" name="lang" value="{'ar' if ar else 'en'}">
  <textarea name="spec" spellcheck="false" dir="ltr">{html.escape(spec)}</textarea>
  <div class="row">
    <button type="submit" name="action" value="check">{html.escape(FORM_AR["button"] if ar else "Check my bot")}</button>
    <button type="submit" name="action" value="fix" class="ghost">{html.escape(FORM_AR["fix"] if ar else "Fix it for me")}</button>
    <span class="hint">{html.escape(FORM_AR["hint"] if ar else "From a terminal:")} <code dir="ltr">python3 -m wapc check your-bot.json</code></span>
  </div>
</form>
<footer>
  <p>{html.escape(report.TALKIXA_LINE)} <a href="{report.TALKIXA_URL}" target="_blank" rel="noopener">talkixa.com</a></p>
</footer>
</div></body></html>"""


QUIZ_TEXT = {
    "en": {"h1": "No spec yet? Answer these questions",
           "sub": "Each answer becomes part of a bot spec, and the full rule set runs on it, so every finding "
                  "quotes the clause and says what to change. Nothing is stored.",
           "if": "Only if you answered yes to the question about messaging people first.",
           "button": "Show my report", "spec": "See the spec built from your answers"},
    "ar": {"h1": "مش عندك ملف للبوت؟ جاوب على الأسئلة دي",
           "sub": "كل إجابة بتتحول لجزء من وصف البوت، وبتتفحص بكل القواعد، فكل ملاحظة بتقتبس البند وبتقول تغيّر إيه. "
                  "مفيش حاجة بتتحفظ.",
           "if": "بس لو جاوبت بنعم على سؤال إنك بتراسل الناس الأول.",
           "button": "اعرض التقرير", "spec": "شوف وصف البوت اللي اتعمل من إجاباتك"},
    "fr": {"h1": "Pas encore de spec ? Répondez à ces questions",
           "sub": "Chaque réponse devient une partie de la spec du bot, et toutes les règles s'appliquent : chaque "
                  "remarque cite la clause et dit quoi changer. Rien n'est conservé.",
           "if": "Seulement si vous avez répondu oui à la question sur les messages envoyés en premier.",
           "button": "Voir mon rapport", "spec": "Voir la spec construite à partir de vos réponses"},
    "es": {"h1": "¿Aún no tienes la especificación? Responde estas preguntas",
           "sub": "Cada respuesta pasa a la especificación del bot y se aplican todas las reglas: cada hallazgo "
                  "cita la cláusula y dice qué cambiar. No se guarda nada.",
           "if": "Solo si respondiste que sí a la pregunta sobre escribir primero.",
           "button": "Ver mi informe", "spec": "Ver la especificación creada con tus respuestas"},
    "pt": {"h1": "Ainda sem especificação? Responda a estas perguntas",
           "sub": "Cada resposta vira parte da especificação do bot e todas as regras são aplicadas: cada achado "
                  "cita a cláusula e diz o que mudar. Nada é guardado.",
           "if": "Só se você respondeu sim à pergunta sobre mandar mensagem primeiro.",
           "button": "Ver meu relatório", "spec": "Ver a especificação criada com suas respostas"},
    "de": {"h1": "Noch keine Spezifikation? Beantworten Sie diese Fragen",
           "sub": "Jede Antwort wird Teil der Bot-Spezifikation, und alle Regeln laufen darauf: Jeder Befund "
                  "zitiert die Klausel und sagt, was zu ändern ist. Nichts wird gespeichert.",
           "if": "Nur wenn Sie die Frage zum Erstkontakt mit Ja beantwortet haben.",
           "button": "Bericht anzeigen", "spec": "Die aus Ihren Antworten erstellte Spezifikation ansehen"},
    "tr": {"h1": "Henüz bir tanım dosyanız yok mu? Bu soruları yanıtlayın",
           "sub": "Her yanıt bot tanımının bir parçası olur ve tüm kurallar uygulanır: her bulgu maddeyi alıntılar "
                  "ve neyin değişeceğini söyler. Hiçbir şey saklanmaz.",
           "if": "Yalnızca önce siz yazıyor musunuz sorusuna evet dediyseniz.",
           "button": "Raporumu göster", "spec": "Yanıtlarınızdan oluşturulan tanımı görün"},
}


def quiz_page(lang: str = "en", message: str = "") -> str:
    from . import quiz as quiz_mod

    qlang = lang if lang in QUIZ_TEXT else "en"
    words = QUIZ_TEXT[qlang]
    parts = []
    for question in quiz_mod.QUESTIONS:
        name = html.escape(question.id)
        label = html.escape(question.prompt(qlang))
        note = f'<div class="hint">{html.escape(words["if"])}</div>' if question.ask_if else ""
        if question.options:
            choices = "".join(
                f'<label style="display:block;margin:4px 0"><input type="radio" name="{name}" '
                f'value="{html.escape(key)}"> {html.escape(question.option_label(key, qlang))}</label>'
                for key, _ in question.options
            )
            field_html = choices
        elif question.kind == "number":
            field_html = f'<input type="number" min="1" name="{name}" style="padding:8px;width:12em">'
        elif question.id == "sample":
            field_html = f'<textarea name="{name}" style="min-height:90px" dir="auto"></textarea>'
        else:
            field_html = f'<input type="text" name="{name}" maxlength="300" dir="auto" style="padding:8px;width:100%">'
        parts.append(f'<fieldset class="card" style="border:1px solid #e4e7ec;border-radius:10px;padding:12px 14px;'
                     f'margin:0 0 12px"><legend style="font-weight:600">{label}</legend>{note}{field_html}</fieldset>')
    banner = f'<div class="err">{html.escape(message)}</div>' if message else ""
    direction = ' dir="rtl"' if qlang == "ar" else ""
    return f"""<!doctype html>
<html lang="{qlang}"{direction}><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>wa-policy-check: questionnaire</title><style>{FORM_CSS}</style></head>
<body><div class="wrap">
<header class="top"><div class="brand"><a href="/?lang={html.escape(lang)}" style="color:inherit;text-decoration:none">wa-policy-check</a></div></header>
<h1>{html.escape(words["h1"])}</h1>
<p class="sub">{html.escape(words["sub"])}</p>
{banner}
<form method="post" action="/quiz">
<input type="hidden" name="lang" value="{html.escape(lang)}">
{''.join(parts)}
<div class="row"><button type="submit">{html.escape(words["button"])}</button></div>
</form>
</div></body></html>"""


def quiz_report(answers: dict, lang: str = "en") -> str:
    from . import quiz as quiz_mod

    spec = quiz_mod.build_spec(answers)
    bot = model.Bot.from_dict(spec, source="questionnaire")
    page = report.to_html(engine.check(bot), lang=lang)
    words = QUIZ_TEXT.get(lang, QUIZ_TEXT["en"])
    block = (f'<details style="max-width:1040px;margin:20px auto;padding:0 22px"><summary>{html.escape(words["spec"])}'
             f'</summary><pre dir="ltr" style="white-space:pre-wrap">'
             f'{html.escape(json.dumps(spec, ensure_ascii=False, indent=2))}</pre></details>')
    return page.replace("</body>", block + "</body>", 1) if "</body>" in page else page + block


def _lang(value: str) -> str:
    return i18n._norm(value)


def _localised(data: dict, payload: object) -> dict:
    """Findings carry their title and fix in the language the caller asked for."""
    lang = _lang(str(payload.get("lang"))) if isinstance(payload, dict) else "en"
    if lang == "en":
        return data
    for finding in data.get("findings", []):
        title, fix = i18n.rule_text(finding.get("rule", ""), finding.get("title", ""), finding.get("fix", ""), lang)
        finding["title"], finding["fix"] = title, fix
        finding["severity_label"] = i18n.severity_label(finding.get("severity", ""), lang, finding.get("severity_label", ""))
    data["summary"]["risk_line"] = i18n.risk_line(data["summary"].get("worst_severity", "none"), lang, data["summary"].get("risk_line", ""))
    return data


def _payload(raw: str) -> dict:
    """The JSON body of an API call, or {} when it is not an object."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise model.SpecError(f"the request body was not valid JSON: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise model.SpecError('send {"spec": "..."} as the JSON body')
    return data


def check_text(text: str):
    """Pasted text -> a Result, whether it is a spec or a traffic log."""
    if traffic.looks_like_traffic(text):
        try:
            return engine.check_traffic(traffic.loads(text, source="pasted log"))
        except traffic.TrafficError as exc:
            raise model.SpecError(str(exc)) from exc
    bot, _ = parse_spec(text)
    return engine.check(bot)


def parse_spec(text: str) -> tuple[model.Bot, object]:
    """Pasted text -> (bot, raw JSON or None). Raises model.SpecError on bad input."""
    stripped = text.strip().lstrip("\ufeff")
    if not stripped:
        raise model.SpecError("paste a bot spec or some message copy first")
    if model.looks_like_template_csv(stripped):
        data = model.templates_from_csv(stripped)
        return model.Bot.from_dict(data, source="pasted template sheet"), data
    if stripped[:1] in {"{", "["}:
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise model.SpecError(
                f"that is not valid JSON: {exc.msg} at line {exc.lineno}, column {exc.colno}"
            ) from exc
        return model.Bot.from_dict(data, source="pasted into the web UI"), data
    return model.Bot.from_text(stripped, source="pasted message copy"), None


def _health_or_none(text: str):
    """The account-health reading of a log that holds account events and no messages."""
    from . import health as health_mod

    try:
        return health_mod.run(text, source="pasted log")
    except health_mod.HealthError:
        return None


def health_page(result) -> str:
    from . import health as health_mod

    body = html.escape(health_mod.to_text(result))
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width, initial-scale=1"><title>wa-policy-check: account health</title>'
            f'<style>{FORM_CSS}</style></head><body><div class="wrap"><pre style="white-space:pre-wrap">{body}'
            f'</pre><p><a href="/">&larr; back</a></p></div></body></html>')


def check_spec(text: str, lang: str = "en") -> str:
    """Turn pasted text into a report page. Raises model.SpecError on bad input.

    A Cloud API webhook log or a send log is read as traffic; everything else is
    read as a bot spec, template JSON or plain copy."""
    if traffic.looks_like_traffic(text):
        try:
            log = traffic.loads(text, source="pasted log")
        except traffic.TrafficError as exc:
            health_result = _health_or_none(text)
            if health_result is not None:
                return health_page(health_result)
            raise model.SpecError(str(exc)) from exc
        return report.to_html(engine.check_traffic(log), lang=lang)
    bot, _ = parse_spec(text)
    return report.to_html(engine.check(bot), lang=lang)


def fix_page(text: str, lang: str = "en") -> str:
    """Run the fixer and show the corrected spec with what changed and what is left."""
    if traffic.looks_like_traffic(text):
        raise model.SpecError("automatic fixes work on a bot spec or template JSON; a message log can only be checked")
    _, data = parse_spec(text)
    if data is None:
        raise model.SpecError("automatic fixes need a JSON spec or Meta template JSON, not plain text")
    result = fixer.fix(data)
    ar = lang == "ar"
    fixed = json.dumps(result.spec, indent=2, ensure_ascii=False)
    changes = "".join(f"<li>{html.escape(c)}</li>" for c in result.changes) or "<li>-</li>"
    manual = "".join(f"<li>{html.escape(m)}</li>" for m in result.manual) or "<li>-</li>"
    t = {
        "title": "التصليح الأوتوماتيك" if ar else "Automatic fixes",
        "score": "الدرجة" if ar else "Score",
        "changed": "اللي اتصلح" if ar else "Changed for you",
        "manual": "محتاج منك" if ar else "Needs you",
        "spec": "الملف بعد التصليح" if ar else "The fixed spec",
        "again": "افحص الملف الجديد" if ar else "Check the fixed spec",
    }
    direction = ' dir="rtl"' if ar else ""
    return f"""<!doctype html>
<html lang="{'ar' if ar else 'en'}"{direction}><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>wa-policy-check fixes</title><style>{FORM_CSS}
li {{ margin: 4px 0; }} .score {{ font-size: 22px; font-weight: 700; }}</style></head>
<body><div class="wrap">
<header class="top"><div class="brand">wa-policy-check <span>WhatsApp policy checker</span></div>
<a class="pill" href="/{'?lang=ar' if ar else ''}">&larr;</a></header>
<h1>{t["title"]}</h1>
<p class="score">{t["score"]}: {result.before.score} &rarr; {result.after.score} / 100</p>
<h2>{t["changed"]}</h2><ul dir="auto">{changes}</ul>
<h2>{t["manual"]}</h2><ul dir="auto">{manual}</ul>
<h2>{t["spec"]}</h2>
<form method="post" action="/check">
  <input type="hidden" name="lang" value="{'ar' if ar else 'en'}">
  <textarea name="spec" spellcheck="false" dir="ltr">{html.escape(fixed)}</textarea>
  <div class="row"><button type="submit" name="action" value="check">{t["again"]}</button></div>
</form>
</div></body></html>"""


def rules_payload() -> list[dict]:
    out = []
    for rule in RULES:
        clause = policy.get(rule.clause)
        out.append({
            "id": rule.id, "title": rule.title, "severity": rule.severity,
            "title_ar": i18n.RULES_AR.get(rule.id, ("", ""))[0],
            "clause": {"section": clause.section, "url": clause.link, "quote": clause.quote,
                       "paraphrase": clause.paraphrase},
        })
    return out


class Handler(BaseHTTPRequestHandler):
    server_version = "wa-policy-check/0.2"
    sys_version = ""
    timeout = 20  # seconds a client may take to send its request

    def do_GET(self) -> None:  # noqa: N802
        url = urlsplit(self.path)
        lang = _lang(parse_qs(url.query).get("lang", ["en"])[0])
        if url.path in {"/", "/index.html"}:
            self._send(200, webui.page(lang, _sample_text()))
        elif url.path in {"/webhook", "/dashboard", "/metrics", "/dashboard/optouts.csv"}:
            self._receiver_get(url)
        elif url.path == "/editor":
            from . import editor

            self._send(200, editor.page(lang))
        elif url.path == "/quiz":
            self._send(200, quiz_page(lang))
        elif url.path == "/api/quiz":
            from . import quiz as quiz_mod

            self._json(200, {"questions": quiz_mod.questions_payload(lang)})
        elif url.path == "/sample.json":
            self._send(200, _sample_text(), content_type="application/json; charset=utf-8")
        elif url.path == "/api/rules":
            self._json(200, {"policy_version": policy.POLICY_LAST_UPDATED, "rules": rules_payload()})
        elif url.path == "/health":
            self._send(200, "ok", content_type="text/plain; charset=utf-8")
        else:
            self._send(404, "not found", content_type="text/plain; charset=utf-8")

    def do_HEAD(self) -> None:  # noqa: N802
        self.do_GET()

    def do_POST(self) -> None:  # noqa: N802
        try:
            self._post()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:  # never leak a traceback, never drop the connection silently
            try:
                self._send(500, "the checker could not read this input", content_type="text/plain; charset=utf-8")
            except Exception:
                pass

    def _post(self) -> None:
        path = urlsplit(self.path).path
        if path == "/webhook":
            self._receiver_post()
            return
        if path not in {"/check", "/api/check", "/api/fix", "/api/pdf", "/api/appeal", "/api/bench", "/api/health", "/quiz", "/api/quiz", "/api/editor"}:
            self._send(404, "not found", content_type="text/plain; charset=utf-8")
            return
        raw = self._read_body()
        if raw is None:
            return
        content_type = (self.headers.get("Content-Type") or "").lower()
        api = path.startswith("/api/")

        if path == "/quiz":
            from . import quiz as quiz_mod

            form = parse_qs(raw, max_num_fields=40)
            answers = {key: values[0] for key, values in form.items() if key != "lang" and values}
            lang = _lang(form.get("lang", ["en"])[0])
            try:
                self._send(200, quiz_report(answers, lang))
            except quiz_mod.QuizError as exc:
                self._send(400, quiz_page(lang, message=str(exc)))
            return

        if api:
            self._api(path, raw)
            return

        lang, action = "en", "check"
        if "application/json" in content_type:
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                self._send(400, form_page("the request body was not valid JSON"))
                return
            if not isinstance(payload, dict):
                self._send(400, form_page('send {"spec": "..."} as the JSON body'))
                return
            text = str(payload.get("spec") or "")
            lang = "ar" if payload.get("lang") == "ar" else "en"
        else:
            form = parse_qs(raw, max_num_fields=10)
            text = form.get("spec", [""])[0]
            lang = "ar" if form.get("lang", [""])[0] == "ar" else "en"
            action = form.get("action", ["check"])[0]
        try:
            page = fix_page(text, lang) if action == "fix" else check_spec(text, lang)
        except model.SpecError as exc:
            self._send(400, form_page(str(exc), spec=text, lang=lang))
            return
        self._send(200, page)

    # -- the webhook receiver (only when serve --webhook-log is on) ------
    def _receiver(self):
        return getattr(self.server, "receiver", None)

    def _receiver_get(self, url) -> None:
        from . import receiver

        config = self._receiver()
        if config is None:
            self._send(404, "not found", content_type="text/plain; charset=utf-8")
            return
        query = parse_qs(url.query)
        if url.path == "/webhook":
            challenge = receiver.verify_subscription(config, query)
            if challenge is None:
                self._send(403, "verification failed", content_type="text/plain; charset=utf-8")
            else:
                self._send(200, challenge, content_type="text/plain; charset=utf-8")
            return
        if not receiver.dashboard_allowed(config, self.client_address[0], query):
            self._send(403, "set WAPC_DASHBOARD_TOKEN and open /dashboard?token=...",
                       content_type="text/plain; charset=utf-8")
            return
        if url.path == "/metrics":
            self._send(200, receiver.metrics(config), content_type="text/plain; version=0.0.4; charset=utf-8")
            return
        if url.path == "/dashboard/optouts.csv":
            self._file(200, receiver.optouts_csv(config).encode("utf-8"), "text/csv; charset=utf-8", "optouts.csv")
            return
        self._send(200, receiver.dashboard(config, (query.get("token") or [""])[0] if config.dashboard_token else ""))

    def _receiver_post(self) -> None:
        from . import receiver

        config = self._receiver()
        if config is None:
            self._send(404, "not found", content_type="text/plain; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY:
            self._send(413, "payload too large", content_type="text/plain; charset=utf-8")
            return
        body = self.rfile.read(length)
        if not receiver.signature_ok(config, body, self.headers.get("X-Hub-Signature-256") or ""):
            config.counts["bad_signature"] += 1
            self._send(401, "bad signature", content_type="text/plain; charset=utf-8")
            return
        status, message = receiver.append(config, body)
        self._send(status, message, content_type="text/plain; charset=utf-8")

    # -- helpers --------------------------------------------------------
    def _read_body(self) -> str | None:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            self._send(400, "bad Content-Length", content_type="text/plain; charset=utf-8")
            return None
        if length < 0:
            self._send(400, "bad Content-Length", content_type="text/plain; charset=utf-8")
            return None
        if length > MAX_BODY:
            self._send(413, f"request too large (limit {MAX_BODY // 1000} KB)",
                       content_type="text/plain; charset=utf-8")
            return None
        return self.rfile.read(length).decode("utf-8", "replace")

    def _api(self, path: str, raw: str) -> None:
        if path == "/api/health":
            # The log may be posted as is (JSON, a list, or one payload per line) or as {"log": ...}.
            try:
                wrapped = json.loads(raw)
            except json.JSONDecodeError:
                wrapped = None
            if isinstance(wrapped, dict) and "log" in wrapped:
                log = wrapped["log"]
                self._health_api(log if isinstance(log, str) else json.dumps(log))
            else:
                self._health_api(raw)
            return
        try:
            payload = json.loads(raw) if raw.strip() else None
        except json.JSONDecodeError as exc:
            self._json(400, {"error": f"invalid JSON: {exc.msg} at line {exc.lineno}"})
            return
        if payload is None:
            self._json(400, {"error": "send a bot spec as the JSON body"})
            return
        if path in {"/api/pdf", "/api/appeal"}:
            self._document(path, payload)
            return
        if path == "/api/bench":
            self._bench(payload)
            return
        if path == "/api/editor":
            from . import editor

            fields = payload.get("fields") if isinstance(payload, dict) else None
            try:
                self._json(200, editor.review(fields, _lang(str(payload.get("lang") or "en"))))
            except model.SpecError as exc:
                self._json(400, {"error": str(exc)})
            return
        if path == "/api/quiz":
            from . import quiz as quiz_mod

            answers = payload.get("answers", payload) if isinstance(payload, dict) else payload
            try:
                spec = quiz_mod.build_spec(answers)
            except quiz_mod.QuizError as exc:
                self._json(400, {"error": str(exc)})
                return
            result = engine.check(model.Bot.from_dict(spec, source="questionnaire")).to_dict()
            result["spec"] = spec
            self._json(200, _localised(result, payload))
            return
        # {"spec": "<text or JSON string>"} or the spec itself
        wrapped = isinstance(payload, dict) and set(payload) <= {"spec", "lang", "ignore"} and "spec" in payload
        ignore_raw = payload.get("ignore") if wrapped else None
        ignore_list = (
            [str(item) for item in ignore_raw if isinstance(item, (str, int))]
            if isinstance(ignore_raw, list) else []
        )
        # A webhook payload or send log, posted as is or as the "spec" value, is traffic.
        log_text = None
        if wrapped:
            value = payload["spec"]
            log_text = value if isinstance(value, str) else json.dumps(value)
        else:
            log_text = raw
        if log_text and traffic.looks_like_traffic(log_text):
            if path == "/api/fix":
                self._json(400, {"error": "fix works on a bot spec or template JSON; a message log can only be scanned"})
                return
            try:
                log = traffic.loads(log_text, source="api")
            except traffic.TrafficError as exc:
                health_result = _health_or_none(log_text)
                if health_result is not None and path != "/api/fix":
                    self._json(200, health_result.to_dict())
                    return
                self._json(400, {"error": str(exc)})
                return
            self._json(200, _localised(engine.check_traffic(log, ignore=ignore_list).to_dict(), payload))
            return
        if wrapped:
            spec_value = payload["spec"]
            ignore = ignore_list
            if isinstance(spec_value, str):
                try:
                    bot, data = parse_spec(spec_value)
                except model.SpecError as exc:
                    self._json(400, {"error": str(exc)})
                    return
            else:
                data = spec_value
                bot = None
        else:
            data, bot, ignore = payload, None, []
        try:
            if path == "/api/fix":
                if data is None:
                    self._json(400, {"error": "automatic fixes need a JSON spec"})
                    return
                self._json(200, fixer.fix(data).to_dict())
                return
            if bot is None:
                bot = model.Bot.from_dict(data, source="api")
            ignore_list = [str(item) for item in ignore] if isinstance(ignore, list) else []
            self._json(200, _localised(engine.check(bot, ignore=ignore_list).to_dict(), payload))
        except model.SpecError as exc:
            self._json(400, {"error": str(exc)})

    def _document(self, path: str, payload: dict) -> None:
        """PDF report and appeal letter, built from the same pasted text."""
        from . import appeal as appeal_mod

        text = payload.get("spec")
        if not isinstance(text, str) or not text.strip():
            self._json(400, {"error": "send the spec or log as \"spec\""})
            return
        lang = _lang(str(payload.get("lang") or "en"))
        try:
            result = check_text(text)
        except model.SpecError as exc:
            self._json(400, {"error": str(exc)})
            return
        if path == "/api/pdf":
            self._file(200, pdf.render_report(result, lang=lang), "application/pdf", "policy-report.pdf")
            return
        details = appeal_mod.AppealDetails(
            number=str(payload.get("number") or ""),
            waba_id=str(payload.get("waba_id") or ""),
            business=str(payload.get("business") or result.bot.business_name or ""),
            contact_email=str(payload.get("email") or ""),
            restricted_on=str(payload.get("restricted_on") or ""),
            restriction_reason=str(payload.get("reason") or ""),
            channel=result.bot.channel,
        )
        if str(payload.get("format") or "md") == "pdf":
            self._file(200, appeal_mod.render_pdf(result, details, lang=lang), "application/pdf", "appeal-letter.pdf")
            return
        letter = appeal_mod.build(result, details, lang=lang)
        self._send(200, letter, content_type="text/markdown; charset=utf-8")

    def _health_api(self, text: str) -> None:
        from . import health as health_mod

        try:
            result = health_mod.run(text, source="api")
        except health_mod.HealthError as exc:
            self._json(400, {"error": str(exc)})
            return
        self._json(200, result.to_dict())

    def _bench(self, payload: object) -> None:
        """Score the template forecast against the decisions in a posted export."""
        from . import bench as bench_mod

        events = None
        export = payload
        if isinstance(payload, dict) and "export" in payload:
            export = payload["export"]
            events = payload.get("events")
        def as_text(value: object) -> str:
            return value if isinstance(value, str) else json.dumps(value)
        try:
            result = bench_mod.run(as_text(export), source="api",
                                   extra_text=as_text(events) if events is not None else None)
        except bench_mod.BenchError as exc:
            self._json(400, {"error": str(exc)})
            return
        self._json(200, result.to_dict())

    def _json(self, status: int, data: object) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False, indent=2),
                   content_type="application/json; charset=utf-8")

    def _send(self, status: int, body: str, content_type: str = "text/html; charset=utf-8") -> None:
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(encoded)))
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(encoded)

    def _file(self, status: int, data: bytes, content_type: str, filename: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def log_message(self, fmt: str, *args) -> None:  # quiet by default; never logs bodies
        if getattr(self.server, "verbose", False):
            super().log_message(fmt, *args)


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64


def serve(host: str = "127.0.0.1", port: int = 8000, verbose: bool = False, webhook_log: str | None = None) -> None:
    from . import receiver

    config = receiver.Config.from_env(webhook_log) if webhook_log else None  # before binding the port
    httpd = _Server((host, port), Handler)
    httpd.verbose = verbose  # type: ignore[attr-defined]
    httpd.receiver = config  # type: ignore[attr-defined]
    print(f"wa-policy-check running at http://{host}:{port}  (Ctrl-C to stop)")
    if webhook_log:
        print(f"webhook receiver on: POST /webhook -> {webhook_log}; dashboard at /dashboard")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        httpd.server_close()
