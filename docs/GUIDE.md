# Using wa-policy-check

Quickstart, a worked example on the sample bot, the questions that come up, and what to do when something looks wrong.

- [Quickstart](#quickstart)
- [A worked example: one finding, one fix](#a-worked-example-one-finding-one-fix)
- [FAQ](#faq)
- [Troubleshooting](#troubleshooting)

## Quickstart

```bash
git clone https://github.com/Saferico/whatsapp-policy-checker.git && cd whatsapp-policy-checker
python3 -m wapc check samples/nile-home-bot.json
```

Python 3.10 or newer, nothing to install. The output is the score, the severity counts, the template review forecast, and every finding with the clause it breaks.

The web UI, which does the same work in the browser:

```bash
python3 -m wapc serve        # http://127.0.0.1:8000
```

Four inputs are understood: a JSON bot description, Meta's template JSON (one template, a list, or the `{"data": [...]}` page), a Cloud API webhook log or a one-line-per-send log, and plain text.

```bash
python3 -m wapc check samples/meta-templates.json     # Meta's own template shape
python3 -m wapc scan samples/webhook-log.jsonl        # what actually went out
python3 -m wapc check samples/nile-home-bot.json --pdf report.pdf --lang ar
```

Exit codes: `0` clean, `1` a critical finding. That is what CI gates on.

## A worked example: one finding, one fix

Take the first finding the sample bot produces.

```
[1] CRITICAL  Free-form message sent on a trigger the customer did not start
    where:  flow "Black Friday blast" (broadcast)
    found:  الرد على الرسالة دي عشان تحجز العرض قبل ما يخلص.
    policy: 2. WhatsApp Business Platform Specific Terms
    link:   https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms
    fix:    A flow that starts on a schedule, an API call or a broadcast is outside the
            24-hour window, so every send in it must be an approved template.
```

What each line gives you:

- **where** is the flow and the trigger in your own spec, so you can open the file and find it.
- **found** is the copy itself, in whatever language it was written. Arabic is matched across spellings (إلغاء, الغاء, إِلْغَاء).
- **policy** and **link** are the clause, quoted, and the section it comes from. You can check the reading yourself in one click.
- **fix** is written as instructions, not a diagnosis: convert the step to a template, or move it after a step that waits for the customer's reply.

Then let the tool do what it can:

```bash
python3 -m wapc fix samples/nile-home-bot.json -o /tmp/fixed.json
python3 -m wapc check /tmp/fixed.json
```

`wapc fix` rewrites what is safe to rewrite: placeholders, categories, stop lines, opt-out and human-handoff flows, and free-form broadcasts turned into template drafts. It lists what only you can fix, and it never invents an opt-in record or a privacy policy. Re-checking the fixed file shows the score move; what did not move is the list of things a person has to decide.

## Three more commands

**No spec yet:** `python3 -m wapc quiz` asks 15 plain questions (add `--lang ar`, `fr`, `es`, `pt`, `de` or `tr` for another language) and runs the full rule
set on the answers. `--answers answers.json` skips the questions, `--save-spec spec.json` keeps the spec it built so
you can edit it and use `wapc check` from then on. The web UI has the same questions at `/quiz`.

**Your account, as Meta sees it:** save what your webhook receives and run `python3 -m wapc health webhooks.jsonl`.
It lists what is open now, worst first: a restriction and when it ends, a ban, a paused, disabled or red template, a
category move Meta has announced, a lower messaging limit, an alert such as a lost profile picture. Subscribe the
webhook to `account_update`, `account_alerts`, `message_template_status_update`, `message_template_quality_update`,
`template_category_update` and `phone_number_quality_update`. It exits 1 when something critical is open
(`--fail-on high` to be stricter), so a cron job can mail you.

**A sheet of templates:** `python3 -m wapc check templates.csv` reads one template per row. Columns: `name`,
`category`, `body`, and if you have them `language`, `header`, `footer`, `buttons` and `examples`. Separate buttons
and examples with `|`; write a link button as `Track order=https://...`, a phone button as `Call us=+1...`, and a
copy-code button as `Copy code`. Commas, semicolons and tabs all work, so a sheet saved from Excel or Google Sheets
reads as it is. See `samples/templates.csv`.

**What a change did:** `python3 -m wapc diff before.json after.json` lists what the change fixed, what it added
and what is still open. Either side can also be a sheet, a log, or a result saved with `check --json`. Add
`--fail-on high` to fail a pull request that adds a high finding, or set `base-ref` on the Action (with
`fetch-depth: 0` on the checkout) to get the same list in the job summary.

**Writing a new template:** open `/editor` on the local server (`python3 -m wapc serve`). Type the template and
watch it on the phone; the panel under it updates as you type. When it says pass, press "Copy Meta JSON" and send
that body to `POST /<WABA_ID>/message_templates` yourself.

**Fixing a sheet:** `python3 -m wapc fix templates.csv > fixed.csv` writes the sheet back with what can be fixed
safely, and lists on the terminal what only you can change.

**Watching the account live:** run the server where Meta can reach it, with your app secret and a verify token
of your choosing in the environment:

```bash
export WAPC_APP_SECRET=...        # App settings > Basic > App secret
export WAPC_VERIFY_TOKEN=...      # any string; type the same one in Meta's webhook settings
export WAPC_DASHBOARD_TOKEN=...   # needed to open /dashboard from another machine
python3 -m wapc serve --host 0.0.0.0 --webhook-log hooks.jsonl
```

Set the callback URL in your Meta app to `https://<your host>/webhook` (behind HTTPS, as Meta requires) and
subscribe to `messages`, `account_update`, `account_alerts` and the template fields. Payloads with a wrong
signature are refused. Open `/dashboard?token=...` to see account health and the traffic rules on what came in;
the same file works with `wapc health` and `wapc scan`. The log holds your customers' numbers and messages, so keep
it where you keep other customer data.

To hear about trouble the moment Meta reports it, add `export WAPC_ALERT_URL=https://hooks.slack.com/services/...`
(or a Discord webhook URL) before starting the server. A restriction, a ban, a paused or red template or a lower
limit is posted there, with the template name and the action to take, never a customer's number. For Grafana or
any Prometheus scraper, point it at `/metrics?token=...`.

**Who must not get the next campaign:** `python3 -m wapc optouts hooks.jsonl -o suppress.csv` writes every number
that replied STOP, turned off your marketing in WhatsApp, or made Meta refuse a marketing send with error 131050.
The `scope` column says `all` for a STOP reply and `marketing` for the other two; load the file into your sender
before each send. The dashboard has the same file to download.

**How right is the forecast:** `python3 -m wapc bench templates.json` on your own export. See
[BENCHMARK.md](BENCHMARK.md).

## FAQ

**Does it talk to Meta?**
No. No API access, no token, no account data. It reads the files you give it and writes files next to them.

**Is a pass here an approval?**
No. Only Meta approves templates and only Meta restricts numbers. This is a reading of the published policy, with the clause quoted so you can check it.

**Why is the quoted clause in English when the report is in Arabic?**
Because that is the text you have to answer to. The tool's own words are translated into all seven languages; the policy text is quoted as published.

**What are the 54 rules?**
43 on the copy and the spec, 11 on real traffic logs. [rule-catalogue.md](rule-catalogue.md) lists every one by policy section with its quote and link, and a test fails when a section loses its rule.

**What does the 0-100 score mean?**
It is a summary of the findings, weighted by severity, so you can track progress between runs. It is not a Meta rating and it does not predict a ban.

**Can it tell me whether my number will be restricted?**
No. It can show the behaviours that lead there in a traffic log — messages after an opt-out, sends outside the 24-hour window, Meta's own error codes — and it labels the quality model as a model, not a verdict.

**Does the PDF work without a network?**
Yes. The PDF writer, the font subset, Arabic shaping and the right-to-left layout are the standard library. Nothing is fetched.

**Will it read my customers' phone numbers?**
It reads whatever is in the file you give it, and it writes numbers into findings only as they appear in your log. Redact the logs before sharing a finding with anyone.

## Troubleshooting

**`No module named wapc`.**
Run the commands from the repository root, or `pip install .` to get the `wa-policy-check` command.

**The web UI shows nothing after "Check it".**
The work happens in the browser. A Content-Security-Policy extension or a strict corporate browser profile can block the inline script; try a private window, or use the CLI, which does the same work.

**"no send types in this log, so the window is not computed".**
The log has no send-type field, so the 24-hour window cannot be computed. That sentence is deliberate: the tool will not guess. Include the field, or use a webhook log that carries it.

**A finding looks wrong.**
Open the clause from the link in the finding and read it. If the reading is wrong, that is a bug worth an issue: include the input, or a shape that reproduces it, with the numbers redacted.

**Arabic text in the PDF comes out disconnected.**
The writer shapes and reorders Arabic itself. If a specific line looks wrong, open an issue with the string and the language; the test suite covers shaping, so a case it misses is a real gap.

**The catalogue test fails after adding a rule.**
Run `python3 scripts/gen_catalogue.py` and commit the regenerated `docs/rule-catalogue.md`. The test fails when the catalogue and the rules disagree, which is the point.
