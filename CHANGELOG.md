# Changelog


Every version below is on `main`, with the tests that cover it.

**Version note (21 December 2026):** the top entry below is on `main`, but `pyproject.toml` still declares `1.0.0` and the tag cut today is `v1.0.0`. The version bump to 1.1 is pending; until it lands, the badge in the README points at the `v1.0.0` tag.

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
