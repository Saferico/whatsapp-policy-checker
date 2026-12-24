# How whatsapp-policy-checker compares

We found no other open-source tool that checks a whole bot (flows, templates, copy and traffic logs) against the
policy. There are template checkers and ban-risk quizzes, compared in the second table below from their own public
pages. The first table compares the checker with what a team does without any tool: send the template and let Meta
review it, or read the policy and check by hand.

Every claim about WhatsApp or Meta below comes from Meta's own published policy, fetched on 21 December 2026 and
linked under **Sources**. Nothing here is a claim about Meta's internal review.

| | **whatsapp-policy-checker** | Meta's template review [1] | Reading the policy by hand [1] |
|---|---|---|---|
| What it is | A local checker: paste a bot spec, a template set or a traffic log, get findings with the clause each one breaks | The gate every template passes through before it can be sent | A person with the policy open, checking flows one by one |
| Where the rules come from | The published policy text, quoted in each finding, with the section link | Meta's own review, unpublished in detail | The same published text |
| Runs offline | Yes, `python3 -m wapc`, nothing uploaded | No, it is Meta's service | Yes |
| Finds problems before submission | Yes, 54 rules over the copy, the spec and traffic logs | Only after you submit | Only as fast as the reader |
| Tells you why, with the clause | Yes, the quoted clause and a fix per finding | A rejection reason, if one is given | Depends on the reader |
| Forecasts a review outcome | A score with a rejection forecast, described as a reading of the policy, not a decision | The decision itself | No |
| Drafts the appeal when a number is restricted | Yes, an appeal letter you fill in and send | The appeal is yours to write | Yours to write |
| Sees your account quality rating or template history | No | Yes, it is Meta's own data | No |
| Costs money | No | No | Staff time |

## Tools that check templates or ban risk

Read from each tool's own public page on 22 December 2026 ([2]-[6]). Prices and features change; the claims about
accuracy are the vendors' own and were not verified.

| | **whatsapp-policy-checker** | Apify WhatsApp Template Validator [2] | RichAutomate template checker [3] | DelightChat template editor [4] | Wati ban-risk checker [5] |
|---|---|---|---|---|---|
| Price | Free, MIT | $0.05 per template, $0.03 in bulk, $0.15 per AI fix | Free preview; the full report is sent after you give a phone number | Part of the DelightChat product | Free, no sign-up |
| What it reads | Flows, templates, copy, data fields, profile, traffic logs | Templates | One template | Templates in its editor | Your answers to 7 questions |
| Template structure and limits | Yes | Yes | Yes | Variables, blank lines, footer, button text | No |
| Category forecast | Yes | Yes | Downgrade risk only | No | No |
| Opt-in, opt-out, 24-hour window, escalation | Per flow, and from real logs | No | Opt-in wording only | No | As questions |
| Clause quoted per finding | Yes | No | No | No | No |
| Fixed copy | Free, rule-based | AI, paid | In the gated report | No | No |
| Claimed accuracy | None claimed for everyone: `wapc bench` measures it on your own export, with Meta's decision hidden | "~85%" on a 1,200-template benchmark | "roughly 92% of preventable rejections" | None stated | None stated |
| Account alerts (restriction, ban, paused or red template, category move) | Yes, `wapc health` from your webhook log | Not on its page | Not on its page | Not on its page | No |
| Many templates at once | A CSV sheet, Meta's export or a spec, no limit | Up to 500 per run, JSON | One template | In its editor | No |
| Local law (GDPR, LGPD, India's DPDP) | Proof of consent, with the law quoted | GDPR opt-out and LGPD, per the page | No | No | No |
| Meta's likely rejection code per template | Yes | Yes (`metaReasonCode`) | In the gated report | No | No |
| Change review for a pull request | `wapc diff` and the Action's `base-ref` | CI gating, per the page | No | No | No |
| Live editor with a phone preview | `/editor`: preview, forecast, findings and Meta-ready JSON as you type | No | A live counter and checks | Formatting checks in its editor | No |
| Indian languages | Hindi copy rules | Language-agnostic rules | 15 language codes to pick; the page does not say what they change | No | No |
| Carousel and limited-time offer templates | Card and offer limits checked | Not on its page | Not on its page | Not on its page | No |
| Live webhook receiver and dashboard | Self-hosted, signature-checked, log on your disk | No | No | Not on its page | No |
| Alerts and suppression list | Slack or Discord alerts, `/metrics`, a STOP and 131050 suppression CSV | No | No | Not on its page | No |
| For owners with no spec | `wapc quiz` and `/quiz`: 15 questions, then the full report with clauses | No | Paste one template | No | Yes, 7 questions, a risk level |
| Runs offline, nothing uploaded | Yes | No | No | No | No |

Where they are ahead: the two template checkers publish one accuracy figure, and Apify uses an AI model for
borderline copy. This checker's copy rules are keyword and structure rules. Its answer to the accuracy figures is
`wapc bench` ([BENCHMARK.md](BENCHMARK.md)): instead of one number from a benchmark nobody can see, you measure
agreement with Meta's decisions on your own templates, and the misses tell you which rule is missing.

## Where whatsapp-policy-checker is worse

- **It is not the reviewer.** Meta's review is the only decision that counts. This tool can be wrong in both
  directions: it can flag something Meta would pass, and it can miss something Meta would reject.
- **It cannot see your account.** Quality rating, messaging tier, template history and prior rejections are Meta's
  data; we never read them. A finding here is about text and structure, not about your standing.
- **It is not affiliated with Meta.** No endorsement, no privileged information, no early sight of policy changes.
  When the policy changes, this tool is out of date until someone updates the rules.
- **No published accuracy figure.** There is no public set of Meta's review decisions to measure on, and we will
  not print a figure from templates we wrote ourselves. `wapc bench` gives you the figure for your own templates;
  until you run it, a pass here is a reading of the rules, not a measured prediction.
- **Messaging-platform suites** (BSP dashboards, template libraries sold with messaging platforms) are not in the
  tables unless their pages could be read and checked.
- **One reading of the policy.** Where the published text is ambiguous, we pick a reading and say so in the finding;
  a lawyer may pick another.

## Sources

1. WhatsApp Business Messaging Policy, official text, "Last updated: September 23, 2026":
   https://business.whatsapp.com/policy (also at https://www.whatsapp.com/legal/business-policy/)
   Meta's developer documentation for message templates could not be fetched from the machine that built this table
   (the page returned "Your Request Couldn't Be Processed"), so nothing in this table rests on it.
2. Apify, WhatsApp Template Validator: https://apify.com/fabien1106/whatsapp-template-validator
3. RichAutomate, template approval checker: https://richautomate.in/tools/template-approval-checker
4. DelightChat changelog, 5 November 2026, "Template editor checks formatting before you submit":
   https://www.delightchat.io/changelog/template-editor-checks-formatting-before-you-submit
5. Wati, WhatsApp ban risk checker: https://www.wati.io/free-tool/whatsapp-ban-risk-checker/
6. Meta, WhatsApp error codes (for the traffic rules):
   https://developers.facebook.com/documentation/business-messaging/whatsapp/support/error-codes
