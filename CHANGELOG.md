# Changelog


Every version below is on `main`, with the tests that cover it.

**Version note (22 December 2026):** `pyproject.toml` declares `1.1.1`, which covers the 1.1 and 1.1.1 entries below. The last tag cut is `v1.0.0`, and the README badge points at it until a new tag is cut.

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
