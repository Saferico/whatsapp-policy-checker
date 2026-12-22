"""The guided web UI: paste, read the findings, take the fix away.

One page, no build step, no external asset. The browser posts the pasted text to
the same JSON API the CLI uses, and renders the answer. Nothing is stored, and
nothing leaves the machine: the only requests are back to the server that served
the page.

The page is deliberately a wizard rather than a form dump, because the person
who needs it most is an owner who has just been restricted, not an engineer:
step 1 paste or upload, step 2 the findings in plain language, step 3 take
something away (PDF, JSON, fixed spec, appeal letter).
"""

from __future__ import annotations

import json

from . import i18n, policy, report

LANGS = i18n.LANGS

CSS = """
:root { --ink:#101828; --muted:#667085; --line:#e4e7ec; --bg:#fbfbfc; --card:#fff;
  --crit:#b42318; --high:#b54708; --med:#8a6100; --low:#175cd3; --ok:#067647; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
  font:15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif; }
.wrap { max-width: 1040px; margin:0 auto; padding: 26px 22px 70px; }
header.top { display:flex; align-items:center; justify-content:space-between; gap:14px; flex-wrap:wrap; margin-bottom:22px; }
.brand { font-weight:700; font-size:18px; }
.brand span { color:var(--muted); font-weight:500; }
.langs { display:flex; gap:6px; flex-wrap:wrap; }
.langs a { font-size:12.5px; border:1px solid var(--line); background:#fff; border-radius:999px;
  padding:4px 10px; color:var(--muted); text-decoration:none; }
.langs a[aria-current="true"] { color:var(--ink); border-color:#98a2b3; font-weight:600; }
h1 { font-size:25px; margin:0 0 6px; letter-spacing:-0.02em; }
.sub { color:var(--muted); font-size:14px; margin:0 0 20px; max-width:78ch; }
.card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px 18px; margin-bottom:14px; }
textarea { width:100%; min-height:230px; padding:12px; border:1px solid #d0d5dd; border-radius:9px;
  font:13px/1.5 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.row { display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-top:12px; }
button { background:var(--ink); color:#fff; border:0; border-radius:8px; padding:10px 16px;
  font-size:14px; font-weight:600; cursor:pointer; }
button.ghost { background:#fff; color:var(--ink); border:1px solid #d0d5dd; }
button:disabled { opacity:.55; cursor:default; }
.hint { color:var(--muted); font-size:12.5px; }
.cards { display:grid; grid-template-columns:repeat(5, minmax(0,1fr)); gap:10px; margin:6px 0 14px; }
.kpi { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:10px 12px; }
.kpi .n { font-size:22px; font-weight:650; }
.kpi .k { font-size:11px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
.finding { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px 16px; margin-bottom:10px; }
.finding h3 { font-size:15.5px; margin:6px 0 4px; }
.badge { display:inline-block; font-size:11px; font-weight:650; letter-spacing:.05em; text-transform:uppercase;
  padding:3px 7px; border-radius:6px; color:#fff; }
.where { color:var(--muted); font-size:12.5px; margin:0 0 8px; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size:12.5px; }
.evidence { background:#f8f9fb; border:1px solid var(--line); border-radius:8px; padding:8px 10px; margin:0 0 10px; white-space:pre-wrap; }
.quote { border-left:3px solid #d0d5dd; padding:2px 0 2px 10px; margin:0 0 10px; color:#475467; font-size:13.5px; }
.fix { background:#f4f9f4; border:1px solid #d6e7d6; border-radius:8px; padding:10px 12px; }
.label { font-size:11px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); margin:8px 0 3px; font-weight:600; }
.err { background:#fef3f2; border:1px solid #fecdca; color:#b42318; padding:10px 12px; border-radius:8px; margin:10px 0; }
.grid2 { display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:10px; }
.grid2 label { font-size:12.5px; color:var(--muted); display:block; margin-bottom:3px; }
.grid2 input { width:100%; padding:8px 10px; border:1px solid #d0d5dd; border-radius:7px; font-size:14px; }
footer { margin-top:30px; border-top:1px solid var(--line); padding-top:14px; color:var(--muted); font-size:12.5px; }
footer a { color:#175cd3; text-decoration:none; }
@media (max-width: 700px) { .cards { grid-template-columns:repeat(2, minmax(0,1fr)); } .grid2 { grid-template-columns:1fr; } }
"""

STRINGS = (
    "title", "score", "grade", "where", "found", "policy", "fix", "note", "templates",
    "template", "declared", "predicted", "verdict", "pass", "warn", "fail", "no_findings",
    "summary_doc", "traffic", "disclaimer", "paste", "upload", "check", "download_pdf",
    "download_json", "fix_button", "appeal", "findings", "sample", "copy", "appeal_title",
    "number", "waba", "email", "restricted_on", "reason", "clear", "risk", "upload_hint", "empty",
)


def strings(lang: str) -> dict[str, object]:
    """Every string the page's script needs, in this language."""
    table: dict[str, object] = {key: i18n.ui(key, lang, "") for key in STRINGS}
    table.update({sev: i18n.severity_label(sev, lang, sev) for sev in ("critical", "high", "medium", "low")})
    table["risk_lines"] = {
        sev: i18n.risk_line(sev, lang, sev) for sev in ("critical", "high", "medium", "low", "none")
    }
    return table


JS = r"""
const S = JSON.parse(document.getElementById('strings').textContent);
const LANG = document.getElementById('page').dataset.lang;
const $ = (id) => document.getElementById(id);
let lastSpec = "";
let lastResult = null;

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function setBusy(busy) {
  $('check').disabled = busy;
  $('check').textContent = busy ? "..." : S.check;
}

async function post(path, payload, asBlob) {
  const resp = await fetch(path, {method: 'POST', headers: {'Content-Type': 'application/json'},
                                 body: JSON.stringify(payload)});
  if (!resp.ok) {
    let message = resp.statusText;
    try { const data = await resp.json(); message = data.error || message; } catch (e) {}
    throw new Error(message);
  }
  return asBlob ? resp.blob() : resp.json();
}

function save(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = name; document.body.appendChild(a); a.click();
  setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 500);
}

function severityColour(sev) {
  return {critical: 'var(--crit)', high: 'var(--high)', medium: 'var(--med)', low: 'var(--low)'}[sev] || 'var(--muted)';
}

function renderHealth(data) {
  const out = $('out');
  out.innerHTML = '';
  const cards = el('div', 'cards');
  [[data.account_state, 'account'], [data.messaging_limit || '-', 'limit'], [String(data.active.length), 'open']].forEach(([n, k]) => {
    const card = el('div', 'kpi'); card.appendChild(el('div', 'n', n)); card.appendChild(el('div', 'k', k)); cards.appendChild(card);
  });
  out.appendChild(cards);
  data.active.forEach((alert) => {
    const box = el('div', 'card');
    const title = el('div', 'label', alert.severity.toUpperCase() + ' · ' + (alert.at || ''));
    title.style.color = severityColour(alert.severity);
    box.appendChild(title);
    box.appendChild(el('div', '', alert.message));
    box.appendChild(el('div', 'hint', alert.action));
    out.appendChild(box);
  });
  if (!data.active.length) out.appendChild(el('div', 'card', 'Nothing open in this log.'));
}

function render(data) {
  if (data.tool === 'wa-policy-check health') { renderHealth(data); return; }
  lastResult = data;
  const out = $('out');
  out.innerHTML = '';
  const summary = data.summary;

  const cards = el('div', 'cards');
  const score = el('div', 'kpi');
  score.appendChild(el('div', 'n', String(summary.score)));
  score.appendChild(el('div', 'k', S.score + ' /100 · ' + summary.grade));
  score.firstChild.style.color = severityColour(summary.worst_severity);
  cards.appendChild(score);
  ['critical', 'high', 'medium', 'low'].forEach((sev) => {
    const card = el('div', 'kpi');
    const n = el('div', 'n', String(summary.counts[sev] || 0));
    n.style.color = severityColour(sev);
    card.appendChild(n);
    card.appendChild(el('div', 'k', S[sev] || sev));
    cards.appendChild(card);
  });
  out.appendChild(cards);

  out.appendChild(el('div', 'card', S.risk_lines[summary.worst_severity] || summary.risk_line));

  if (data.risk_model) {
    const box = el('div', 'card');
    box.appendChild(el('div', 'label', S.risk));
    const model = data.risk_model;
    box.appendChild(el('div', '', model.quality + ' · limit ' + model.limit + ' · ' + model.direction));
    model.drivers.forEach((driver) => {
      box.appendChild(el('div', 'hint', driver.signal + ': ' + driver.reading));
    });
    box.appendChild(el('div', 'hint', model.next_tier_note));
    box.appendChild(el('div', 'hint', model.caveat));
    out.appendChild(box);
  }

  const actions = el('div', 'row');
  const pdf = el('button', '', S.download_pdf);
  pdf.onclick = async () => {
    pdf.disabled = true;
    try { save(await post('/api/pdf', {spec: lastSpec, lang: LANG}, true), 'policy-report.pdf'); }
    catch (e) { alert(e.message); }
    pdf.disabled = false;
  };
  const jsonBtn = el('button', 'ghost', S.download_json);
  jsonBtn.onclick = () => save(new Blob([JSON.stringify(data, null, 2)], {type: 'application/json'}), 'policy-report.json');
  const fixBtn = el('button', 'ghost', S.fix_button);
  fixBtn.onclick = async () => {
    fixBtn.disabled = true;
    try {
      const fixed = await post('/api/fix', {spec: lastSpec});
      $('fixed-wrap').hidden = false;
      $('fixed').value = JSON.stringify(fixed.spec, null, 2);
      $('fixed-summary').textContent = S.score + ': ' + fixed.score_before + ' -> ' + fixed.score_after;
      $('fixed-changes').innerHTML = '';
      fixed.changes.forEach((c) => $('fixed-changes').appendChild(el('li', '', c)));
      fixed.manual.forEach((m) => $('fixed-manual').appendChild(el('li', '', m)));
    } catch (e) { alert(e.message); }
    fixBtn.disabled = false;
  };
  actions.appendChild(pdf); actions.appendChild(jsonBtn); actions.appendChild(fixBtn);
  out.appendChild(actions);

  const list = el('div', '');
  list.appendChild(el('h2', '', S.findings + ' (' + data.findings.length + ')'));
  if (!data.findings.length) list.appendChild(el('div', 'card', S.no_findings));
  data.findings.forEach((finding) => {
    const box = el('div', 'finding');
    const badge = el('span', 'badge', S[finding.severity] || finding.severity);
    badge.style.background = severityColour(finding.severity);
    box.appendChild(badge);
    box.appendChild(el('h3', '', finding.title));
    box.appendChild(el('div', 'where', S.where + ': ' + finding.location));
    box.appendChild(el('div', 'evidence mono', finding.evidence));
    box.appendChild(el('div', 'label', S.policy));
    const quote = el('div', 'quote', finding.clause.quote);
    const link = el('a', '', finding.clause.section);
    link.href = finding.clause.url; link.target = '_blank'; link.rel = 'noopener';
    quote.appendChild(document.createElement('br'));
    quote.appendChild(link);
    box.appendChild(quote);
    box.appendChild(el('div', 'label', S.fix));
    box.appendChild(el('div', 'fix', finding.fix));
    if (finding.note) box.appendChild(el('div', 'hint', S.note + ': ' + finding.note));
    list.appendChild(box);
  });

  if (data.templates && data.templates.length) {
    const box = el('div', 'card');
    box.appendChild(el('h2', '', S.templates));
    data.templates.forEach((t) => {
      box.appendChild(el('div', 'hint', t.name + ' · ' + t.declared_category + ' -> ' +
        t.predicted_category + ' · ' + (S[t.verdict] || t.verdict) + ' ' + t.score));
    });
    list.appendChild(box);
  }
  out.appendChild(list);
  $('appeal-wrap').hidden = false;
  out.scrollIntoView({behavior: 'smooth', block: 'start'});
}

async function check() {
  const text = $('spec').value;
  if (!text.trim()) { $('error').textContent = S.empty; $('error').hidden = false; return; }
  $('error').hidden = true;
  setBusy(true);
  try {
    lastSpec = text;
    render(await post('/api/check', {spec: text, lang: LANG}));
  } catch (e) {
    $('error').textContent = e.message;
    $('error').hidden = false;
  }
  setBusy(false);
}

async function makeAppeal() {
  const payload = {
    spec: lastSpec, lang: LANG,
    number: $('a-number').value, waba_id: $('a-waba').value,
    email: $('a-email').value, restricted_on: $('a-date').value, reason: $('a-reason').value,
  };
  try {
    save(await post('/api/appeal', Object.assign({format: 'pdf'}, payload), true), 'appeal-letter.pdf');
  } catch (e) { alert(e.message); }
}

$('check').onclick = check;
$('sample').onclick = () => { $('spec').value = document.getElementById('sample-text').textContent; };
$('clear').onclick = () => { $('spec').value = ''; $('out').innerHTML = ''; $('appeal-wrap').hidden = true; };
$('appeal').onclick = makeAppeal;
// ?demo=1 loads the sample and checks it, so a link can show the tool working.
if (new URLSearchParams(location.search).get('demo') === '1') {
  window.addEventListener('load', () => {
    $('spec').value = document.getElementById('sample-text').textContent;
    check();
  });
}

$('file').onchange = (event) => {
  const file = event.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => { $('spec').value = String(reader.result); };
  reader.readAsText(file);
};
"""


def page(lang: str, sample: str) -> str:
    lang = i18n._norm(lang)
    rtl = lang in i18n.RTL
    direction = ' dir="rtl"' if rtl else ""
    links = []
    for code in LANGS:
        current = ' aria-current="true"' if code == lang else ""
        links.append(f'<a href="/?lang={code}"{current}>{i18n.LANG_NAMES[code]}</a>')
    lang_links = "".join(links)
    payload = json.dumps(strings(lang), ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="{lang}"{direction}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{report.TOOL_NAME} · {i18n.ui('title', lang, 'WhatsApp policy check')}</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap" id="page" data-lang="{lang}">
  <header class="top">
    <div class="brand">{report.TOOL_NAME} <span>{i18n.ui('title', lang, 'WhatsApp policy check')}</span></div>
    <nav class="langs">{lang_links}</nav>
  </header>

  <h1>{i18n.ui('title', lang, 'WhatsApp policy check')}</h1>
  <p class="sub">{i18n.ui('disclaimer', lang)}</p>
  <p class="sub"><a href="/quiz?lang={lang}">{i18n.ui('quiz_link', lang)} &rarr;</a></p>
  <p class="sub"><a href="/editor?lang={lang}">{i18n.ui('editor_link', lang)} &rarr;</a></p>

  <div class="card">
    <div class="label">{i18n.ui('paste', lang)}</div>
    <textarea id="spec" spellcheck="false" dir="auto" aria-label="{i18n.ui('paste', lang)}"></textarea>
    <div class="row">
      <button id="check">{i18n.ui('check', lang)}</button>
      <label class="hint" for="file">{i18n.ui('upload', lang)} <input id="file" type="file" accept=".json,.jsonl,.csv,.txt" style="display:inline-block;max-width:210px"></label>
      <button class="ghost" id="sample" type="button">{i18n.ui('sample', lang)}</button>
      <button class="ghost" id="clear" type="button">{i18n.ui('clear', lang)}</button>
    </div>
    <p class="hint">{i18n.ui('upload_hint', lang)}</p>
    <div class="err" id="error" hidden></div>
  </div>

  <div id="out"></div>

  <div class="card" id="fixed-wrap" hidden>
    <h2>{i18n.ui('fix_button', lang)}</h2>
    <p class="hint" id="fixed-summary"></p>
    <ul id="fixed-changes"></ul>
    <ul id="fixed-manual"></ul>
    <textarea id="fixed" spellcheck="false" dir="ltr"></textarea>
  </div>

  <div class="card" id="appeal-wrap" hidden>
    <h2>{i18n.ui('appeal_title', lang)}</h2>
    <div class="grid2">
      <div><label for="a-number">{i18n.ui('number', lang)}</label><input id="a-number" placeholder="+20 100 000 0000"></div>
      <div><label for="a-waba">{i18n.ui('waba', lang)}</label><input id="a-waba"></div>
      <div><label for="a-email">{i18n.ui('email', lang)}</label><input id="a-email" type="email"></div>
      <div><label for="a-date">{i18n.ui('restricted_on', lang)}</label><input id="a-date" type="date"></div>
    </div>
    <div style="margin-top:10px"><label for="a-reason" class="hint">{i18n.ui('reason', lang)}</label>
      <input id="a-reason" style="width:100%;padding:8px 10px;border:1px solid #d0d5dd;border-radius:7px"></div>
    <div class="row"><button id="appeal" type="button">{i18n.ui('appeal', lang)}</button></div>
  </div>

  <footer>
    <p>We built this checker for our own WhatsApp automation at Talkixa. It is a standalone tool: Talkixa
    does not run these checks for you. <a href="{report.TALKIXA_URL}" target="_blank" rel="noopener">talkixa.com</a></p>
    <p>{i18n.ui('disclaimer', lang)}</p>
  </footer>
</div>
<script id="strings" type="application/json">{payload}</script>
<script id="sample-text" type="text/plain">{sample}</script>
<script>{JS}</script>
</body>
</html>
"""
