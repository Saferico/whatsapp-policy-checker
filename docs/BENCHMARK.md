# Measuring the forecast against Meta's decisions

Two paid template checkers publish one accuracy figure each ("~85%" and "roughly 92%"), measured on benchmarks
nobody else can see. There is no public dataset of Meta's template review decisions, so those figures cannot be
checked by anyone outside the vendor.

`wapc bench` takes the other route. Every business that sends templates already has its own ground truth: the
template list Meta returns carries each template's decision. The bench hides that decision, runs the forecast, and
compares. The number you get is measured on your templates, on your machine, and you can run it again after every
batch of reviews.

## 1. Export your templates

Run this yourself, with your own token, from your own machine. The tool never asks for a token and never calls Meta.

```bash
curl -G "https://graph.facebook.com/v26.0/<WABA_ID>/message_templates" \
  --data-urlencode "fields=name,language,status,rejected_reason,category,previous_category,components" \
  --data-urlencode "limit=200" \
  -H "Authorization: Bearer $WHATSAPP_TOKEN" > templates.json
```

Follow `paging.next` in the answer if you have more than 200 templates, and put the pages in one list or one file
per line. Use the Graph API version your account is on.

What the fields mean for the bench:

| Field | Used as |
| --- | --- |
| `status` | The review outcome. `REJECTED` is a rejection. `APPROVED`, `PAUSED`, `DISABLED`, `FLAGGED`, `REINSTATED` and `LOCKED` passed review (pauses come later, from recipients). `PENDING`, `IN_APPEAL`, `DELETED` and anything else are skipped. |
| `rejected_reason` | Meta's reason (`INVALID_FORMAT`, `PROMOTIONAL`, `SCAM`, `TAG_CONTENT_MISMATCH`, `INCORRECT_CATEGORY`, `ABUSIVE_CONTENT`, ...), used for the per-reason table. |
| `previous_category` | Present when Meta moved the template. The forecast runs on this one, the category you submitted, and `category` is what Meta filed it under. |
| `components` | The template itself. |

You can also add your webhook log with `--events`. The bench reads `message_template_status_update` (the decision
for a template still `PENDING` in the export) and `template_category_update` (the category before and after a move).

Labelled rows work too, one per line: `{"template": {...}, "outcome": "rejected", "reason": "SCAM"}`.

## 2. Run it

```bash
python3 -m wapc bench templates.json
python3 -m wapc bench templates.json --events webhooks.jsonl
python3 -m wapc bench templates.json --json        # for a dashboard
python3 -m wapc bench templates.json --markdown    # for a pull request comment
python3 -m wapc bench templates.json --min-recall 80   # exit 1 when fewer than 80% of rejections were forecast
```

Or `POST /api/bench` with `{"export": <the file>, "events": <the webhook log, optional>}` on the local server.

## 3. Read it

- **Recall**: of the templates Meta rejected, how many the forecast marked `fail`. This is the figure that saves you
  a rejected submission.
- **Precision**: of the templates the forecast marked `fail`, how many Meta really rejected. Low precision means
  the checker is crying wolf.
- **Accuracy and balanced accuracy**: overall agreement. Balanced accuracy averages recall and the approval hit
  rate, so a set that is 95% approvals cannot score 95% by passing everything.
- **Category**: how often the predicted category is the one Meta filed the template under, and how many of Meta's
  moves the forecast saw coming.
- **Misses**: the rejections the forecast did not see. These are the ones to read, and the ones a new rule should
  cover. Send them as an issue with the copy changed enough to share, and they become a test.

A utility template that sells is not forecast as a rejection. Meta's categorization documentation says such a
template is re-filed as marketing and stays approved, so the forecast says `warn` and names the new category. Only
findings that Meta's review acts on (format, variables, limits, category misuse, payment or ID data, scams,
deception, impersonation, offensive or political content, prohibited verticals) predict `fail`.

## 4. What it cannot tell you

- **It is your history, not everyone's.** A shop that sends order updates and a lender will get different figures.
  That is the point: it is the figure for your templates.
- **Small sets mislead.** Under 30 decided templates, one template moves the figures a lot, and the output says so.
- **Deleted templates are gone.** Teams often delete rejected templates, and Meta does not return deleted ones, so
  the export can hold fewer rejections than really happened. Keep your webhook log to keep them.
- **Meta changes its review.** A template approved last year might be rejected today. Re-run after each batch.
- **Same copy, different outcome.** Meta's review also weighs the account and its history, which the bench cannot
  see. A miss is not always a missing rule.

## The sample

`samples/bench-export.json` holds nine made-up templates (one still pending) to show the format and the output:

```
python3 -m wapc bench samples/bench-export.json
```

We wrote that file, so its score says nothing about accuracy. Only your own export does.
