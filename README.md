# wa-policy-check

**English** · [العربية](README.ar.md) · [中文](README.zh-CN.md) · [Español](README.es.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)

**Paste your WhatsApp bot. Get the policy clause it breaks, the rewrite, and a fixed copy — offline, with no account and no API key.**

[![version](https://img.shields.io/badge/version-1.0.0-2ea44f)](https://github.com/Saferico/whatsapp-policy-checker/releases/tag/v1.0.0)
![license](https://img.shields.io/badge/license-MIT-2ea44f)
![python](https://img.shields.io/badge/python-%E2%89%A53.10-3776ab)
![tests](https://img.shields.io/badge/tests-390%20passing-2ea44f)
![dependencies](https://img.shields.io/badge/runtime%20dependencies-0-2ea44f)
![rules](https://img.shields.io/badge/rules-54-2ea44f)

![The local web UI: the sample bot is loaded, checked, and the results appear — a score, nine critical findings, and the first finding with the policy text quoted and the fix](docs/hero.gif)

[▶ demo.mp4](docs/demo.mp4) · 22.2 s · 1180x760 · H.264 · no audio
[⚖ Comparison with the alternatives](docs/COMPARISON.md)

*Recorded from the running web UI, not mocked up: `python3 -m wapc serve`, Load the sample, Check it, then the findings.*

## Why this exists

Meta's WhatsApp Business Messaging Policy is prose. A template gets rejected, or a number gets restricted, and the reason is one clause you have to find yourself in a document that is not written for the person who wrote the bot.

This tool reads the bot you already have — its flows, templates, opt-in records, or the webhook log it produces — and puts the clause next to the line that breaks it, with the fix written out. It runs on your machine, on your own files. It cannot see your account, your quality rating or your template history, and it says so on every page it writes.

It is not a Meta verdict and not legal advice. It is a reading of published policy, done carefully, before you send.

## Install

One command, standard library only, nothing to install:

```bash
git clone https://github.com/Saferico/whatsapp-policy-checker.git && cd whatsapp-policy-checker && python3 -m wapc check samples/nile-home-bot.json
```

Python 3.10 or newer. There is no `pip install`, no dependency to download and no build step: the checker, the PDF writer, the fonts subset and the web UI are the standard library. Prefer a package? `pip install .` gives you `wa-policy-check` as a command, and `docker build -t wa-policy-check .` gives you the image.

## What it looks like

| Screenshot | What it shows |
| --- | --- |
| <img src="docs/screenshot-wizard.png" width="420" alt="The web UI with the sample bot loaded"> | **The web UI.** Paste a spec, upload a file or load the sample; it goes only to the checker you are running, which stores nothing. `python3 -m wapc serve`, or add `?demo=1` to see it work immediately. |
| <img src="docs/screenshot-report.png" width="420" alt="The report: score, severity counts, and findings with the clause and the fix"> | **The report.** A 0-100 score and a grade, the findings by severity, and for each one: where it is, the offending line, the clause quoted word for word with a link, and the fix. This is the sample bot: 20 findings, 9 of them critical. |
| <img src="docs/screenshot-finding.png" width="420" alt="One finding in detail"> | **One finding, in full.** Severity, the flow it came from, the exact message copy (Arabic included), the policy text, the link to the section, and a fix written as instructions you can act on. |
| <img src="docs/screenshot-wizard-ar.png" width="420" alt="The same report in Arabic, right to left"> | **Arabic, right to left.** The whole interface, the findings and the fixes in Arabic; the quoted clause stays in its official English wording, because that is the text you have to answer to. |
| <img src="docs/screenshot-cli.png" width="420" alt="The CLI check in a terminal"> | **The CLI.** `wa-policy-check check bot.json`: severity counts, the score, the template review forecast, then each finding with its clause. Exits 1 when there is a critical finding, so CI can gate on it. |
| <img src="docs/screenshot-traffic.png" width="420" alt="Scanning a webhook log"> | **Real traffic.** Point it at a Cloud API webhook log or a send log and it checks what actually went out: messages after an opt-out, sends outside the 24-hour window, Meta's own error codes. |
| <img src="docs/screenshot-pdf.png" width="420" alt="The PDF report"> | **The PDF.** `--pdf report.pdf` writes a nine-page report with an embedded font, so it opens the same everywhere and stays searchable. Arabic is shaped and laid out right to left. |
| <img src="docs/screenshot-appeal.png" width="420" alt="The appeal letter panel"> | **The appeal letter.** For a number that is already restricted: your findings become the letter, with the clause quoted for each item and Meta's own appeal routes linked. |

Full size: [the web UI](docs/screenshot-wizard.png) · [the report](docs/screenshot-report.png) · [one finding](docs/screenshot-finding.png) · [Arabic](docs/screenshot-wizard-ar.png) · [the CLI](docs/screenshot-cli.png) · [traffic](docs/screenshot-traffic.png) · [the PDF](docs/screenshot-pdf.png) · [the appeal](docs/screenshot-appeal.png)

## What is in it

| | What | Detail |
| --- | --- | --- |
| 📜 | **Runs 54 rules** | 43 on the copy and the spec, 11 on real traffic logs. Every rule names the clause it enforces, quotes it and gives a fix. |
| 🧾 | **The clause, quoted** | Each finding carries the policy text word for word and a link to the section, from the WhatsApp Business Messaging Policy last updated 23 September 2026, the Messaging Guidelines, or Meta's template review docs. |
| 🧮 | **A score and a forecast** | The bot gets 0-100 and a grade; each template gets pass / warn / fail, a score and the category Meta's classifier will likely file it under. |
| 🔁 | **`wapc fix`** | Rewrites what is safe to rewrite (placeholders, categories, stop lines, opt-out and human-handoff flows, free-form broadcasts turned into template drafts) and lists what only you can fix. It never invents an opt-in record or a privacy policy. |
| 📥 | **Reads what you already have** | A bot description in JSON, Meta's own template JSON as it comes from WhatsApp Manager or `GET /<WABA_ID>/message_templates`, a Cloud API webhook log, a one-line-per-send log, or plain text. |
| 🌍 | **Seven languages** | English, Arabic, French, Spanish, Portuguese, German and Turkish: the copy rules look for their terms in all seven, and the report, the PDF and the web UI are translated. `en`, `ar`, `fr`, `es`, `pt`, `de`, `tr`. |
| ✉️ | **The appeal letter** | Built from your own findings, with the clause quoted for each item and Meta's appeal routes linked. |
| 🎯 | **`wapc bench`: accuracy you can check** | Runs the template forecast on your own export from `GET /<WABA_ID>/message_templates` with Meta's decision hidden, then prints how many of Meta's rejections it saw coming, the false alarms and the category hit rate, per rejection reason. Your templates, your number, re-runnable. [docs/BENCHMARK.md](docs/BENCHMARK.md) |
| 🩺 | **`wapc health`: the account alert feed** | Reads the webhooks Meta already sends you (`account_update`, `account_alerts`, template status, quality and category changes, messaging limit) and lists what is open now: a restriction and when it ends, a ban, a paused or red template, a category move that is coming. Exit code for cron. |
| 📝 | **`wapc quiz`: no spec needed** | 15 plain questions, in all seven languages of the tool, on the CLI or at `/quiz` in the web UI. The answers become a spec and the full rule set runs on it, so the result quotes the clause like any other report. |
| 🧾 | **Template sheets** | A CSV (comma, semicolon or tab) with `name`, `category`, `body` and optional `header`, `footer`, `buttons`, `examples` columns is read as a template set: the whole library in one run, from the sheet a team already keeps. |
| ⚖️ | **Local consent law** | For marketing to the EU, EEA and UK, Brazil or India, an opt-in with no record is flagged with the law's own words: GDPR Article 7(1), LGPD Art. 8 §2, DPDP Act section 6(10). |
| 🔀 | **`wapc diff`** | Fixed, new and still-open findings between two versions of a spec, a sheet or a log, for a pull request. The Action shows it in the job summary with `base-ref`. Each failing template also names the rejection code Meta would most likely give. |
| ✍️ | **The template editor** | `/editor` in the web UI: write a template and see it on a phone as you type, with WhatsApp's bold, italics and sample values filled in. Under the phone: the forecast, the category Meta will likely file it under, the likely rejection code, each finding with its fix, a safer rewrite, and the exact JSON for Meta's `POST /<WABA_ID>/message_templates`. |
| 🇮🇳 | **Hindi copy** | The copy rules also read Hindi: offers, scams, threats, card and Aadhaar requests, stop lines. The reports stay in the seven languages above. |
| 🎠 | **Carousel and limited-time offer templates** | Meta's media card carousels (2 to 10 cards, the same parts on every card, 160-character card bodies, 25-character buttons) and limited-time offers (16-character offer line, 600-character body, no footer) are read and checked, cards and offer text included in every copy rule. |
| 📡 | **Your own webhook receiver** | `wapc serve --webhook-log hooks.jsonl` answers Meta's subscription check, verifies each payload's `X-Hub-Signature-256` with your app secret, keeps the log on your disk, and shows account health and the traffic rules at `/dashboard`. The secrets are read from the environment only. |
| 🔕 | **The suppression list** | `wapc optouts hooks.jsonl -o suppress.csv` lists every number that asked to stop: a STOP reply in any of the eight languages, WhatsApp's own marketing switch (the `user_preferences` webhook) and Meta's error 131050. A later START or `resume` takes the number off. The dashboard has the same CSV to download. |
| 🔔 | **Alerts and metrics** | With `WAPC_ALERT_URL` set, the receiver posts a restriction, a ban, a paused or red template or a lower limit to Slack or Discord the moment Meta sends it. The alert names the template, never a customer. `/metrics` gives Prometheus counts for Grafana. |
| 📈 | **A quality model** | From a traffic log: which way the account is moving, quality, limit and drivers — labelled everywhere as a model, not a Meta verdict. |
| 🖥️ | **Four outputs** | Text for a terminal, JSON, Markdown for a PR comment, SARIF for GitHub code scanning, plus a standalone HTML report and a PDF. |
| 🧪 | **390 tests** | Rules, engine, PDF, traffic, i18n, the web UI and a test that fails when the README and the code disagree about a rule count. |

The rule catalogue, generated from the rules with a test that fails when a section loses one: [docs/rule-catalogue.md](docs/rule-catalogue.md).

## Measured numbers

Every number below was measured on this tree, on the machine named under the table.

| What | Number | How it was measured |
| --- | --- | --- |
| Test suite | **390 tests, 10.0 s** | `python3 -m unittest discover -s tests`, the runner's own timing |
| Check the sample bot | **73 ms** (median of 5) | `python3 -m wapc check samples/nile-home-bot.json`, wall clock, cold interpreter |
| Scan a webhook log | **55 ms** (median of 5) | `python3 -m wapc scan samples/webhook-log.jsonl` |
| PDF report | **105 ms**, 117,090 bytes | `--pdf`, wall clock; nine pages with the embedded font subset |
| Rules | **54** — 43 copy rules and 11 traffic rules | counted from `wapc/rules.py` and `wapc/traffic_rules.py` by the test suite |
| Languages | **7** | `wapc/i18n.py`; the appeal letter speaks the same seven |
| Code | **12,830 lines** of Python in `wapc/`, 3,574 lines of tests | `wc -l` over each |
| Runtime dependencies | **0** | `pyproject.toml` has an empty `dependencies` list; there is no `pip install` step |

Machine: four vCPUs on an Intel Xeon at 2.30 GHz, 15 GB RAM, Linux 6.18, Python 3.10.20.

## How it works

The diagram below is generated from the module tree by `docs/gen_architecture.py`: the nodes are the files in this repository and the arrows are the imports that actually exist between them. The same graph, with a line count per module, is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```mermaid
flowchart TD
  subgraph wapc["wapc"]
    wapc___init___py["__init__.py"]
    wapc___main___py["__main__.py"]
    wapc_appeal_py["appeal.py"]
    wapc_bench_py["bench.py"]
    wapc_catalogue_py["catalogue.py"]
    wapc_cli_py["cli.py"]
    wapc_diff_py["diff.py"]
    wapc_editor_py["editor.py"]
    wapc_engine_py["engine.py"]
    wapc_fixer_py["fixer.py"]
    wapc_health_py["health.py"]
    wapc_i18n_py["i18n.py"]
    wapc_lexicons_py["lexicons.py"]
    wapc_model_py["model.py"]
    wapc_optouts_py["optouts.py"]
    wapc_pdf_py["pdf.py"]
    wapc_policy_py["policy.py"]
    wapc_quiz_py["quiz.py"]
    wapc_receiver_py["receiver.py"]
    wapc_report_py["report.py"]
    wapc_risk_py["risk.py"]
    wapc_rules_py["rules.py"]
    wapc_server_py["server.py"]
    wapc_templates_py["templates.py"]
    wapc_traffic_py["traffic.py"]
    wapc_traffic_rules_py["traffic_rules.py"]
    wapc_verticals_py["verticals.py"]
    wapc_webui_py["webui.py"]
  end
  wapc___main___py --> wapc_cli_py
  wapc_appeal_py --> wapc___init___py
  wapc_appeal_py --> wapc_engine_py
  wapc_appeal_py --> wapc_i18n_py
  wapc_appeal_py --> wapc_pdf_py
  wapc_appeal_py --> wapc_policy_py
  wapc_appeal_py --> wapc_report_py
  wapc_bench_py --> wapc___init___py
  wapc_bench_py --> wapc_engine_py
  wapc_bench_py --> wapc_model_py
  wapc_bench_py --> wapc_templates_py
  wapc_catalogue_py --> wapc___init___py
  wapc_catalogue_py --> wapc_policy_py
  wapc_catalogue_py --> wapc_report_py
  wapc_catalogue_py --> wapc_rules_py
  wapc_catalogue_py --> wapc_traffic_rules_py
  wapc_cli_py --> wapc___init___py
  wapc_cli_py --> wapc_appeal_py
  wapc_cli_py --> wapc_bench_py
  wapc_cli_py --> wapc_diff_py
  wapc_cli_py --> wapc_engine_py
  wapc_cli_py --> wapc_fixer_py
  wapc_cli_py --> wapc_health_py
  wapc_cli_py --> wapc_model_py
  wapc_cli_py --> wapc_optouts_py
  wapc_cli_py --> wapc_pdf_py
  wapc_cli_py --> wapc_policy_py
  wapc_cli_py --> wapc_quiz_py
  wapc_cli_py --> wapc_receiver_py
  wapc_cli_py --> wapc_report_py
  wapc_cli_py --> wapc_rules_py
  wapc_cli_py --> wapc_server_py
  wapc_cli_py --> wapc_traffic_py
  wapc_cli_py --> wapc_traffic_rules_py
  wapc_diff_py --> wapc___init___py
  wapc_diff_py --> wapc_cli_py
  wapc_diff_py --> wapc_engine_py
  wapc_diff_py --> wapc_model_py
  wapc_diff_py --> wapc_traffic_py
  wapc_editor_py --> wapc___init___py
  wapc_editor_py --> wapc_engine_py
  wapc_editor_py --> wapc_fixer_py
  wapc_editor_py --> wapc_i18n_py
  wapc_editor_py --> wapc_model_py
  wapc_editor_py --> wapc_report_py
  wapc_engine_py --> wapc___init___py
  wapc_engine_py --> wapc_model_py
  wapc_engine_py --> wapc_policy_py
  wapc_engine_py --> wapc_risk_py
  wapc_engine_py --> wapc_rules_py
  wapc_engine_py --> wapc_templates_py
  wapc_engine_py --> wapc_traffic_py
  wapc_engine_py --> wapc_traffic_rules_py
  wapc_fixer_py --> wapc___init___py
  wapc_fixer_py --> wapc_engine_py
  wapc_fixer_py --> wapc_model_py
  wapc_fixer_py --> wapc_rules_py
  wapc_fixer_py --> wapc_templates_py
  wapc_lexicons_py --> wapc_rules_py
  wapc_optouts_py --> wapc___init___py
  wapc_optouts_py --> wapc_traffic_py
  wapc_pdf_py --> wapc___init___py
  wapc_pdf_py --> wapc_i18n_py
  wapc_pdf_py --> wapc_policy_py
  wapc_pdf_py --> wapc_report_py
  wapc_receiver_py --> wapc___init___py
  wapc_receiver_py --> wapc_engine_py
  wapc_receiver_py --> wapc_health_py
  wapc_receiver_py --> wapc_optouts_py
  wapc_receiver_py --> wapc_report_py
  wapc_receiver_py --> wapc_traffic_py
  wapc_report_py --> wapc___init___py
  wapc_report_py --> wapc_engine_py
  wapc_report_py --> wapc_i18n_py
  wapc_report_py --> wapc_policy_py
  wapc_report_py --> wapc_rules_py
  wapc_rules_py --> wapc___init___py
  wapc_rules_py --> wapc_lexicons_py
  wapc_rules_py --> wapc_model_py
  wapc_rules_py --> wapc_policy_py
  wapc_rules_py --> wapc_templates_py
  wapc_rules_py --> wapc_verticals_py
  wapc_server_py --> wapc___init___py
  wapc_server_py --> wapc_appeal_py
  wapc_server_py --> wapc_bench_py
  wapc_server_py --> wapc_editor_py
  wapc_server_py --> wapc_engine_py
  wapc_server_py --> wapc_fixer_py
  wapc_server_py --> wapc_health_py
  wapc_server_py --> wapc_i18n_py
  wapc_server_py --> wapc_model_py
  wapc_server_py --> wapc_pdf_py
  wapc_server_py --> wapc_policy_py
  wapc_server_py --> wapc_quiz_py
  wapc_server_py --> wapc_receiver_py
  wapc_server_py --> wapc_report_py
  wapc_server_py --> wapc_rules_py
  wapc_server_py --> wapc_traffic_py
  wapc_server_py --> wapc_webui_py
  wapc_templates_py --> wapc_model_py
  wapc_templates_py --> wapc_rules_py
  wapc_traffic_rules_py --> wapc_model_py
  wapc_traffic_rules_py --> wapc_rules_py
  wapc_traffic_rules_py --> wapc_traffic_py
  wapc_webui_py --> wapc___init___py
  wapc_webui_py --> wapc_i18n_py
  wapc_webui_py --> wapc_policy_py
  wapc_webui_py --> wapc_report_py
```

## Architecture

One package, standard library only, no service to run.

```
wapc/
├── cli.py          check, scan, fix, serve, appeal, bench, health, quiz, diff, optouts, rules
├── model.py        one shape for a bot spec, Meta's template JSON, logs and plain text
├── engine.py       runs the rules and builds the result
├── rules.py        43 copy and spec rules, each with its clause and its fix
├── traffic_rules.py 11 rules over real send and webhook logs
├── policy.py       the clause text and links, in one place
├── fixer.py        what can be rewritten safely, and what cannot
├── risk.py         the score, the grade and the quality model
├── report.py       text, JSON, Markdown, SARIF and HTML
├── pdf.py          the PDF writer, with a font subset, shaping and RTL
├── appeal.py       the letter, in seven languages
├── bench.py        the forecast measured against Meta's own decisions
├── health.py       account and template alerts from Meta's webhooks
├── quiz.py         the questionnaire, turned into a spec
├── diff.py         what changed between two runs
├── editor.py       the template editor and its phone preview
├── receiver.py     your own webhook endpoint and its dashboard
├── optouts.py      the suppression list from STOP replies, WhatsApp's own setting and error 131050
├── i18n.py         the seven languages, one dictionary each
├── server.py       the local web UI
└── catalogue.py    the rule catalogue, generated from the rules
```

Three rules hold it together:

1. **Every finding points at a clause.** A rule that cannot quote the policy text it enforces does not ship; the catalogue test fails when a policy section loses its rule.
2. **Nothing is uploaded.** The tool reads local files and writes local files. The web UI does the work in the browser, and says so on the page.
3. **The tool says what it cannot see.** It has no access to your account, quality rating or template history, and every report says that instead of implying a verdict it cannot give.

## What this is not

- **Not a Meta decision.** A pass here is not an approval, and a finding here is not a rejection. Only Meta approves templates and only Meta restricts numbers.
- **Not legal advice.** It is a careful reading of published policy, with the clause quoted so you can check it yourself.
- **Not a scanner of your account.** It never calls Meta and holds no API token. It reads the files you give it and, only if you turn the receiver on, the webhooks Meta sends to your own server.
- **Not a guarantee about the 24-hour window.** Without send types in a log, the window is not computed, and the output says so rather than guessing.
- **Not a translator of the policy.** The clause is quoted in its official English wording in every language; only the tool's own words are translated.
- **Not a replacement for reading the policy.** It covers every section it has a rule for, and the catalogue shows exactly which sections those are.

## Roadmap

Nothing below is claimed as done.

- [ ] Read Meta's template list directly with a token you supply, read-only, so the forecast uses your real approval history
- [ ] A rule editor: add a rule with its clause and a test, without touching the engine
- [ ] A GitHub Action that comments the findings on the pull request that changed the copy
- [ ] More Arabic dialects in the copy rules, with the same evidence standard

A longer guide — quickstart, a worked example, the FAQ and troubleshooting — is in [docs/GUIDE.md](docs/GUIDE.md).

## Contributing

```bash
python3 -m unittest discover -s tests -v   # 390 tests, about 11 seconds
python3 scripts/gen_catalogue.py           # rewrites docs/rule-catalogue.md
```

A new rule needs the clause it enforces, the quote, a fix and a test. If you change a number this README states, re-measure it in the same pull request; `tests/test_docs.py` will tell you when the README and the code disagree. The full rules are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Community

- **Issues:** <https://github.com/Saferico/whatsapp-policy-checker/issues> is the only channel. There is no Discord, no chat room and no mailing list.
- **Security:** open an issue that describes the impact without a working exploit, and a private channel will be arranged.

## License

MIT. See [LICENSE](LICENSE).

---

Built for our own WhatsApp automation at [Talkixa](https://talkixa.com). It is a standalone tool: Talkixa does not run these checks for you.
