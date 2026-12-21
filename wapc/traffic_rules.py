"""Rules that read real traffic instead of a description of it.

Same contract as `wapc.rules`: every finding names a clause, quotes it through
the report, and carries a fix the owner can act on. The difference is the
evidence: these findings come from messages that were actually sent, with
timestamps and Meta's own error codes.
"""

from __future__ import annotations

from datetime import datetime

from .model import Bot
from .rules import Finding, Rule
from .traffic import ERROR_NOTES, Event, Traffic, mask


def _log(bot: Bot) -> Traffic:
    """The log the engine attached for this run."""
    log = bot.extra.get("traffic_log")
    if not isinstance(log, Traffic):
        raise RuntimeError("traffic rules need a traffic log; run them through engine.check_traffic")
    return log


def _n(count: int, word: str, plural: str | None = None) -> str:
    return f"{count:,} {word if count == 1 else (plural or word + 's')}"


def _when(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%d %H:%M UTC")


def _examples(events: list[Event], limit: int = 3) -> str:
    lines = []
    for event in events[:limit]:
        label = mask(event.number)
        if event.template:
            label += f' template "{event.template}"'
        lines.append(f"{_when(event.ts)} to {label}")
    return "; ".join(lines)


def rule_window_violations(bot: Bot) -> list[Finding]:
    traffic = _log(bot)
    violations = traffic.window_violations()
    unknown = traffic.window_unknown()
    if not violations:
        return []
    no_history = [event for event, previous in violations if previous is None]
    late = [(event, previous) for event, previous in violations if previous is not None]
    worst_gap = ""
    if late:
        event, previous = max(late, key=lambda pair: pair[0].ts - pair[1].ts)
        gap = event.ts - previous.ts
        worst_gap = (
            f" The longest gap was {gap.days}d {gap.seconds // 3600}h: "
            f"{_when(event.ts)} to {mask(event.number)}, after an inbound message at "
            f"{_when(previous.ts)}."
        )
    numbers = {event.number for event, _ in violations}
    evidence = (
        f"{_n(len(violations), 'free-form send')} with no inbound message from that number in "
        f"the previous 24 hours, across {_n(len(numbers), 'number')}."
    )
    if no_history:
        evidence += (
            f" {_n(len(no_history), 'send')} went to numbers that never wrote to you in this log."
        )
    evidence += f" Examples: {_examples([event for event, _ in violations])}.{worst_gap}"
    return [
        Finding(
            rule_id="traffic_window_violation",
            title="Free-form messages sent after the 24-hour window had closed",
            severity="critical",
            clause="24h_window",
            location=f"traffic log ({_n(len(violations), 'send')})",
            evidence=evidence,
            fix=(
                "Every one of these should have been an approved template. Move the copy into a "
                "template and send that, or hold the message until the customer writes again. If "
                "you reply from a webhook handler, check the timestamp of the last inbound message "
                "for that number before sending anything that is not a template."
            ),
            note=(
                "Computed from the log: each free-form send is compared with the last inbound "
                "message from the same number. Sends in the first 24 hours of the log are only "
                "counted when the customer's earlier message is in the file, because the export "
                "may have started mid-conversation"
                + (f"; {_n(len(unknown), 'send')} in that stretch could not be judged." if unknown else ".")
            ),
        )
    ]


def rule_reengagement_errors(bot: Bot) -> list[Finding]:
    traffic = _log(bot)
    failed = [event for event in traffic.events if event.error_code == 131047]
    if not failed:
        return []
    return [
        Finding(
            rule_id="traffic_reengagement",
            title="Meta rejected sends as re-engagement messages",
            severity="critical",
            clause="24h_window",
            location=f"traffic log ({_n(len(failed), 'failed send')})",
            evidence=(
                f"Error 131047 came back {_n(len(failed), 'time')} ({ERROR_NOTES[131047]}). "
                f"Examples: {_examples(failed)}."
            ),
            fix=(
                "A 131047 is Meta telling you the send was free-form and the window was closed. "
                "Nothing was delivered, but the attempts count against your quality. Replace each "
                "of these sends with a template, and add a guard that refuses a non-template send "
                "when the last inbound message is older than 24 hours."
            ),
            note="This is Meta's own error code in your log, not our inference from timestamps.",
        )
    ]


def rule_opt_out_ignored(bot: Bot) -> list[Finding]:
    traffic = _log(bot)
    sends = traffic.sends_after_opt_out()
    if not sends:
        return []
    opt_outs = traffic.opt_outs()
    numbers = {event.number for event in sends}
    first = min(opt_outs[number] for number in numbers if number in opt_outs)
    return [
        Finding(
            rule_id="traffic_opt_out_ignored",
            title="Messages kept going out after the customer asked to stop",
            severity="critical",
            clause="opt_out",
            location=f"traffic log ({_n(len(sends), 'send')} to {_n(len(numbers), 'number')})",
            evidence=(
                f"{_n(len(sends), 'outbound message')} after the customer's opt-out, to "
                f"{_n(len(numbers), 'number')}. The earliest opt-out in the log was "
                f"{_when(first)}. Examples: {_examples(sends)}."
            ),
            fix=(
                "Suppress a number the moment it writes STOP, before the next campaign runs, not "
                "at the next import. One confirmation message inside five minutes is expected; "
                "anything after that is a policy breach. Put the suppression where your audiences "
                "are built, so a new campaign cannot pick the number up again."
            ),
            note="A single confirmation message within five minutes of the opt-out is not counted.",
        )
    ]


def rule_repeat_without_reply(bot: Bot) -> list[Finding]:
    traffic = _log(bot)
    repeats = traffic.repeat_without_reply()
    if not repeats:
        return []
    total = sum(repeats.values())
    worst = sorted(repeats.items(), key=lambda item: item[1], reverse=True)[:3]
    examples = ", ".join(f"{mask(number)} ({count} messages)" for number, count in worst)
    return [
        Finding(
            rule_id="traffic_repeat_no_reply",
            title="The same numbers were messaged repeatedly and never answered",
            severity="medium",
            clause="guidelines_spam",
            location=f"traffic log ({_n(len(repeats), 'number')})",
            evidence=(
                f"{_n(len(repeats), 'number')} received five or more messages and never sent one "
                f"in this log: {_n(total, 'message')} in total. Heaviest: {examples}."
            ),
            fix=(
                "Cap how many messages a number can receive without a reply, and stop at the cap. "
                "Repeated one-way contact is what turns into blocks and reports, and blocks are "
                "what moves your quality rating."
            ),
        )
    ]


def rule_cold_audience(bot: Bot) -> list[Finding]:
    traffic = _log(bot)
    cold, marketing = traffic.cold_recipients()
    if len(marketing) < 20 or not cold:
        return []
    share = len(cold) / len(marketing)
    if share < 0.5:
        return []
    return [
        Finding(
            rule_id="traffic_cold_audience",
            title="Most marketing recipients have never written to you",
            severity="medium",
            clause="opt_in",
            location=f"traffic log ({len(cold)} of {len(marketing)} recipients)",
            evidence=(
                f"{len(cold)} of {len(marketing)} marketing template recipients ({share:.0%}) "
                f"have no inbound message anywhere in this log. Examples: "
                f"{', '.join(mask(number) for number in cold[:3])}."
            ),
            fix=(
                "Check where those numbers came from before the next campaign. If the consent was "
                "collected somewhere else, keep the proof with the number; if you cannot, send one "
                "re-confirmation template and drop the numbers that do not answer."
            ),
            note=(
                "A log covering only recent weeks will make an old, well-consented list look cold. "
                "Read this as a question about the source, not a verdict."
            ),
        )
    ]


def rule_undeliverable(bot: Bot) -> list[Finding]:
    traffic = _log(bot)
    # Count messages, not receipts: one message can have sent, delivered and read statuses.
    sends = traffic.sends
    if not sends:
        return []
    failed_ids: dict[str, Event] = {}
    for event in traffic.events:
        if event.error_code == 131026:
            failed_ids.setdefault(event.message_id or f"{event.number}@{event.ts}", event)
    undeliverable = sorted(failed_ids.values(), key=lambda event: event.ts)
    if len(undeliverable) < 5:
        return []
    share = len(undeliverable) / max(len(sends), len(undeliverable))
    if share < 0.10:
        return []
    statuses = sends
    return [
        Finding(
            rule_id="traffic_undeliverable",
            title="A large share of sends went to numbers that are not on WhatsApp",
            severity="medium",
            clause="opt_in",
            location=f"traffic log ({len(undeliverable)} of {len(statuses)} messages)",
            evidence=(
                f"{len(undeliverable)} of {len(statuses)} messages ({share:.0%}) came back as "
                f"error 131026, {ERROR_NOTES[131026]}. Examples: {_examples(undeliverable)}."
            ),
            fix=(
                "A share this high usually means numbers that were not collected on WhatsApp. "
                "Validate numbers when you collect them, drop the ones that keep failing, and "
                "treat the rest as unconfirmed until they reply."
            ),
            note=(
                "Meta also returns 131026 when the person has not accepted WhatsApp's latest "
                "terms or runs an outdated app, so a few of these are normal."
            ),
        )
    ]


def rule_rate_limits(bot: Bot) -> list[Finding]:
    traffic = _log(bot)
    limited = [
        event for event in traffic.events if event.error_code in {130429, 131056, 131048}
    ]
    if not limited:
        return []
    codes = sorted({event.error_code for event in limited})
    notes = "; ".join(f"{code}: {ERROR_NOTES.get(code, '')}" for code in codes)
    return [
        Finding(
            rule_id="traffic_rate_limit",
            title="Sends are hitting WhatsApp's rate limits",
            severity="medium",
            clause="bulk_messaging",
            location=f"traffic log ({_n(len(limited), 'failed send')})",
            evidence=(
                f"{_n(len(limited), 'send')} failed on a rate limit ({notes}). "
                f"Examples: {_examples(limited)}."
            ),
            fix=(
                "Slow down and spread the batch. Pair limits are per number: one message at a "
                "time to the same recipient, with a gap. Throughput limits are per account and "
                "scale with your quality rating, so a burst that trips them also slows the ramp "
                "you were trying to build."
            ),
        )
    ]


def rule_policy_block(bot: Bot) -> list[Finding]:
    traffic = _log(bot)
    blocked = [event for event in traffic.events if event.error_code == 368]
    if not blocked:
        return []
    return [
        Finding(
            rule_id="traffic_policy_block",
            title="An account-level policy block appears in the log",
            severity="critical",
            clause="enforcement",
            location=f"traffic log ({_n(len(blocked), 'failed send')})",
            evidence=(
                f"{_n(len(blocked), 'send')} failed with error 368 ({ERROR_NOTES[368]}). "
                f"Examples: {_examples(blocked)}."
            ),
            fix=(
                "Stop sending and check the account in WhatsApp Manager before anything else. A "
                "368 means Meta restricted or disabled the business account for a policy "
                "violation; WhatsApp Manager shows which one and whether you can request a review."
            ),
        )
    ]


def rule_marketing_opt_out(bot: Bot) -> list[Finding]:
    traffic = _log(bot)
    refused = traffic.marketing_opt_out_errors()
    if not refused:
        return []
    numbers = {event.number for event in refused}
    return [
        Finding(
            rule_id="traffic_marketing_opt_out",
            title="Marketing kept going to people who turned it off in WhatsApp",
            severity="high",
            clause="opt_out",
            location=f"traffic log ({_n(len(refused), 'failed send')} to {_n(len(numbers), 'number')})",
            evidence=(
                f"Error 131050 came back {_n(len(refused), 'time')} ({ERROR_NOTES[131050]}). "
                f"Examples: {_examples(refused)}."
            ),
            fix=(
                "Treat a 131050 exactly like a STOP: suppress the number in every marketing "
                "audience the moment the error comes back. People can switch your marketing off "
                "from inside WhatsApp without ever writing to you, so this error is the only "
                "signal you get."
            ),
        )
    ]


def rule_frequency_cap(bot: Bot) -> list[Finding]:
    traffic = _log(bot)
    capped = [event for event in traffic.events if event.error_code == 131049]
    if len(capped) < 3:
        return []
    return [
        Finding(
            rule_id="traffic_frequency_cap",
            title="Meta held back marketing messages to protect engagement",
            severity="medium",
            clause="enforcement",
            location=f"traffic log ({_n(len(capped), 'failed send')})",
            evidence=(
                f"Error 131049 came back {_n(len(capped), 'time')} ({ERROR_NOTES[131049]}). "
                f"Examples: {_examples(capped)}."
            ),
            fix=(
                "These people are getting more marketing than they engage with, from you and "
                "others. Do not retry right away; send less often to the people who did not read "
                "the last campaign, and make the next one worth opening."
            ),
        )
    ]


def rule_template_errors(bot: Bot) -> list[Finding]:
    traffic = _log(bot)
    codes = {132007, 132015, 132016}
    failed = [event for event in traffic.events if event.error_code in codes]
    if not failed:
        return []
    seen = sorted({event.error_code for event in failed})
    notes = "; ".join(f"{code}: {ERROR_NOTES[code]}" for code in seen)
    return [
        Finding(
            rule_id="traffic_template_errors",
            title="Templates were refused for quality or policy",
            severity="high",
            clause="template_purpose",
            location=f"traffic log ({_n(len(failed), 'failed send')})",
            evidence=f"{_n(len(failed), 'send')} failed ({notes}). Examples: {_examples(failed)}.",
            fix=(
                "Open the template in WhatsApp Manager. A paused template recovers only when "
                "recipients stop blocking and reporting it, so fix who it goes to and how often "
                "before resubmitting; a disabled one has to be replaced; a policy refusal needs "
                "the copy changed, and `wapc check` on the template shows what to change."
            ),
        )
    ]


TRAFFIC_RULES: tuple[Rule, ...] = (
    Rule("traffic_window_violation", "Traffic: 24-hour window", "critical", "24h_window", rule_window_violations),
    Rule("traffic_reengagement", "Traffic: re-engagement errors", "critical", "24h_window", rule_reengagement_errors),
    Rule("traffic_opt_out_ignored", "Traffic: opt-out ignored", "critical", "opt_out", rule_opt_out_ignored),
    Rule("traffic_policy_block", "Traffic: account block", "critical", "enforcement", rule_policy_block),
    Rule("traffic_repeat_no_reply", "Traffic: repeated one-way contact", "medium", "guidelines_spam", rule_repeat_without_reply),
    Rule("traffic_cold_audience", "Traffic: cold marketing list", "medium", "opt_in", rule_cold_audience),
    Rule("traffic_undeliverable", "Traffic: dead numbers", "medium", "opt_in", rule_undeliverable),
    Rule("traffic_rate_limit", "Traffic: rate limits", "medium", "bulk_messaging", rule_rate_limits),
    Rule("traffic_marketing_opt_out", "Traffic: marketing turned off", "high", "opt_out", rule_marketing_opt_out),
    Rule("traffic_template_errors", "Traffic: template refused", "high", "template_purpose", rule_template_errors),
    Rule("traffic_frequency_cap", "Traffic: marketing frequency cap", "medium", "enforcement", rule_frequency_cap),
)
