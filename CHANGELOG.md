# Changelog


Every version below is on `main`, with the tests that cover it.

**Version note (22 December 2026):** `pyproject.toml` declares `1.2.0`, which covers the 1.1, 1.1.1 and 1.2.0 entries below. The last tag cut is `v1.0.0`, and the README badge points at it until a new tag is cut.

## 1.2.0

- `wapc bench`: measures the template forecast against Meta's own decisions on your own export from
  `GET /<WABA_ID>/message_templates`, with the decision hidden from the forecast. Prints recall, precision,
  accuracy, balanced accuracy, category hit rate, a table by Meta's rejection reason, and the misses to read first.
  Reads `message_template_status_update` and `template_category_update` webhooks with `--events`, gates CI with
  `--min-recall`, and is on the server as `POST /api/bench`. Guide: `docs/BENCHMARK.md`.
- `wapc health`: reads the account webhooks Meta already sends (`account_update`, `account_alerts`,
  `account_review_update`, template status, quality and category updates, `phone_number_quality_update`) and lists
  what is open now: restrictions with their end date, bans and reinstatements, violations, paused, disabled or red
  templates, announced category moves, a lower messaging limit, and Meta's alerts. Exits 1 on an open critical
  alert for cron. `POST /api/health` takes the log as is.
- `wapc quiz` and `/quiz` in the web UI: 14 plain questions in English or Arabic for an owner with no spec. The
  answers become a spec and the full rule set runs on it; `--save-spec` keeps the spec. `GET/POST /api/quiz`.
- Forecast recalibrated to Meta's behaviour: a utility template that sells is forecast as `warn` with a likely move
  to marketing, not as a rejection, because Meta re-files such templates and keeps them approved. Only findings
  that Meta's review acts on predict `fail`.
- Authentication templates that do not send a one-time passcode are flagged.
- Scam copy: held-parcel and customs-fee messages and account-lock threats, in English and Arabic.
- `wapc scan` on a log that holds only account events says to use `wapc health`.

## 1.1.1

- PDF report: wrapping no longer re-measures the whole line for every word, and the report
  prints the first 150 findings with a count of the rest, so a large paste renders in under
  two seconds instead of 25 and the file stays small.
- Appeal letter: while the check still shows critical or high findings, the section is "What
  we are fixing now" instead of "What we changed", so the letter no longer tells Meta that open
  problems were fixed. Findings are grouped by rule with a count, the Arabic letter is in
  Modern Standard Arabic, and the letter names findings instead of addressing fixes to the
  owner.
- Quality model: error 131049 (Meta's marketing frequency cap) moves the model to yellow, not
  red, and a webhook-only log uses its message count for the reply rate.
- Template format: button labels with emoji, placeholders or markup are flagged.
- docs/COMPARISON.md compares the template checkers and ban-risk quiz from their own pages.

## 1.1

- Appeal letter in all seven languages, not only English and Arabic.
- Arabic PDF lines keep digit runs in reading order.
- The quality model reads the reply rate when the log carries inbound messages.
- A workflow runs the published action against the sample spec and a traffic log.

## 1.0

- Rule coverage: 50 rules, 39 on copy and spec, 11 on traffic logs, with every section of the
  policy behind at least one rule. `docs/rule-catalogue.md` is generated from them and a test
  fails when it goes stale or a section loses its rule.
- Seven languages end to end: English, Arabic, French, Spanish, Portuguese, German, Turkish.
  Copy checks look for their terms in all seven; reports, PDFs and the wizard are translated.
- PDF report written by the tool itself, standard library only, with an embedded font, Arabic
  shaping and right-to-left layout.
- Guided web UI: paste or upload, read the findings, download the PDF, run the fixer, or fill
  four fields for the appeal letter.
- Quality rating and messaging-limit model from a traffic log, labelled a model everywhere.
- `action.yml` gains `pdf` and `lang`; CI builds an Arabic PDF, an appeal letter and the rule
  catalogue on every push.

## 0.3

- Traffic scanning: `wapc scan` reads a Cloud API webhook log or a send log and checks what was
  actually sent, with Meta's error codes as evidence.
- Simulated samples: reserved +1 202 555 01xx numbers and `.example` domains only.

## 0.2

- Meta template JSON input, template review forecast, SARIF output, Dockerfile, GitHub Action,
  `--fail-on` and `--fail-under`.

## 0.1

- First release: 21 rules against the WhatsApp Business Messaging Policy, the clause quoted for
  every finding, a fix for each, a local web UI and a test suite.
