"""Command line entry point: `python3 -m wapc check bot.json`."""

from __future__ import annotations

import argparse
import json
import os
import sys
import webbrowser
from pathlib import Path

from . import engine, fixer, model, pdf, policy, report, traffic
from .rules import SEVERITY_ORDER, RULES
from .traffic_rules import TRAFFIC_RULES


def _output_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--markdown", action="store_true", help="print a Markdown summary (PR comments)")
    parser.add_argument("--html", metavar="FILE", help="also write a standalone HTML report")
    parser.add_argument("--sarif", metavar="FILE", help="also write SARIF for GitHub code scanning")
    parser.add_argument("--pdf", metavar="FILE", help="also write a PDF report you can keep or send")
    parser.add_argument(
        "--lang",
        choices=("en", "ar", "fr", "es", "pt", "de", "tr"),
        default="en",
        help="language of the HTML report (en, ar, fr, es, pt, de, tr)",
    )
    parser.add_argument(
        "--fail-on",
        choices=("critical", "high", "medium", "low"),
        help="exit non-zero when a finding at this severity or worse exists",
    )
    parser.add_argument("--fail-under", type=int, metavar="SCORE", help="exit non-zero below this score")
    parser.add_argument("--ignore", action="append", default=[], metavar="RULE",
                        help="skip a rule id (repeatable, or comma-separated)")
    parser.add_argument("--min-severity", choices=("critical", "high", "medium", "low"),
                        help="only report findings at this severity or worse")


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="wa-policy-check",
        description=(
            "Check a WhatsApp bot's flows, templates and copy against Meta's WhatsApp "
            "Business Messaging Policy, with the clause quoted for every finding. "
            "It also reads real traffic: point it at a Cloud API webhook log or a send log."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {report.VERSION}")
    sub = parser.add_subparsers(dest="command")

    check = sub.add_parser(
        "check",
        help="check a bot spec, Meta template JSON, a text file, or a message log",
    )
    check.add_argument(
        "path",
        help="a JSON bot spec, Meta's template JSON (one, a list, or the API's {\"data\": [...]}), "
        "a text file of message copy, a Cloud API webhook log, a send log, or - for stdin",
    )
    _output_flags(check)

    scan = sub.add_parser(
        "scan",
        help="read real traffic: a Cloud API webhook log or a send log",
    )
    scan.add_argument(
        "path",
        help="a Cloud API webhook log (JSON, JSONL or a list of payloads), a send log "
        "(JSONL or CSV), or - for stdin",
    )
    _output_flags(scan)

    fix = sub.add_parser("fix", help="write a corrected copy of the spec and list what is left")
    fix.add_argument("path", help="a JSON bot spec or Meta template JSON, or - for stdin")
    fix.add_argument("-o", "--output", metavar="FILE", help="where to write the fixed spec (default: stdout)")
    fix.add_argument("--json", action="store_true", help="print the change log as JSON")

    serve = sub.add_parser("serve", help="run the local web UI")
    serve.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    serve.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    serve.add_argument("--open", action="store_true", help="open a browser window")
    serve.add_argument("--verbose", action="store_true", help="log requests")
    serve.add_argument(
        "--webhook-log", metavar="FILE",
        help="also receive Meta's webhooks at /webhook into FILE and show them at /dashboard "
        "(needs WAPC_APP_SECRET and WAPC_VERIFY_TOKEN in the environment)",
    )

    appeal = sub.add_parser(
        "appeal",
        help="write the letter to send Meta when a number is already restricted",
    )
    appeal.add_argument("path", help="the bot spec or template JSON you checked, or - for stdin")
    appeal.add_argument("--number", default="", help="the restricted WhatsApp number, with country code")
    appeal.add_argument("--waba-id", default="", help="the WhatsApp Business Account ID")
    appeal.add_argument("--business", default="", help="the business name to sign with")
    appeal.add_argument("--email", default="", help="the contact email Meta should answer")
    appeal.add_argument("--restricted-on", default="", help="the date the restriction started")
    appeal.add_argument("--reason", default="", help="the reason Meta gave, if it gave one")
    appeal.add_argument("--lang", choices=("en", "ar", "fr", "es", "pt", "de", "tr"), default="en",
                        help="letter language")
    appeal.add_argument("-o", "--output", metavar="FILE", help="where to write the letter (default: stdout)")
    appeal.add_argument("--pdf", metavar="FILE", help="also write the letter as a PDF")
    appeal.add_argument("--min-severity", choices=("critical", "high", "medium", "low"),
                        help="only include findings at this severity or worse")
    appeal.add_argument("--ignore", action="append", default=[], metavar="RULE",
                        help="skip a rule id (repeatable)")

    bench = sub.add_parser(
        "bench",
        help="measure the template forecast against Meta's real decisions on your own templates",
    )
    bench.add_argument(
        "path",
        help="your template export from GET /<WABA_ID>/message_templates (with status, rejected_reason, "
        "category, previous_category), labelled JSONL rows, or - for stdin",
    )
    bench.add_argument("--events", metavar="FILE",
                       help="optional message_template_status_update webhook log for the same templates")
    bench.add_argument("--json", action="store_true", help="print machine-readable JSON")
    bench.add_argument("--markdown", action="store_true", help="print a Markdown summary")
    bench.add_argument("--min-recall", type=float, metavar="PCT",
                       help="exit non-zero when fewer than PCT%% of Meta's rejections were forecast")

    optouts = sub.add_parser("optouts", help="the suppression list: every number that asked to stop, from a log")
    optouts.add_argument("path", help="a webhook log or send log, or - for stdin")
    optouts.add_argument("-o", "--output", metavar="FILE", help="write the CSV here instead of printing it")
    optouts.add_argument("--json", action="store_true", help="print JSON, history included")
    optouts.add_argument("--history", action="store_true", help="include opt-outs that were later taken back")

    diff = sub.add_parser("diff", help="what changed between two runs: fixed, new and still open findings")
    diff.add_argument("before", help="the old spec, template file or log, or a JSON result from check --json")
    diff.add_argument("after", help="the new one, in any of the same forms")
    diff.add_argument("--json", action="store_true", help="print machine-readable JSON")
    diff.add_argument("--markdown", action="store_true", help="print a Markdown summary for a pull request")
    diff.add_argument("--fail-on", choices=("critical", "high", "medium", "low"),
                      help="exit 1 when the change adds a finding at this severity or worse")

    quiz = sub.add_parser(
        "quiz",
        help="no spec yet? answer 15 questions and get the full report (in the --lang language)",
    )
    quiz.add_argument("--answers", metavar="FILE", help="read the answers from a JSON file instead of asking")
    quiz.add_argument("--save-spec", metavar="FILE", help="also write the spec built from your answers")
    _output_flags(quiz)

    health = sub.add_parser(
        "health",
        help="read Meta's account webhooks (restrictions, bans, paused or red templates, category moves)",
    )
    health.add_argument("path", help="a saved webhook log (JSON or one payload per line), or - for stdin")
    health.add_argument("--json", action="store_true", help="print machine-readable JSON")
    health.add_argument("--fail-on", choices=("critical", "high", "medium"), default="critical",
                        help="exit 1 when an open alert is this bad or worse (default: critical)")

    sub.add_parser("rules", help="list every rule and the clause it enforces")

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)

    if args.command in (None, "serve"):
        from .server import serve

        if args.command == "serve" and args.open:
            webbrowser.open(f"http://{args.host}:{args.port}")
        from .receiver import ReceiverError

        try:
            serve(
                host=getattr(args, "host", os.environ.get("HOST", "127.0.0.1")),
                port=getattr(args, "port", int(os.environ.get("PORT", "8000"))),
                verbose=getattr(args, "verbose", False),
                webhook_log=getattr(args, "webhook_log", None) or os.environ.get("WAPC_WEBHOOK_LOG") or None,
            )
        except ReceiverError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        return 0

    if args.command == "rules":
        print(f"{len(RULES)} rules, checked against policy last updated {policy.POLICY_LAST_UPDATED}\n")
        for rule in RULES:
            clause = policy.get(rule.clause)
            print(f"  {rule.severity:<8} {rule.id:<24} {rule.title}")
            print(f"  {'':8} {'':24} {clause.section} -> {clause.link}")
        print(f"\n{len(TRAFFIC_RULES)} rules for real traffic (wapc scan)\n")
        for rule in TRAFFIC_RULES:
            clause = policy.get(rule.clause)
            print(f"  {rule.severity:<8} {rule.id:<24} {rule.title}")
            print(f"  {'':8} {'':24} {clause.section} -> {clause.link}")
        return 0

    if args.command == "fix":
        return _fix(args)

    if args.command == "appeal":
        return _appeal(args)

    if args.command == "bench":
        return _bench(args)

    if args.command == "health":
        return _health(args)

    if args.command == "quiz":
        return _quiz(args)

    if args.command == "diff":
        return _diff(args)

    if args.command == "optouts":
        return _optouts(args)

    # check or scan
    try:
        raw = sys.stdin.read() if args.path == "-" else Path(args.path).read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        print(f"error: no such file: {args.path}", file=sys.stderr)
        return 2
    except IsADirectoryError:
        print(f"error: {args.path} is a folder; pass a file", file=sys.stderr)
        return 2
    except UnicodeDecodeError:
        print(f"error: {args.path} is not a UTF-8 text file", file=sys.stderr)
        return 2

    source = "stdin" if args.path == "-" else args.path
    is_traffic = traffic.looks_like_traffic(raw)

    if args.command == "scan" and not is_traffic:
        print(
            "error: this does not look like a Cloud API webhook log or a send log. "
            "A webhook log is a JSON object with an 'entry' array (or a file of them, one per "
            "line); a send log is one JSON object per line with 'ts' and 'to'.",
            file=sys.stderr,
        )
        return 2

    ignore = [part for item in args.ignore for part in item.split(",")]

    if is_traffic:
        try:
            log = traffic.loads(raw, source=source)
        except traffic.TrafficError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        if args.command == "check":
            print(
                f"note: {source} is a message log, so this run reads it as traffic "
                f"({len(log.events):,} events). Use `wapc scan` to say so explicitly.",
                file=sys.stderr,
            )
        result = engine.check_traffic(log, ignore=ignore, min_severity=args.min_severity)
        return _emit(result, args)

    try:
        bot = _bot_from_text(raw, source)
    except model.SpecError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = engine.check(bot, ignore=ignore, min_severity=args.min_severity)
    return _emit(result, args)


def _bot_from_text(raw: str, source: str) -> model.Bot:
    if model.looks_like_template_csv(raw):
        return model.Bot.from_dict(model.templates_from_csv(raw), source=source)
    if raw.lstrip()[:1] in {"{", "["}:
        try:
            return model.Bot.from_dict(json.loads(raw), source=source)
        except json.JSONDecodeError as exc:
            raise model.SpecError(
                f"{source} is not valid JSON: {exc.msg} at line {exc.lineno}, column {exc.colno}"
            ) from exc
    return model.Bot.from_text(raw, source=source)


def _emit(result, args: argparse.Namespace) -> int:
    if args.json:
        print(report.to_json(result))
    elif args.markdown:
        print(report.to_markdown_summary(result))
    else:
        print(report.to_text(result))

    if args.html:
        out = Path(args.html)
        out.write_text(report.to_html(result, lang=args.lang), encoding="utf-8")
        print(f"\nHTML report written to {out}", file=sys.stderr)
    if args.sarif:
        out = Path(args.sarif)
        out.write_text(report.to_sarif(result), encoding="utf-8")
        print(f"SARIF written to {out}", file=sys.stderr)
    if args.pdf:
        out = Path(args.pdf)
        out.write_bytes(pdf.render_report(result, lang=args.lang))
        print(f"PDF report written to {out}", file=sys.stderr)

    if args.fail_on:
        threshold = SEVERITY_ORDER[args.fail_on]
        if any(SEVERITY_ORDER[finding.severity] <= threshold for finding in result.findings):
            return 1
    if args.fail_under is not None and result.score < args.fail_under:
        return 1
    return 0


def _appeal(args: argparse.Namespace) -> int:
    from . import appeal as appeal_mod

    try:
        bot = _load(args.path)
    except model.SpecError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = engine.check(bot, ignore=_ignore(args), min_severity=args.min_severity)
    details = appeal_mod.AppealDetails(
        number=args.number,
        waba_id=args.waba_id,
        business=args.business or bot.business_name,
        contact_email=args.email,
        restricted_on=args.restricted_on,
        restriction_reason=args.reason,
        channel=bot.channel,
    )
    letter = appeal_mod.build(result, details, lang=args.lang)
    if args.output:
        Path(args.output).write_text(letter, encoding="utf-8")
        print(f"letter written to {args.output}", file=sys.stderr)
    else:
        print(letter)
    if args.pdf:
        Path(args.pdf).write_bytes(appeal_mod.render_pdf(result, details, lang=args.lang))
        print(f"PDF letter written to {args.pdf}", file=sys.stderr)
    return 0


def _ignore(args: argparse.Namespace) -> list[str]:
    out: list[str] = []
    for item in getattr(args, "ignore", []) or []:
        out.extend(part.strip() for part in item.split(",") if part.strip())
    return out


def _load(path: str) -> model.Bot:
    if path == "-":
        return _bot_from_text(sys.stdin.read(), "stdin")
    return model.load(path)


def _fix(args: argparse.Namespace) -> int:
    try:
        raw = sys.stdin.read() if args.path == "-" else Path(args.path).read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        print(f"error: no such file: {args.path}", file=sys.stderr)
        return 2
    except (IsADirectoryError, UnicodeDecodeError):
        print(f"error: {args.path} is not a readable text file", file=sys.stderr)
        return 2
    if traffic.looks_like_traffic(raw):
        print("error: fix works on a bot spec or template JSON; use `wapc scan` for a message log",
              file=sys.stderr)
        return 2
    sheet = model.looks_like_template_csv(raw)
    try:
        spec = model.templates_from_csv(raw) if sheet else json.loads(raw)
        result = fixer.fix(spec)
    except json.JSONDecodeError as exc:
        print(f"error: fix needs a JSON spec: {exc.msg} at line {exc.lineno}", file=sys.stderr)
        return 2
    except model.SpecError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    # A sheet goes back as a sheet, so it can be opened in the spreadsheet it came from.
    fixed = model.templates_to_csv(result.spec) if sheet else json.dumps(result.spec, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        Path(args.output).write_text(fixed, encoding="utf-8")
    log = sys.stderr if not args.output and not args.json else sys.stdout
    if args.json:
        print(json.dumps({k: v for k, v in result.to_dict().items() if k != "spec" or not args.output},
                         indent=2, ensure_ascii=False))
    else:
        if not args.output:
            print(fixed, end="")
        print(f"score {result.before.score} -> {result.after.score}", file=log)
        for line in result.changes:
            print(f"  fixed:  {line}", file=log)
        for line in result.manual:
            print(f"  manual: {line}", file=log)
        if args.output:
            print(f"fixed spec written to {args.output}", file=log)
    return 0



def _bench(args: argparse.Namespace) -> int:
    from . import bench as bench_mod

    try:
        if args.path == "-":
            result = bench_mod.run(sys.stdin.read(), source="stdin",
                                   extra_text=Path(args.events).read_text(encoding="utf-8-sig") if args.events else None)
        else:
            result = bench_mod.load(args.path, args.events)
    except (bench_mod.BenchError, OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(bench_mod.to_json(result))
    elif args.markdown:
        print(bench_mod.to_markdown(result))
    else:
        print(bench_mod.to_text(result))
    if args.min_recall is not None and (result.recall or 0) * 100 < args.min_recall:
        return 1
    return 0


def _health(args: argparse.Namespace) -> int:
    from . import health as health_mod

    try:
        if args.path == "-":
            result = health_mod.run(sys.stdin.read(), source="stdin")
        else:
            result = health_mod.load(args.path)
    except (health_mod.HealthError, OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(health_mod.to_json(result) if args.json else health_mod.to_text(result))
    limit = health_mod.SEVERITY_ORDER[args.fail_on]
    return 1 if any(health_mod.SEVERITY_ORDER[a.severity] <= limit for a in result.active) else 0


def _quiz(args: argparse.Namespace) -> int:
    from . import quiz as quiz_mod

    try:
        if args.answers:
            answers = json.loads(Path(args.answers).read_text(encoding="utf-8-sig"))
        else:
            if not sys.stdin.isatty():
                print("error: pass --answers FILE, or run this in a terminal to answer the questions",
                      file=sys.stderr)
                return 2
            answers = quiz_mod.ask(lang=args.lang)
        spec = quiz_mod.build_spec(answers)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, quiz_mod.QuizError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.save_spec:
        Path(args.save_spec).write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"spec written to {args.save_spec}", file=sys.stderr)
    ignore = [part for item in args.ignore for part in item.split(",")]
    bot = model.Bot.from_dict(spec, source="questionnaire")
    return _emit(engine.check(bot, ignore=ignore, min_severity=args.min_severity), args)


def _diff(args: argparse.Namespace) -> int:
    from . import diff as diff_mod

    try:
        result = diff_mod.compare(diff_mod.result_from_path(args.before), diff_mod.result_from_path(args.after))
    except diff_mod.DiffError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    elif args.markdown:
        print(diff_mod.to_markdown(result))
    else:
        print(diff_mod.to_text(result))
    if args.fail_on:
        limit = diff_mod.SEVERITY_ORDER[args.fail_on]
        if any(diff_mod.SEVERITY_ORDER.get(str(f.get("severity")), 9) <= limit for f in result.new):
            return 1
    return 0



def _optouts(args: argparse.Namespace) -> int:
    from . import optouts as optouts_mod

    try:
        raw = sys.stdin.read() if args.path == "-" else Path(args.path).read_text(encoding="utf-8-sig")
        records = optouts_mod.collect(raw)
    except (OSError, UnicodeDecodeError, optouts_mod.OptOutError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    current = optouts_mod.suppression(records)
    if args.json:
        print(json.dumps({"suppress": [r.to_dict() for r in current], "history": [r.to_dict() for r in records]},
                         ensure_ascii=False, indent=2))
        return 0
    sheet = optouts_mod.to_csv(records if args.history else current)
    if args.output:
        Path(args.output).write_text(sheet, encoding="utf-8")
        print(f"{len(current)} number(s) to suppress written to {args.output}", file=sys.stderr)
    else:
        print(sheet, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
