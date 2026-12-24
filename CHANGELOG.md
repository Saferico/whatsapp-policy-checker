# Changelog


Every version below is on `main`, with the tests that cover it.

**Version note (24 December 2026):** `pyproject.toml` declares `1.6.0`, which covers the 1.1 to 1.6.0 entries below. The last tag cut is `v1.0.0`, and the README badge points at it until a new tag is cut.

## 1.6.0

- The suppression list: `wapc optouts LOG` lists every number that asked to stop, from three sources a webhook log
  already holds: a STOP reply, WhatsApp's own marketing switch (Meta's `user_preferences` webhook, category
  `marketing_messages`) and Meta's error 131050 on a refused marketing send. A STOP reply stops everything; the
  other two stop marketing only. A later START or `resume` takes the number off. CSV by default, `--json` with the
  history, `--history` to keep the ones taken back, `-o FILE` to write it. `/dashboard` links the same CSV at
  `/dashboard/optouts.csv`, behind the same access check.
- STOP and START are now read in French, Spanish, Portuguese, German, Turkish and Hindi too (BAJA, Parar, abmelden,
  DUR, बंद करो and the like), with a courtesy word allowed after them and a negation refused, so the traffic rules
  and the suppression list cover the same eight languages as the copy rules.
- Alerts: with `WAPC_ALERT_URL` (https only) the receiver posts each new critical or high account event (a
  restriction, a ban, a paused, disabled or red template, a lower messaging limit) as `{"text", "content"}`, the
  body Slack and Discord incoming webhooks take. It is sent after the payload is stored, on its own thread, at most
  five per payload; the message names the template or the restriction and never a customer, and a failing URL never
  breaks the receiver.
- `/metrics` in Prometheus text format: payloads stored, refused for a bad signature, not JSON or dropped because
  the log is full; alerts sent and failed; the log size; and open account alerts by severity. Same access check as
  the dashboard.

## 1.5.0

- Carousel templates: Meta's `CAROUSEL` component is read, cards and all. New rule `template_carousel` checks 2 to
  10 cards, the marketing category, the same components and the same buttons on every card, an image or video
  header with a sample file, 160-character card bodies, at most two quick reply, URL or phone buttons with
  25-character labels, 20-character phone numbers, and a URL variable at the end. Card bodies go through every copy
  rule, so a scam line in a card is found.
- Limited-time offer templates: the `LIMITED_TIME_OFFER` component is read. New rule `template_offer` checks the
  marketing category, no footer, an image or video header if any, a 16-character offer line, a 600-character body,
  a 15-character offer code sample and 25-character URL labels. The stop hint for an offer points at the body,
  since an offer takes no footer or quick reply. 54 rules now: 43 on the copy and the spec, 11 on traffic.
- A media header (image, video, document) with no `example.header_handle` is flagged, and a location header in an
  authentication template.
- The webhook receiver: `wapc serve --webhook-log FILE` answers Meta's subscription check with
  `WAPC_VERIFY_TOKEN`, refuses any payload whose `X-Hub-Signature-256` does not match `WAPC_APP_SECRET`, appends
  the rest to FILE (capped by `WAPC_WEBHOOK_MAX_MB`, 100 by default), and serves `/dashboard` with account health
  and the traffic rules, open to the machine itself or with `WAPC_DASHBOARD_TOKEN`. Off unless asked for.

## 1.4.0

- The template editor at `/editor`: a phone preview that renders WhatsApp's markup and the sample values as you
  type, and under it the forecast, the likely category and rejection code, each finding with its fix (in the page's
  language), a safer rewrite with one click to use it, and the JSON body for Meta's
  `POST /<WABA_ID>/message_templates`. `POST /api/editor` serves the same answer.
- Hindi in the copy rules: offers, scams, threats, card, Aadhaar and PAN requests (the last four digits stay
  allowed), and stop lines. Reports stay in the seven languages.
- A log of account events pasted into the web checker shows the account-health reading instead of an error.
- `wapc fix` on a template sheet writes the sheet back as CSV.
- A template file or the editor no longer gets the bot-wide "nothing handles an opt-out" finding, because it
  holds no flows to judge; the per-template stop-line rule still applies.
- `wapc fix` leaves Meta's own authentication text ("{{1}} is your verification code") as it is.
- `python3 -m wapc.cli` runs again: the entry point had moved above the functions it calls.

## 1.3.0

- New rule `threatening_content`: copy that threatens legal action or public shaming, in all seven languages.
  Meta's template review names both as reasons to reject.
- New rule `consent_proof`: marketing to the EU, EEA and UK, Brazil or India with an opt-in and no record of it,
  quoting GDPR Article 7(1), LGPD Art. 8 § 2 and the DPDP Act section 6(10). `opt_in.record` in the spec says
  where the proof is kept. 52 rules now: 41 on the copy and the spec, 11 on traffic.
- Partial identifiers: asking for the last four digits of a card or an ID is no longer flagged, as Meta's review
  page allows it.
- Each template the forecast fails names the rejection code Meta would most likely give (`INVALID_FORMAT`, `SCAM`,
  `ABUSIVE_CONTENT`, `INCORRECT_CATEGORY`), and `wapc bench` scores that code against Meta's own.
- Template sheets: a CSV, semicolon or tab file with one template per row is read as a template set, by `check`,
  the web UI and `bench`.
- `wapc diff`: fixed, new and still-open findings between two versions; `--fail-on` for CI, and a `base-ref` input
  on the Action that puts the diff in the job summary.
- The questionnaire is in all seven languages, on the CLI and at `/quiz`.
- Authentication templates: Meta's own "{{1}} is your verification code" text is no longer called a dangling
  parameter. Arabic "ابعت STOP" style lines count as a stop instruction.
- A send-log CSV is told from a template sheet by whole column names ("buttons" no longer reads as "ts" and "to").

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
- `wapc quiz` and `/quiz` in the web UI: 15 plain questions in English or Arabic for an owner with no spec. The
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
