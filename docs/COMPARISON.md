# How whatsapp-policy-checker compares

There is no second open-source tool doing this job that we could find, so the honest comparison is against the two
things a team actually does instead: send the template and let Meta review it, or read the policy and check by hand.

Every claim about WhatsApp or Meta below comes from Meta's own published policy, fetched on 21 December 2026 and
linked under **Sources**. Nothing here is a claim about Meta's internal review.

| | **whatsapp-policy-checker** | Meta's template review [1] | Reading the policy by hand [1] |
|---|---|---|---|
| What it is | A local checker: paste a bot spec, a template set or a traffic log, get findings with the clause each one breaks | The gate every template passes through before it can be sent | A person with the policy open, checking flows one by one |
| Where the rules come from | The published policy text, quoted in each finding, with the section link | Meta's own review, unpublished in detail | The same published text |
| Runs offline | Yes, `python3 -m wapc`, nothing uploaded | No, it is Meta's service | Yes |
| Finds problems before submission | Yes, 50 rules over the copy, the spec and traffic logs | Only after you submit | Only as fast as the reader |
| Tells you why, with the clause | Yes, the quoted clause and a fix per finding | A rejection reason, if one is given | Depends on the reader |
| Forecasts a review outcome | A score with a rejection forecast, described as a reading of the policy, not a decision | The decision itself | No |
| Drafts the appeal when a number is restricted | Yes, an appeal letter you fill in and send | The appeal is yours to write | Yours to write |
| Sees your account quality rating or template history | No | Yes, it is Meta's own data | No |
| Costs money | No | No | Staff time |

## Where whatsapp-policy-checker is worse

- **It is not the reviewer.** Meta's review is the only decision that counts. This tool can be wrong in both
  directions: it can flag something Meta would pass, and it can miss something Meta would reject.
- **It cannot see your account.** Quality rating, messaging tier, template history and prior rejections are Meta's
  data; we never read them. A finding here is about text and structure, not about your standing.
- **It is not affiliated with Meta.** No endorsement, no privileged information, no early sight of policy changes.
  When the policy changes, this tool is out of date until someone updates the rules.
- **Commercial compliance suites exist** (BSP dashboards, template libraries sold with messaging platforms). We make
  no claims about them here: we did not fetch and verify their documentation, so they are not in the table.
- **One reading of the policy.** Where the published text is ambiguous, we pick a reading and say so in the finding;
  a lawyer may pick another.

## Sources

1. WhatsApp Business Messaging Policy, official text, "Last updated: September 23, 2026":
   https://business.whatsapp.com/policy (also at https://www.whatsapp.com/legal/business-policy/)
   Meta's developer documentation for message templates could not be fetched from the machine that built this table
   (the page returned "Your Request Couldn't Be Processed"), so nothing in this table rests on it.
