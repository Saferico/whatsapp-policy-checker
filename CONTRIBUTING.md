# Contributing to wa-policy-check

Thanks for looking. The rules are short and the test suite enforces most of them.

## Run it

```bash
python3 -m unittest discover -s tests -v    # 282 tests, about 5 seconds
python3 -m wapc check samples/nile-home-bot.json
python3 -m wapc serve                       # the web UI on http://127.0.0.1:8000
python3 scripts/gen_catalogue.py            # rewrites docs/rule-catalogue.md
```

No dependencies to install: the standard library is the whole stack.

## Adding a rule

A rule ships only with all five parts:

1. **The clause it enforces.** The exact policy text, quoted, from the WhatsApp Business Messaging Policy, the Messaging Guidelines or Meta's template review docs.
2. **The link** to the section it comes from.
3. **A severity** and a category.
4. **A fix** a person can act on, written as instructions, not as a diagnosis.
5. **A test** in `tests/test_rules.py` or `tests/test_traffic.py` that fails without the rule.

Then run `python3 scripts/gen_catalogue.py`: a test fails when a policy section loses its rule.

## What a good change looks like

- **One change per pull request.**
- **No new dependency.** The PDF writer, the font subset, the shaping and the web UI are standard library on purpose.
- **The tool keeps saying what it cannot see.** It has no access to an account, a quality rating or a template history, and every report says so. Do not soften that.
- **Re-measure what you change.** `tests/test_docs.py` fails when the README and the code disagree about a rule count; extend it if you add a number worth checking.

## Language

Code, comments, commit messages, docs and issues: English. The tool itself speaks English, Arabic, French, Spanish, Portuguese, German and Turkish; a new user-facing string belongs in all seven dictionaries in `wapc/i18n.py`. The README exists in Arabic, Simplified Chinese and Spanish; if you change a fact in one, change it in all four.

## Reporting a bug

Open an issue with the command, the input (or a shape that reproduces it), the output you got and the output you expected. Never paste a customer's real phone numbers, tokens or logs; redact them, the tool does not need them to reproduce a parsing bug.

## Security

Open an issue that describes the impact without a working exploit, and a private channel will be arranged.

## Licence

By contributing you agree your work is MIT licensed, the same as this repository.
