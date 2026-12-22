"""The template editor: write a template, see it on a phone, see what Meta's review will say.

Template tools sold with messaging platforms check formatting while you type. This
editor does that and more: every keystroke (debounced) runs the full rule set on the
template, shows the forecast, the category Meta will likely file it under, the
rejection code it would most likely get, each finding with its fix, a safe rewrite,
and the exact JSON to send to Meta's `POST /<WABA_ID>/message_templates`. Nothing
leaves the machine that serves the page.
"""

from __future__ import annotations

import json
import re
from typing import Any

from . import engine, fixer, i18n, model, report

VAR = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
CATEGORIES = ("marketing", "utility", "authentication")

TEXT = {
    "en": {"title": "Template editor", "sub": "Write the template on the left. The phone shows what the customer sees; the panel under it says what Meta's review will most likely do, and why.",
           "name": "Name", "language": "Language code", "category": "Category", "header": "Header (optional)",
           "body": "Body", "footer": "Footer (optional)", "buttons": "Buttons, one per line: Label, Label=https://..., Label=+1..., Copy code",
           "examples": "Sample values for {{1}}, {{2}}... separated by |", "forecast": "Forecast", "files_as": "Meta will likely file it as",
           "reason": "Likely rejection code", "none": "No findings. This reads like a template Meta approves.",
           "copy": "Copy Meta JSON", "copied": "Copied", "fixed": "A safer version", "use": "Use this version",
           "back": "Back to the checker", "pass": "pass", "warn": "warn", "fail": "fail", "chars": "characters"},
    "ar": {"title": "محرر القوالب", "sub": "اكتب القالب على اليمين. الموبايل بيوريك اللي العميل هيشوفه، واللوحة اللي تحته بتقول مراجعة Meta غالبًا هتعمل إيه وليه.",
           "name": "الاسم", "language": "كود اللغة", "category": "الفئة", "header": "العنوان (اختياري)",
           "body": "النص", "footer": "التذييل (اختياري)", "buttons": "الأزرار، زرار في كل سطر: الاسم، الاسم=https://...، الاسم=+20...، Copy code",
           "examples": "قيم مثال لـ {{1}} و{{2}}... مفصولة بـ |", "forecast": "التوقع", "files_as": "Meta غالبًا هتصنفه",
           "reason": "كود الرفض المتوقع", "none": "مفيش ملاحظات. ده شكل قالب Meta بتوافق عليه.",
           "copy": "انسخ JSON لـ Meta", "copied": "اتنسخ", "fixed": "نسخة أأمن", "use": "استخدم النسخة دي",
           "back": "ارجع للفاحص", "pass": "مقبول", "warn": "تحذير", "fail": "مرفوض", "chars": "حرف"},
    "fr": {"title": "Éditeur de modèles", "sub": "Écrivez le modèle à gauche. Le téléphone montre ce que voit le client ; le panneau dessous dit ce que la revue de Meta fera probablement, et pourquoi.",
           "name": "Nom", "language": "Code de langue", "category": "Catégorie", "header": "En-tête (facultatif)",
           "body": "Corps", "footer": "Pied (facultatif)", "buttons": "Boutons, un par ligne : Libellé, Libellé=https://..., Libellé=+33..., Copy code",
           "examples": "Valeurs d'exemple pour {{1}}, {{2}}... séparées par |", "forecast": "Prévision", "files_as": "Meta le classera probablement en",
           "reason": "Code de rejet probable", "none": "Aucune remarque. Cela ressemble à un modèle que Meta approuve.",
           "copy": "Copier le JSON pour Meta", "copied": "Copié", "fixed": "Une version plus sûre", "use": "Utiliser cette version",
           "back": "Retour au vérificateur", "pass": "ok", "warn": "attention", "fail": "rejet", "chars": "caractères"},
    "es": {"title": "Editor de plantillas", "sub": "Escribe la plantilla a la izquierda. El teléfono muestra lo que ve el cliente; el panel de abajo dice qué hará probablemente la revisión de Meta y por qué.",
           "name": "Nombre", "language": "Código de idioma", "category": "Categoría", "header": "Encabezado (opcional)",
           "body": "Cuerpo", "footer": "Pie (opcional)", "buttons": "Botones, uno por línea: Texto, Texto=https://..., Texto=+52..., Copy code",
           "examples": "Valores de ejemplo para {{1}}, {{2}}... separados por |", "forecast": "Previsión", "files_as": "Meta probablemente la clasificará como",
           "reason": "Código de rechazo probable", "none": "Sin hallazgos. Parece una plantilla que Meta aprueba.",
           "copy": "Copiar JSON para Meta", "copied": "Copiado", "fixed": "Una versión más segura", "use": "Usar esta versión",
           "back": "Volver al verificador", "pass": "bien", "warn": "aviso", "fail": "rechazo", "chars": "caracteres"},
    "pt": {"title": "Editor de modelos", "sub": "Escreva o modelo à esquerda. O celular mostra o que o cliente vê; o painel abaixo diz o que a revisão da Meta provavelmente fará, e por quê.",
           "name": "Nome", "language": "Código do idioma", "category": "Categoria", "header": "Cabeçalho (opcional)",
           "body": "Corpo", "footer": "Rodapé (opcional)", "buttons": "Botões, um por linha: Texto, Texto=https://..., Texto=+55..., Copy code",
           "examples": "Valores de exemplo para {{1}}, {{2}}... separados por |", "forecast": "Previsão", "files_as": "A Meta provavelmente vai classificar como",
           "reason": "Código de rejeição provável", "none": "Nenhum achado. Parece um modelo que a Meta aprova.",
           "copy": "Copiar JSON para a Meta", "copied": "Copiado", "fixed": "Uma versão mais segura", "use": "Usar esta versão",
           "back": "Voltar ao verificador", "pass": "ok", "warn": "aviso", "fail": "rejeição", "chars": "caracteres"},
    "de": {"title": "Vorlagen-Editor", "sub": "Schreiben Sie die Vorlage links. Das Telefon zeigt, was der Kunde sieht; das Feld darunter sagt, was Metas Prüfung wahrscheinlich tut und warum.",
           "name": "Name", "language": "Sprachcode", "category": "Kategorie", "header": "Kopfzeile (optional)",
           "body": "Text", "footer": "Fußzeile (optional)", "buttons": "Schaltflächen, eine pro Zeile: Text, Text=https://..., Text=+49..., Copy code",
           "examples": "Beispielwerte für {{1}}, {{2}}... getrennt durch |", "forecast": "Prognose", "files_as": "Meta stuft sie wahrscheinlich ein als",
           "reason": "Wahrscheinlicher Ablehnungscode", "none": "Keine Befunde. Das liest sich wie eine Vorlage, die Meta genehmigt.",
           "copy": "JSON für Meta kopieren", "copied": "Kopiert", "fixed": "Eine sicherere Fassung", "use": "Diese Fassung nehmen",
           "back": "Zurück zur Prüfung", "pass": "ok", "warn": "Warnung", "fail": "Ablehnung", "chars": "Zeichen"},
    "tr": {"title": "Şablon düzenleyici", "sub": "Şablonu solda yazın. Telefon müşterinin göreceğini gösterir; altındaki panel Meta incelemesinin büyük olasılıkla ne yapacağını ve nedenini söyler.",
           "name": "Ad", "language": "Dil kodu", "category": "Kategori", "header": "Başlık (isteğe bağlı)",
           "body": "Gövde", "footer": "Alt bilgi (isteğe bağlı)", "buttons": "Düğmeler, satır başına bir: Etiket, Etiket=https://..., Etiket=+90..., Copy code",
           "examples": "{{1}}, {{2}}... için örnek değerler, | ile ayrılmış", "forecast": "Tahmin", "files_as": "Meta büyük olasılıkla şöyle sınıflar",
           "reason": "Olası ret kodu", "none": "Bulgu yok. Bu, Meta'nın onayladığı bir şablon gibi görünüyor.",
           "copy": "Meta JSON'unu kopyala", "copied": "Kopyalandı", "fixed": "Daha güvenli bir sürüm", "use": "Bu sürümü kullan",
           "back": "Denetleyiciye dön", "pass": "geçer", "warn": "uyarı", "fail": "ret", "chars": "karakter"},
}

STARTER = {
    "name": "order_shipped",
    "language": "en",
    "category": "utility",
    "header": "",
    "body": "Hi {{1}}, your order {{2}} has shipped and arrives on {{3}}.",
    "footer": "",
    "buttons": "Track order=https://shop.example/track",
    "examples": "Mona|1042|Thursday",
}


def _buttons(text: str) -> list[dict[str, str]]:
    out = []
    for line in (text or "").replace("|", "\n").splitlines():
        label = line.strip()
        if not label:
            continue
        target = ""
        if "=" in label:
            label, target = (part.strip() for part in label.split("=", 1))
        lowered = label.lower()
        if target.lower() in {"otp", "copy_code", "copy code"} or (not target and lowered in {"copy code", "copy", "نسخ الكود"}):
            out.append({"type": "copy_code", "text": label[:60]})
        elif target.lower().startswith("http"):
            out.append({"type": "url", "text": label[:60], "url": target[:2000]})
        elif target.startswith("+"):
            out.append({"type": "phone_number", "text": label[:60], "phone_number": target[:30]})
        else:
            out.append({"type": "quick_reply", "text": label[:60]})
        if len(out) >= 12:
            break
    return out


def template_record(fields: dict[str, Any]) -> dict[str, Any]:
    """The editor's fields as the tool's own template shape."""
    if not isinstance(fields, dict):
        raise model.SpecError("send the editor fields as an object")

    def value(key: str, limit: int) -> str:
        raw = fields.get(key)
        return str(raw)[:limit] if isinstance(raw, (str, int, float)) else ""

    category = value("category", 30).strip().lower()
    record: dict[str, Any] = {
        "name": value("name", 512).strip() or "untitled",
        "language": value("language", 20).strip() or "en",
        "category": category if category in CATEGORIES else "marketing",
        "body": value("body", 5000),
    }
    for key, limit in (("header", 500), ("footer", 500)):
        if value(key, limit).strip():
            record[key] = value(key, limit)
    buttons = _buttons(value("buttons", 4000))
    if buttons:
        record["buttons"] = buttons
    examples = [part.strip() for part in value("examples", 2000).split("|") if part.strip()]
    if examples:
        record["examples"] = examples
    return record


def meta_payload(record: dict[str, Any]) -> dict[str, Any]:
    """The body for Meta's POST /<WABA_ID>/message_templates, built from the record."""
    examples = list(record.get("examples") or [])
    components: list[dict[str, Any]] = []
    header = record.get("header") or ""
    body = record.get("body") or ""
    header_vars = VAR.findall(header)
    body_vars = VAR.findall(body)
    if header:
        component: dict[str, Any] = {"type": "HEADER", "format": "TEXT", "text": header}
        if header_vars:
            component["example"] = {"header_text": [examples[0] if examples else "sample"]}
        components.append(component)
    component = {"type": "BODY", "text": body}
    if body_vars:
        offset = 1 if header_vars else 0
        values = examples[offset: offset + len(set(body_vars))]
        values += ["sample"] * (len(set(body_vars)) - len(values))
        component["example"] = {"body_text": [values]}
    components.append(component)
    if record.get("footer"):
        components.append({"type": "FOOTER", "text": record["footer"]})
    buttons = []
    for button in record.get("buttons") or []:
        kind = button.get("type")
        if kind == "url":
            buttons.append({"type": "URL", "text": button["text"], "url": button["url"]})
        elif kind == "phone_number":
            buttons.append({"type": "PHONE_NUMBER", "text": button["text"], "phone_number": button["phone_number"]})
        elif kind == "copy_code":
            buttons.append({"type": "COPY_CODE", "example": examples[-1] if examples else "CODE123"}
                           if record.get("category") != "authentication" else {"type": "OTP", "otp_type": "COPY_CODE"})
        else:
            buttons.append({"type": "QUICK_REPLY", "text": button["text"]})
    if buttons:
        components.append({"type": "BUTTONS", "buttons": buttons})
    return {"name": record.get("name"), "language": record.get("language"), "category": str(record.get("category")).upper(),
            "components": components}


def review(fields: dict[str, Any], lang: str = "en") -> dict[str, Any]:
    """Everything the editor shows under the phone."""
    record = template_record(fields)
    spec = {"templates": [record]}
    result = engine.check(model.Bot.from_dict(spec, source="template editor"))
    data = result.to_dict()
    for finding in data["findings"]:
        finding["title"], finding["fix"] = i18n.rule_text(finding.get("rule", ""), finding.get("title", ""),
                                                          finding.get("fix", ""), lang)
        finding["severity_label"] = i18n.severity_label(finding.get("severity", ""), lang,
                                                        finding.get("severity_label", ""))
    assessment = result.template_assessments[0].to_dict() if result.template_assessments else {}
    fixed = fixer.fix(json.loads(json.dumps(spec))).to_dict()
    fixed_record = (fixed.get("spec") or {}).get("templates", [{}])[0]
    rewrite = None
    if isinstance(fixed_record, dict) and fixed_record.get("body") and (
            fixed_record.get("body") != record["body"] or fixed_record.get("footer", "") != record.get("footer", "")
            or fixed_record.get("category", record["category"]) != record["category"]):
        rewrite = {"body": fixed_record["body"], "category": fixed_record.get("category", record["category"]),
                   "footer": fixed_record.get("footer", record.get("footer", ""))}
    return {
        "template": record,
        "assessment": assessment,
        "findings": data["findings"],
        "score": data["summary"]["score"],
        "rewrite": rewrite,
        "meta_payload": meta_payload(record),
        "lengths": {"header": len(record.get("header", "")), "body": len(record["body"]),
                    "footer": len(record.get("footer", ""))},
    }


CSS = """
:root { --ink:#101828; --muted:#667085; --line:#e4e7ec; --bg:#fbfbfc; --card:#fff; --wa:#efeae2; --bubble:#fff;
  --crit:#b42318; --high:#b54708; --med:#8a6100; --low:#175cd3; --ok:#067647; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 -apple-system, "Segoe UI", Roboto, Arial, sans-serif; }
.wrap { max-width:1120px; margin:0 auto; padding:24px 20px 60px; }
a { color:#175cd3; text-decoration:none; }
h1 { font-size:24px; margin:6px 0; } .sub { color:var(--muted); margin:0 0 18px; max-width:80ch; }
.grid { display:grid; grid-template-columns: minmax(0,1.1fr) minmax(0,0.9fr); gap:22px; }
@media (max-width: 860px) { .grid { grid-template-columns: 1fr; } }
label { display:block; font-size:13px; color:var(--muted); margin:10px 0 4px; }
input, select, textarea { width:100%; padding:9px 10px; border:1px solid #d0d5dd; border-radius:8px; font:14px/1.45 inherit; background:#fff; }
textarea { min-height:120px; font-family: ui-monospace, Menlo, Consolas, monospace; font-size:13.5px; }
.count { float:right; font-size:12px; color:var(--muted); } .count.over { color:var(--crit); font-weight:600; }
.phone { background:var(--wa); border-radius:22px; padding:18px 14px; min-height:220px; border:8px solid #1d2939; }
.bubble { background:var(--bubble); border-radius:10px; padding:8px 10px; max-width:92%; box-shadow:0 1px 1px rgba(0,0,0,.08); white-space:pre-wrap; word-wrap:break-word; }
.bubble .head { font-weight:700; margin-bottom:4px; } .bubble .foot { color:#8696a0; font-size:12.5px; margin-top:6px; }
.bubble .var { background:#d9fdd3; border-radius:4px; padding:0 2px; } .bubble code { font-family: ui-monospace, monospace; }
.btns { max-width:92%; } .btns div { background:var(--bubble); color:#027eb5; text-align:center; border-radius:10px; padding:8px; margin-top:4px; font-size:14px; }
.panel { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px 16px; margin-top:16px; }
.verdict { font-weight:700; text-transform:uppercase; } .v-pass { color:var(--ok); } .v-warn { color:var(--med); } .v-fail { color:var(--crit); }
.finding { border-top:1px solid var(--line); padding:10px 0 4px; } .finding .t { font-weight:600; } .finding .f { color:#344054; font-size:14px; }
.sev { font-size:11px; font-weight:700; text-transform:uppercase; margin-inline-end:6px; }
button { background:#101828; color:#fff; border:0; border-radius:8px; padding:9px 14px; font-weight:600; cursor:pointer; margin-top:10px; }
button.ghost { background:#fff; color:#101828; border:1px solid #d0d5dd; }
pre { white-space:pre-wrap; background:#f9fafb; border:1px solid var(--line); border-radius:8px; padding:10px; font-size:12.5px; max-height:260px; overflow:auto; }
"""

SCRIPT = r"""
const S = JSON.parse(document.getElementById('strings').textContent);
const LANG = document.getElementById('page').dataset.lang;
const $ = (id) => document.getElementById(id);
const FIELDS = ['name', 'language', 'category', 'header', 'body', 'footer', 'buttons', 'examples'];
const LIMITS = {header: 60, body: 1024, footer: 60};
let timer = null, last = null;

function el(tag, cls, text) { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
function fields() { const o = {}; FIELDS.forEach(k => o[k] = $(k).value); return o; }
function samples() { return $('examples').value.split('|').map(s => s.trim()).filter(Boolean); }

// WhatsApp markup, built as DOM nodes so nothing typed is ever parsed as HTML.
function withVars(target, text, offset) {
  const vals = samples();
  text.split(/(\{\{\s*[^{}]+?\s*\}\})/).forEach(part => {
    const m = part.match(/^\{\{\s*([^{}]+?)\s*\}\}$/);
    if (!m) { if (part) target.appendChild(document.createTextNode(part)); return; }
    const idx = /^\d+$/.test(m[1]) ? parseInt(m[1], 10) - 1 + (offset || 0) : -1;
    target.appendChild(el('span', 'var', idx >= 0 && vals[idx] ? vals[idx] : part));
  });
}

function rich(target, text, offset) {
  const re = /```([^`]+)```|\*([^*\n]+)\*|_([^_\n]+)_|~([^~\n]+)~/g;
  let at = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > at) withVars(target, text.slice(at, m.index), offset);
    const node = m[1] !== undefined ? el('code') : m[2] !== undefined ? el('strong') : m[3] !== undefined ? el('em') : el('s');
    withVars(node, m[1] !== undefined ? m[1] : m[2] !== undefined ? m[2] : m[3] !== undefined ? m[3] : m[4], offset);
    target.appendChild(node);
    at = re.lastIndex;
  }
  if (at < text.length) withVars(target, text.slice(at), offset);
}

function preview() {
  const phone = $('phone'); phone.replaceChildren();
  const bubble = el('div', 'bubble');
  const header = $('header').value;
  const headerVars = (header.match(/\{\{[^{}]+\}\}/g) || []).length;
  if (header.trim()) { const h = el('div', 'head'); rich(h, header, 0); bubble.appendChild(h); }
  const b = el('div'); rich(b, $('body').value, headerVars ? 1 : 0); bubble.appendChild(b);
  if ($('footer').value.trim()) bubble.appendChild(el('div', 'foot', $('footer').value));
  phone.appendChild(bubble);
  const lines = $('buttons').value.split(/\n|\|/).map(s => s.trim()).filter(Boolean);
  if (lines.length) {
    const box = el('div', 'btns');
    lines.slice(0, 10).forEach(line => box.appendChild(el('div', '', line.split('=')[0].trim())));
    phone.appendChild(box);
  }
  Object.keys(LIMITS).forEach(k => {
    const n = $(k).value.length, c = $('count-' + k);
    c.textContent = n + ' / ' + LIMITS[k] + ' ' + S.chars;
    c.className = 'count' + (n > LIMITS[k] ? ' over' : '');
  });
}

function show(data) {
  last = data;
  const box = $('result'); box.replaceChildren();
  const a = data.assessment || {};
  const head = el('div');
  head.appendChild(el('span', '', S.forecast + ': '));
  head.appendChild(el('span', 'verdict v-' + (a.verdict || 'pass'), S[a.verdict] || a.verdict || ''));
  head.appendChild(el('span', '', '  ' + (a.score !== undefined ? a.score + '/100' : '')));
  box.appendChild(head);
  if (a.predicted_category) box.appendChild(el('div', '', S.files_as + ': ' + a.predicted_category));
  if (a.likely_meta_reason) box.appendChild(el('div', '', S.reason + ': ' + a.likely_meta_reason));
  if (!data.findings.length) box.appendChild(el('p', '', S.none));
  const colours = {critical: 'var(--crit)', high: 'var(--high)', medium: 'var(--med)', low: 'var(--low)'};
  data.findings.forEach(f => {
    const item = el('div', 'finding');
    const t = el('div', 't'); const s = el('span', 'sev', f.severity_label || f.severity);
    s.style.color = colours[f.severity] || 'var(--muted)'; t.appendChild(s); t.appendChild(document.createTextNode(f.title));
    item.appendChild(t); item.appendChild(el('div', 'f', f.fix)); box.appendChild(item);
  });
  const fix = $('rewrite'); fix.replaceChildren();
  if (data.rewrite) {
    fix.appendChild(el('div', 't', S.fixed));
    fix.appendChild(el('pre', '', data.rewrite.body));
    const use = el('button', 'ghost', S.use);
    if (data.rewrite.footer) fix.appendChild(el('pre', '', data.rewrite.footer));
    use.onclick = () => { $('body').value = data.rewrite.body; if (data.rewrite.category) $('category').value = data.rewrite.category;
                          if (data.rewrite.footer !== undefined) $('footer').value = data.rewrite.footer; schedule(); };
    fix.appendChild(use);
  }
  $('json').textContent = JSON.stringify(data.meta_payload, null, 2);
}

async function check() {
  try {
    const resp = await fetch('/api/editor', {method: 'POST', headers: {'Content-Type': 'application/json'},
                                             body: JSON.stringify({fields: fields(), lang: LANG})});
    const data = await resp.json();
    if (resp.ok) show(data); else $('result').replaceChildren(el('p', '', data.error || resp.statusText));
  } catch (e) { $('result').replaceChildren(el('p', '', String(e))); }
}

function schedule() { preview(); clearTimeout(timer); timer = setTimeout(check, 350); }
FIELDS.forEach(k => $(k).addEventListener('input', schedule));
$('copy').onclick = async () => {
  try { await navigator.clipboard.writeText($('json').textContent); $('copy').textContent = S.copied; setTimeout(() => $('copy').textContent = S.copy, 1200); } catch (e) {}
};
schedule();
"""


def page(lang: str = "en") -> str:
    lang = i18n._norm(lang)
    words = TEXT.get(lang, TEXT["en"])
    rtl = lang in i18n.RTL
    strings = json.dumps(words, ensure_ascii=False).replace("</", "<\\/")
    esc = lambda s: (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))  # noqa: E731

    def field(key: str, kind: str = "input") -> str:
        value = esc(STARTER.get(key, ""))
        count = f'<span class="count" id="count-{key}"></span>' if key in {"header", "body", "footer"} else ""
        label = f'<label for="{key}">{esc(words[key])}{count}</label>'
        if kind == "textarea":
            return f'{label}<textarea id="{key}" dir="auto" spellcheck="false">{value}</textarea>'
        if kind == "select":
            options = "".join(f'<option value="{c}"{" selected" if c == STARTER["category"] else ""}>{c}</option>'
                              for c in CATEGORIES)
            return f'{label}<select id="{key}">{options}</select>'
        return f'{label}<input id="{key}" dir="auto" value="{value}">'

    return f"""<!doctype html>
<html lang="{lang}"{' dir="rtl"' if rtl else ''}><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{report.TOOL_NAME} · {esc(words['title'])}</title><style>{CSS}</style></head>
<body><div class="wrap" id="page" data-lang="{lang}">
<a href="/?lang={lang}">&larr; {esc(words['back'])}</a>
<h1>{esc(words['title'])}</h1><p class="sub">{esc(words['sub'])}</p>
<div class="grid">
  <div>
    {field('name')}{field('language')}{field('category', 'select')}{field('header')}
    {field('body', 'textarea')}{field('footer')}{field('buttons', 'textarea')}{field('examples')}
  </div>
  <div>
    <div class="phone" id="phone" dir="auto"></div>
    <div class="panel" id="result" aria-live="polite"></div>
    <div class="panel" id="rewrite"></div>
    <div class="panel"><pre id="json" dir="ltr"></pre><button id="copy" class="ghost">{esc(words['copy'])}</button></div>
  </div>
</div>
</div>
<script type="application/json" id="strings">{strings}</script>
<script>{SCRIPT}</script>
</body></html>"""
