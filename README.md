# wa-policy-check

Paste your WhatsApp bot. Get the policy clause it breaks, the rewrite, and a fixed copy.

A free, self-hosted checker for anyone running a WhatsApp bot on the Cloud API or the
WhatsApp Business App. You describe your flows, templates and message copy in one JSON file,
paste your templates exactly as Meta's API returns them, or point it at the logs your bot
already produces and let it read what actually went out. The tool reads them against
Meta's published WhatsApp Business Messaging Policy and Meta's template review rules, flags
what could get a template rejected or the number restricted or banned, quotes the exact
clause, gives you a concrete fix for each finding, and can write the fixed spec for you.

No account access, no API key, no sign-up, no dependencies, nothing leaves the machine it
runs on. Reports in English or Arabic.

![Report for the sample bot](docs/screenshot-report.png)

## What 1.0 adds

- **A PDF report** you can keep or send: `wapc check bot.json --pdf report.pdf`. The tool writes
  the PDF itself, standard library only, with an embedded font, so it opens the same everywhere
  and stays searchable. Arabic is shaped and laid out right to left.
  ![PDF report](docs/screenshot-pdf.png)
- **Seven languages**, the ones Talkixa sells in: English, Arabic, French, Spanish, Portuguese,
  German and Turkish. The copy rules look for their terms in all seven, and the report, the PDF
  and the web UI are translated.
- **A guided web UI**: paste or upload, read the findings, then take something away (PDF, JSON,
  the corrected spec, the appeal letter). `python3 -m wapc serve`, or add `?demo=1` to the URL to
  see it work on the sample.
  ![The wizard](docs/screenshot-wizard.png)
  ![The wizard in Arabic](docs/screenshot-wizard-ar.png)
- **An appeal letter** for a number that is already restricted, built from your own findings:
  `wapc appeal bot.json --number +1... --waba-id ... --email ... --pdf letter.pdf`. In all seven
  languages, with the clause quoted for each item and Meta's own appeal routes linked.
- **A quality and messaging-limit model**: from a traffic log it says which way the account is
  moving (quality, limit, drivers), labelled everywhere as a model, not a Meta verdict.
- **A rule catalogue** covering every section of the policy:
  [docs/rule-catalogue.md](docs/rule-catalogue.md), generated from the rules, with a test that
  fails when a section loses its rule.

## What it does

- Reads a bot description: flows, triggers, audiences, opt-in records, templates (header,
  body, footer, buttons, samples, approval status), data collection fields, and raw copy.
- Reads Meta's own template JSON as it comes from WhatsApp Manager or
  `GET /<WABA_ID>/message_templates`: one template, a list, or the `{"data": [...]}` page.
- Reads real traffic: a Cloud API webhook log, or a one-line-per-send log, and checks what
  was actually sent. That is where the 24-hour window, ignored opt-outs and Meta's own error
  codes show up as facts instead of guesses.
- Runs 50 rules: 39 on the copy and the spec, 11 on real traffic logs. Every rule names the
  clause it enforces (the WhatsApp Business Messaging Policy last updated 23 September 2026,
  the WhatsApp Messaging Guidelines, or Meta's template review docs), quotes it, and gives a
  fix. [docs/rule-catalogue.md](docs/rule-catalogue.md) lists all 50 by policy section, with
  the quote and the link, and shows which section each one covers.
- Forecasts each template's review: pass, warn or fail, a 0-100 score, and the category
  Meta's classifier will likely file it under.
- Gives the whole bot a 0-100 score and a grade, so you can track progress between runs.
- `wapc fix` rewrites what is safe to rewrite (placeholders, categories, stop lines,
  opt-out and human-handoff flows, free-form broadcasts turned into template drafts) and
  lists what only you can fix. It never invents an opt-in record or a privacy policy.
- For every finding: severity, where it is, the offending line, the clause quoted word for
  word with a link to it, and the fix. Where wording matters, the fix is text you can paste.
- Outputs text for a terminal, JSON, Markdown for PR comments, SARIF for GitHub code
  scanning, or a standalone HTML report in English or Arabic.
- Arabic copy is matched across spellings (إلغاء, الغاء, إِلْغَاء), with Egyptian keywords for
  the high-signal categories.

## Free, and compared with the paid tools

Checked on 20 December 2026 from each tool's public page. Prices and features change.

| | This tool | Apify WhatsApp Template Validator | RichAutomate template checker | Wati / Whautomate ban checkers |
| --- | --- | --- | --- | --- |
| Price | Free, MIT | $0.05 per template, $0.15 per AI fix | Free preview; full report sent after you give a phone number or email | Free |
| What it reads | Whole bot: flows, templates, copy, data fields, profile | Templates | One template | Your answers to 3 to 7 questions |
| Template structure and limits | Yes | Yes | Yes | No |
| Category forecast | Yes | Yes | Downgrade risk only | No |
| Opt-in, opt-out, 24-hour window, escalation | Yes, per flow | No | Opt-in wording only | As questions |
| Prohibited and regulated verticals, country lists | Yes | Industries | No | One question |
| Clause quoted with a link, per finding | Yes | No | No | No |
| Fixed copy | Yes, free, deterministic | AI, paid | In the gated report | No |
| Arabic | Matching and report | Not stated | No | No |
| Runs offline, nothing uploaded | Yes | No | No | No |
| CI, API, SARIF | Yes | API | No | No |

The paid validators claim an agreement rate with Meta's decisions; this tool makes no such
claim. It tells you which rule a line breaks and why, and you decide.

![One finding in full](docs/screenshot-finding.png)

## Quickstart

One command, no install:

```bash
git clone https://github.com/Saferico/whatsapp-policy-checker.git
cd whatsapp-policy-checker
./run.sh
```

That starts the local web UI at <http://127.0.0.1:8000> with the sample bot already loaded.

Or from the terminal:

```bash
python3 -m wapc check samples/nile-home-bot.json          # human-readable report
python3 -m wapc check samples/nile-home-bot.json --json   # for CI
python3 -m wapc check samples/nile-home-bot.json --html report.html
python3 -m wapc check my-copy.txt                         # plain message text, copy rules only
python3 -m wapc check bot.json --fail-on critical         # exit 1 if anything critical
python3 -m wapc check bot.json --fail-under 80            # exit 1 below a score of 80
python3 -m wapc check templates.json                      # Meta's template JSON, as exported
python3 -m wapc check bot.json --html report.html --lang ar   # Arabic report
python3 -m wapc check bot.json --sarif wapc.sarif         # GitHub code scanning
python3 -m wapc check bot.json --markdown                 # PR comment / job summary
python3 -m wapc fix bot.json -o bot.fixed.json            # write the fixed spec
cat bot.json | python3 -m wapc check -                    # read from stdin
python3 -m wapc scan samples/webhook-log.jsonl            # read a Cloud API webhook log
python3 -m wapc scan samples/send-log.jsonl --html traffic.html
python3 -m wapc rules                                     # list every rule and its clause
```

Real output, trimmed:

```
wa-policy-check 0.3.1
business: Nile Home
source:   samples/nile-home-bot.json
policy:   WhatsApp Business Messaging Policy, last updated 2026-09-23

CRITICAL 8  HIGH 7  MEDIUM 2  LOW 1
Score 11/100 (grade F). Restriction risk: fix the critical items before the next send

Template review forecast:
  FAIL   75/100  bf_2026 (utility, Meta will likely file it as marketing)
  PASS  100/100  order_update (utility)
  WARN   97/100  voucher_200 (marketing)

[1] CRITICAL  Free-form message sent on a trigger the customer did not start
    where:  flow "Black Friday blast" (broadcast)
    found:  الرد على الرسالة دي عشان تحجز العرض قبل ما يخلص.
    policy: 2. WhatsApp Business Platform Specific Terms
            "You may reply to a user message without use of a Message Template as long as it's within the
            24-hour customer service window, which opens and resets with each user message. Outside the
            24-hour customer service window, you may only send messages via approved Message Templates."
    link:   https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms
    fix:    A flow that starts on a schedule, an API call or a broadcast is outside the 24-hour wind...
```

![The CLI](docs/screenshot-cli.png)

Python 3.10 or newer, tested on 3.10 and 3.12 (the interpreters the CI runners ship).
There is nothing to install; `pip install -e .` only adds the
`wa-policy-check` command.

### Host it for free for everyone

The web UI is safe to put on the internet: request bodies are capped at 1 MB, every page
carries strict security headers (no scripts, no framing), and nothing pasted is stored,
logged or sent anywhere.

```bash
docker build -t wa-policy-check .
docker run --rm -p 8000:8000 wa-policy-check
```

Any host that runs a container or a Python process works; it reads `PORT` and `HOST` from
the environment. The same server answers a JSON API:

| Endpoint | Body | Returns |
| --- | --- | --- |
| `POST /api/check` | a bot spec or Meta template JSON, or `{"spec": "<text or JSON>", "ignore": [...]}` | the JSON report |
| `POST /api/fix` | a bot spec or Meta template JSON | `changes`, `manual`, `score_before`, `score_after`, `spec` |
| `GET /api/rules` | | every rule with its clause |

### In GitHub Actions

```yaml
- uses: Saferico/whatsapp-policy-checker@main
  with:
    path: bot/whatsapp-spec.json
    fail-on: critical
    sarif: wapc.sarif        # upload it with github/codeql-action/upload-sarif
    pdf: wapc-report.pdf     # keep it as a build artifact
    lang: en                 # en, ar, fr, es, pt, de, tr
```

The summary of every run lands on the job page. Point `path` at a webhook log or a send log
and the same action scans traffic instead; `check` detects the format. SARIF puts each finding
on the pull request's code-scanning tab, with the policy clause as the rule description; the
self-test workflow in this repo uploads it, so that path is exercised on every push.

### In Docker

```bash
docker build -t wa-policy-check .
docker run --rm -p 8000:8000 wa-policy-check          # the web UI on :8000
docker run --rm -v "$PWD:/data" wa-policy-check \
  python -m wapc check /data/bot.json --pdf /data/report.pdf
```

The image is `python:3.12-slim`, runs as a non-root user, has a health check on `/health`, and
installs nothing: the tool is standard library only. CI builds the image and runs the checker
inside it, so the Dockerfile is verified rather than assumed.

## Scan your real logs

Every rule above reads a description of the bot. A log reads what the bot did.

```bash
python3 -m wapc scan webhook-log.jsonl
python3 -m wapc scan sends.csv --fail-on critical
```

![Traffic report for the simulated demo log](docs/screenshot-traffic.png)

Two formats, both plain text files:

**A Cloud API webhook log.** The payloads Meta posts to your webhook, as one JSON object, a
JSON array of them, or JSONL with one payload per line. If you already log `req.body` in your
webhook handler, that file works as is. From it the tool reads inbound messages, delivery
statuses, and the error codes Meta returns.

**A send log.** One JSON object per line, one line per message. This is the format that knows
whether a send was a template or free-form, which is what the 24-hour window needs:

```json
{"ts":"2026-12-18T11:40:00Z","to":"+12025550101","type":"text","text":"Still interested?","campaign":"warmup"}
{"ts":"2026-12-18T15:00:00Z","direction":"in","from":"+12025550102","type":"text","text":"STOP"}
{"ts":"2026-12-19T10:15:00Z","to":"+12025550102","type":"template","template":{"name":"winter_sale_2026","category":"marketing"}}
```

| Field | Notes |
| --- | --- |
| `ts` | Required. ISO 8601 or epoch seconds. |
| `to` / `from` | The number. `direction: "in"` records use `from`. |
| `type` | `text`, `media`, `template`, and so on. A `template` object sets it. |
| `text` | The copy, for free-form sends and inbound messages. |
| `template` | `{"name": ..., "category": ...}` or just the name. |
| `status`, `error_code` | Optional: what Meta returned for this send. |

CSV works too, with a header row using the same names.

Both sample logs in the repo are **simulated**: `samples/webhook-log.jsonl` and
`samples/send-log.jsonl` describe a fictional shop, fictional customers, and phone numbers from
the +1 202 555 0100 block that NANP reserves for fiction. They exist so the rules can be
demonstrated and tested. They are not a real business's traffic, and no real customer data is in
this repo. The tool reads a real Cloud API log the same way.

How the log is read, so a finding is a fact and not an artefact of the file:

- **Statuses are not sends.** Meta posts several statuses per message (sent, delivered,
  read). Each message id counts once, so a late read receipt is never a new message.
- **An opt-out is a stop request, not a keyword.** "STOP", "unsubscribe", "إلغاء",
  "الغاء الاشتراك", "وقف الرسايل" count; "عايز الغاء الطلب" (cancel my order) and "don't stop
  the offers" do not. A later START or "اشتراك" ends the opt-out.
- **The first 24 hours of a log are judged carefully.** A free-form send there only counts as
  out-of-window when the customer's earlier message is in the file, because the export may
  have started mid-conversation.

What the traffic rules catch:

| Rule | Severity | What it catches | Clause |
| --- | --- | --- | --- |
| `traffic_window_violation` | critical | Free-form sends more than 24 hours after the customer's last message, computed per number | [2](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms) |
| `traffic_reengagement` | critical | Meta's error 131047 in your log: a send rejected because the window was closed | [2](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms) |
| `traffic_opt_out_ignored` | critical | Messages sent to a number after it wrote STOP, beyond the one confirmation | [1](https://whatsappbusiness.com/policy/#1-create-a-quality-experience) |
| `traffic_policy_block` | critical | Error 368: an account-level enforcement block | [7](https://whatsappbusiness.com/policy/#7-enforcement-and-updates) |
| `traffic_repeat_no_reply` | medium | Numbers that got five or more messages and never answered | [Messaging Guidelines](https://www.whatsapp.com/legal/messaging-guidelines) |
| `traffic_cold_audience` | medium | Most marketing recipients never wrote to you in the log | [1](https://whatsappbusiness.com/policy/#1-create-a-quality-experience) |
| `traffic_marketing_opt_out` | high | Error 131050: marketing sent to people who turned it off inside WhatsApp, an opt-out that never arrives as a message | [1](https://whatsappbusiness.com/policy/#1-create-a-quality-experience) |
| `traffic_template_errors` | high | Errors 132007, 132015, 132016: a template refused for policy, paused or disabled for low quality | [2](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms) |
| `traffic_undeliverable` | medium | Error 131026 on 10% or more of messages: numbers that cannot receive | [1](https://whatsappbusiness.com/policy/#1-create-a-quality-experience) |
| `traffic_rate_limit` | medium | Errors 130429, 131056 or 131048: throughput, pair and spam limits | [7](https://whatsappbusiness.com/policy/#7-enforcement-and-updates) |
| `traffic_frequency_cap` | medium | Error 131049: Meta held back marketing to protect engagement | [7](https://whatsappbusiness.com/policy/#7-enforcement-and-updates) |

Error codes are worded after Meta's
[error-code reference](https://developers.facebook.com/documentation/business-messaging/whatsapp/support/error-codes).

Phone numbers are masked to the first four and last four digits before they reach a finding,
so a report can be pasted into a ticket or a chat.

`check` also accepts a log and routes it to the same rules, so pasting a webhook dump into
the web UI just works. Nothing is uploaded; the file is read on the machine that runs it.

## The input

The full schema is small enough to read here. Every field is optional except `flows`.

```json
{
  "business": {
    "name": "Nile Home",
    "channel": "cloud_api",
    "profile": {
      "about": "Home goods delivered across Egypt in 48 hours.",
      "website": "https://nilehome.example",
      "email": "care@nilehome.example",
      "privacy_policy_url": "https://nilehome.example/privacy",
      "operating_countries": ["EG"],
      "verticals": ["home_goods"]
    }
  },
  "flows": [
    {
      "id": "black_friday",
      "name": "Black Friday blast",
      "trigger": "broadcast",
      "audience": { "source": "purchased_list", "size": 12000 },
      "opt_in": { "collected": true, "proof": "checkout checkbox 2026-11-02", "scope": ["marketing"] },
      "nodes": [
        { "type": "send_template", "template": "bf_2026" },
        { "type": "send_text", "text": "Reply to claim the offer." }
      ]
    }
  ],
  "templates": [
    { "name": "bf_2026", "category": "utility", "language": "en", "body": "50% off everything today.",
      "header": "Black Friday", "footer": "Reply STOP to opt out",
      "buttons": [{ "type": "quick_reply", "text": "Stop promotions" }],
      "examples": ["Mona"], "status": "APPROVED" }
  ],
  "data_collection": [
    { "field": "card_number", "purpose": "payment" }
  ],
  "messages": [
    "Free-form copy that is not attached to a flow."
  ]
}
```

| Field | What it means |
| --- | --- |
| `channel` | `cloud_api` or `business_app`. Regulated verticals cannot be messaged on the Business App. |
| `flows[].trigger` | `inbound_message`, `keyword`, `broadcast`, `scheduled`, `api`, `campaign`, `import`. Anything except `inbound_message` and `keyword` is treated as outbound, so the 24-hour window rules apply. |
| `flows[].audience.source` | Where the numbers came from: `website_signup`, `whatsapp_optin`, `purchased_list`, `imported_contacts`, and so on. Purchased, scraped, imported, rented or cold lists are flagged. |
| `flows[].opt_in` | `collected`, `proof` (free text) and `scope` (list). If it is absent the tool reports that no consent evidence is recorded. |
| `flows[].nodes[].type` | `send_text`, `send_template`, `collect`, `handoff`, `opt_out`, `age_gate`, `forward`. Unknown types are read as text steps. |
| `templates[].category` | `marketing`, `utility`, `authentication`. A selling body in a utility template is a finding. |
| `data_collection[].field` | Field names such as `card_number`, `national_id`, `email`. Card and ID fields are matched against a list. |
| `profile.operating_countries` | Used for the regulated-vertical country rules. |
| `profile.verticals` | Optional. Declaring `alcohol`, `medical`, `gambling` here makes the tool check that vertical even if the copy does not mention it. |
| `profile.operating_countries` values | Country names or ISO codes (`MX`, `Mexico`). |
| `profile.sending_method` | Optional. `cloud_api`, or what you really use: `gb_whatsapp`, `web_automation`, `bulk_sender`, `baileys`... Unofficial clients are flagged critical. |
| `profile.quality_rating`, `profile.block_rate` | Optional. What WhatsApp Manager shows you (`green`/`yellow`/`red`, a percentage). |
| `templates[]` | `name`, `category`, `language`, `body`, `header`, `footer`, `buttons` (`quick_reply`, `url`, `phone_number`, `copy_code`, `otp`), `examples`, `status`. Meta's `components` format works as is. |
| `flows[].nodes[]` with `collect` or `wait_for_reply` | Marks where the customer replies. Free-form steps after it are inside the 24-hour window. |
| `ignore_rules` | Optional list of rule ids your team has reviewed and accepted. `--ignore` does the same from the CLI. |

Booleans and numbers may be written as text (`"false"`, `"12,000"`); they are read as meant.

Plain text works too: `python3 -m wapc check copy.txt` treats each blank-line-separated
block as one message and runs the copy rules only.

The sample files are invented worked examples, not real businesses, and their domains use the
reserved `.example` TLD: `samples/nile-home-bot.json` (an e-commerce bot with eight critical
findings), `samples/cairo-wellness-bot.json` (a supplement seller on the Business App, which
trips the regulated-vertical rules) and `samples/meta-templates.json` (four templates in Meta's
own API format, two of which would be rejected).

## Rules

| Rule | Severity | What it catches | Clause |
| --- | --- | --- | --- |
| `opt_in_missing` | critical | Outbound flows with no opt-in record, or an audience built from a purchased, scraped or imported list | [1](https://whatsappbusiness.com/policy/#1-create-a-quality-experience) |
| `opt_out_missing` | critical | Marketing sends with nothing anywhere that handles STOP or an opt-out request | [1](https://whatsappbusiness.com/policy/#1-create-a-quality-experience) |
| `freeform_outside_window` | critical | Free-form text sent on a broadcast, scheduled or API trigger, outside the 24-hour window | [2](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms) |
| `payment_data` | critical | Card numbers, CVV, PIN, IBAN or bank account numbers collected in chat, by field or by copy | [3](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law) |
| `prohibited_vertical` | critical | Firearms, tobacco, drugs, endangered species, live animals, hazardous goods, currency and ICOs, body parts, adult services, dating, MLM, payday loans and debt collection | [4](https://whatsappbusiness.com/policy/#4-prohibited-organizations-and-restrictions-on-use) |
| `political_use` | critical | Political parties, candidates, campaigns, law enforcement and security agencies | [Government and Political Use](https://whatsappbusiness.com/policy/#policy-on-government-and-political-use) |
| `regulated_verticals` | high | Alcohol, OTC and medical products, gambling: country limits, age gating, the Business App ban, and the Meta permission gambling needs | [5](https://whatsappbusiness.com/policy/#5-further-guidance-on-regulated-verticals-1) |
| `template_purpose` | high | A utility or authentication template whose body is selling something | [2](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms) |
| `escalation_missing` | high | Automation with no human handoff and no support contact to escalate to | [2](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms) |
| `id_data` | high | Passport, national ID, SSN or residence permit numbers and document photos collected in chat | [3](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law) |
| `privacy_policy` | high | No published privacy policy linked, while collecting data or running campaigns | [3](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law) |
| `data_reuse` | high | Copy that reuses WhatsApp data for ads, lookalikes or CRM enrichment | [3](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law) |
| `health_data` | high | Symptoms, diagnoses, prescriptions, lab results or dosages requested in chat | [3](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law) |
| `cross_customer` | high | One customer's chat content, order or number shared with another customer | [3](https://whatsappbusiness.com/policy/#3-protect-data-and-comply-with-law) |
| `impersonation` | high | Copy that claims to be WhatsApp, Meta, or an official representative | [1](https://whatsappbusiness.com/policy/#1-create-a-quality-experience) |
| `deceptive_copy` | high | Fake prizes, countdowns, "last chance", account-closure threats, OTP requests | [4](https://whatsappbusiness.com/policy/#4-prohibited-organizations-and-restrictions-on-use) |
| `offensive_content` | high | Sexually explicit or nude content | [4](https://whatsappbusiness.com/policy/#4-prohibited-organizations-and-restrictions-on-use) |
| `discrimination` | high | Copy that excludes people by nationality, gender, religion, age or disability | [4](https://whatsappbusiness.com/policy/#4-prohibited-organizations-and-restrictions-on-use) |
| `news_page` | medium | News publishing that needs a Facebook News Page registration | [4](https://whatsappbusiness.com/policy/#4-prohibited-organizations-and-restrictions-on-use) |
| `profile_contact` | medium | A business profile with no support email, website or phone | [1](https://whatsappbusiness.com/policy/#1-create-a-quality-experience) |
| `bulk_risk` | medium | One unconsented blast to 5,000 or more people | [7](https://whatsappbusiness.com/policy/#7-enforcement-and-updates) |
| `unofficial_client` | critical | Sending through modified apps, WhatsApp Web scripts or bulk-sender extensions | [Messaging Guidelines](https://www.whatsapp.com/legal/messaging-guidelines) |
| `quality_signals` | high | A low quality rating or a block rate of 2% or more | [7](https://whatsappbusiness.com/policy/#7-enforcement-and-updates) |
| `template_variables` | high | Mismatched braces, gaps, symbols, mixed styles, dangling or touching placeholders, mostly-variable bodies | [Template review](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review/) |
| `template_limits` | high | Body 1024, header and footer 60, button text 40, 10 buttons, 2 URL, 1 phone, URL placeholder at the end, quick replies grouped | [Components](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/components) |
| `template_category` | high | A passcode outside an authentication template; links, media, emoji or offers in one; a "utility" template that is only a greeting | [Categorization](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization) |
| `template_status` | high | A flow that sends a rejected, paused or pending template | [2](https://whatsappbusiness.com/policy/#2-whatsapp-business-platform-specific-terms) |
| `template_format` | medium | Emoji, line breaks or markup in the header or footer, a name that is not snake_case, unclosed markers, heavy emoji | [Components](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/components) |
| `template_links` | medium | bit.ly and other shorteners | [Template review](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review/) |
| `template_duplicate` | medium | Two templates with the same body and footer | [Template review](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review/) |
| `template_samples` | low | Meta template JSON with placeholders and no sample values | [Template review](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review/) |
| `template_opt_out_hint` | low | A marketing template with no stop button or STOP line | [1](https://whatsappbusiness.com/policy/#1-create-a-quality-experience) |

Where Meta's docs state a rule as a list or a table rather than one sentence, the report says
"summary of Meta's docs" instead of putting it in quotation marks.

Severity is a reading, not a verdict. `critical` means the clause prohibits the thing, or
the flow is one a reviewer would act on first. `high` means a clause is being broken in a way
that shows up in enforcement. `medium` means a gap a reviewer would question.

## What it does not catch

Being explicit about this matters more than the rule count.

- **Account state.** It cannot see your quality rating, messaging limits, template approval
  status, or any enforcement decision. It reads a file you give it; if you copy your
  quality rating or template status into it, it uses them.
- **A guaranteed approval.** The template forecast applies Meta's documented rules. Meta's
  reviewers and classifier also judge things no published rule describes.
- **Whether your opt-in record exists.** It checks what you declare. A spec that says
  `"collected": true` passes, even if the record behind it does not exist.
- **The Meta Commerce Policy's item lists.** The WhatsApp policy requires commerce to comply
  with Meta's Commerce Policy. The tool checks what that section needs a buyer to see (price,
  delivery, returns) and catches the commerce items it can recognise in copy (counterfeit,
  stolen, live animals, recalled goods), but it does not reproduce the Commerce Policy's full
  item list, so a niche prohibited category can pass.
- **Anything outside the spec.** Click-to-WhatsApp ad copy, your website, printed material,
  voice notes, images and video are not read. Only the text in the file is checked.
- **Non-English copy beyond a small list.** Keyword lists are English plus Arabic (including
  Egyptian dialect) for the high-signal terms, and Arabic is matched across hamza, taa
  marbuta, alef maqsura and diacritic variants. French, Spanish, Portuguese, Hindi and
  others need their own entries in `wapc/verticals.py`.
- **What a log cannot show.** A log proves what was sent, not why. If the file starts
  mid-conversation, a send can look out-of-window because the earlier inbound message is not
  in it. A webhook log records delivery statuses but not whether a delivered message was a
  template, so the window maths needs a send log; the error codes still work from a webhook
  log alone. A log also cannot show your quality rating, and a clean log is not a promise
  about tomorrow.
- **Local law.** GDPR, Egypt's PDPL, India's DPDP Act and similar are not checked.
- **False positives.** A keyword hit is a line to read, not a ban. "Happy hour" in a
  restaurant menu is alcohol-adjacent; the tool says so and lets you decide.

## How it decides

1. `wapc/model.py` parses the spec into flows, nodes, templates and copy, each with a
   location label so a finding can point at the exact step.
2. `wapc/rules.py` runs the copy rules over that model; `wapc/templates.py` holds the template
   review checks and the category forecast, and `wapc/traffic_rules.py` the log rules. Copy
   rules group their hits per location, so one bad message is one finding, not five.
3. `wapc/engine.py` deduplicates, sorts by severity, and scores; `wapc/risk.py` models the
   quality rating and the messaging limit from a log.
4. `wapc/report.py` renders text, JSON, Markdown, SARIF or a self-contained HTML page;
   `wapc/pdf.py` writes the PDF; `wapc/i18n.py` holds the seven languages.
5. `wapc/fixer.py` writes the corrected spec, `wapc/appeal.py` the letter, `wapc/webui.py`
   the wizard page.

The clause quotes live in `wapc/policy.py`, copied word for word from the live policy page
with the section anchors, so a finding can show the words a reviewer would point at.

## Policy version

Everything is checked against the policy as published on **23 September 2026**
(`POLICY_LAST_UPDATED` in `wapc/policy.py`). Meta changes the policy without notice. Before
you rely on a finding in a dispute, open the linked clause and read the current text. If the
wording has moved, update the quote in `wapc/policy.py`; nothing else needs to change.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

219 tests: every rule has a case it must catch and a case it must leave alone, plus the
engine, scoring, the fixer, every output format, the CLI exit codes, and the web server
and JSON API.

## Extending it

- New keyword for an existing category: add it to the tuple in `wapc/verticals.py`.
- New rule: write a function in `wapc/rules.py` that returns `Finding`s, add it to `RULES`,
  and add a positive and a negative test. A rule without a published clause does not belong
  here.
- New vertical with a country list: add a `Vertical` entry with `regulated=True` and the
  allowed countries copied from Section 5 of the policy.

## Built at Talkixa

We built this checker for our own WhatsApp automation at [Talkixa](https://talkixa.com).
It is a standalone tool: Talkixa does not run these checks for you, and the tool has no
connection to Talkixa's systems. We open-sourced it because every business running a
WhatsApp bot hits the same wall, usually after the number is already restricted.

Not affiliated with or endorsed by Meta. "WhatsApp" is a trademark of Meta Platforms, Inc.

## License

MIT. See [LICENSE](LICENSE).
