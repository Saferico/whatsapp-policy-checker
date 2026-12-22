"""A model of where the account is heading: quality rating and messaging limit.

This is a model, not a verdict. Meta decides both numbers, from signals the tool
cannot see (delivery receipts, read rates, per-conversation feedback, account
history). What the tool can see is the traffic log: who was messaged, what came
back, and which error codes Meta returned. That is enough to say which way the
account is moving and why, in the same terms Meta uses.

The tiers are Meta's current ones, read on 2026-12-20 from
https://developers.facebook.com/docs/whatsapp/messaging-limits : a new business
portfolio starts at 250 unique recipients per 30 days and climbs to 2,000,
10,000, 100,000, then unlimited as it meets the automatic scaling criteria.
"""

from __future__ import annotations

from dataclasses import dataclass, field

LIMITS_URL = "https://developers.facebook.com/docs/whatsapp/messaging-limits"
TIERS = ("250", "2,000", "10,000", "100,000", "unlimited")

# Error codes that mean Meta itself is holding messages back, from
# https://developers.facebook.com/documentation/business-messaging/whatsapp/support/error-codes
THROTTLE_CODES = {
    "131049": "Meta did not deliver a marketing message because this person has not engaged recently",
    "131047": "Re-engagement: more than 24 hours since the person's last message",
    "131026": "Message undeliverable: the number cannot receive it",
    "131056": "Pair rate limit: too many messages to the same number",
    "130429": "Cloud API rate limit reached",
}


@dataclass
class RiskModel:
    quality: str  # green | yellow | red
    limit: str  # one of TIERS
    direction: str  # improving | stable | worsening
    drivers: list[tuple[str, str]] = field(default_factory=list)
    next_tier_note: str = ""
    caveat: str = (
        "Model, not a Meta verdict. Meta sets the quality rating and the messaging limit from signals "
        "this tool cannot see. Use the direction and the drivers to decide what to change, and read the "
        "real numbers in WhatsApp Manager."
    )

    def to_dict(self) -> dict:
        return {
            "quality": self.quality,
            "limit": self.limit,
            "direction": self.direction,
            "drivers": [{"signal": name, "reading": text} for name, text in self.drivers],
            "next_tier_note": self.next_tier_note,
            "caveat": self.caveat,
            "limits_url": LIMITS_URL,
            "kind": "model",
        }


def _pct(part: float, whole: float) -> float:
    return (100.0 * part / whole) if whole else 0.0


def assess(summary: dict) -> RiskModel:
    """Read a traffic summary and say which way the account is moving."""
    # A webhook log has no typed sends, only receipts; messages_out counts each message once.
    sends = max(1, int(summary.get("typed_sends") or 0), int(summary.get("messages_out") or 0))
    recipients = int(summary.get("recipients") or 0)
    opt_outs = int(summary.get("opt_outs") or 0)
    after_opt_out = int(summary.get("sends_after_opt_out") or 0)
    window_violations = int(summary.get("window_violations") or 0)
    cold = int(summary.get("marketing_recipients_never_wrote_in") or 0)
    marketing = int(summary.get("marketing_recipients") or 0)
    errors = {str(code): int(count) for code, count in (summary.get("errors") or {}).items()}
    throttled = sum(count for code, count in errors.items() if code in THROTTLE_CODES)

    drivers: list[tuple[str, str]] = []
    red = 0
    yellow = 0

    if after_opt_out:
        red += 1
        drivers.append(("opt-out ignored", f"{after_opt_out:,} message(s) sent after the person asked to stop"))
    if window_violations:
        red += 1
        drivers.append(("24-hour window", f"{window_violations:,} free-form send(s) outside the window"))
    if errors.get("131049"):
        # Meta's per-person marketing cap: a sign of low engagement, not an enforcement
        # action, so it moves the model to yellow rather than red.
        yellow += 1
        drivers.append(("frequency cap", f"{errors['131049']:,} marketing message(s) Meta held back for low engagement"))
    if errors.get("131047"):
        yellow += 1
        drivers.append(("re-engagement", f"{errors['131047']:,} message(s) sent more than 24 hours after the last reply"))

    opt_out_rate = _pct(opt_outs, recipients)
    if opt_out_rate >= 2.0:
        red += 1
        drivers.append(("opt-out rate", f"{opt_out_rate:.1f}% of the people messaged asked to stop"))
    elif opt_out_rate >= 0.5:
        yellow += 1
        drivers.append(("opt-out rate", f"{opt_out_rate:.1f}% of the people messaged asked to stop"))

    cold_rate = _pct(cold, marketing)
    if marketing and cold_rate >= 60.0:
        red += 1
        drivers.append(("cold audience", f"{cold_rate:.0f}% of the marketing list had never written in"))
    elif marketing and cold_rate >= 30.0:
        yellow += 1
        drivers.append(("cold audience", f"{cold_rate:.0f}% of the marketing list had never written in"))

    if throttled and not errors.get("131049"):
        yellow += 1
        drivers.append(("Meta throttling", f"{throttled:,} message(s) held or refused by Meta's own limits"))

    inbound = int(summary.get("messages_in") or 0)
    reply_rate = _pct(inbound, sends)
    if sends >= 20 and "messages_in" in summary:
        if reply_rate < 5.0:
            yellow += 1
            drivers.append(("reply rate", f"{reply_rate:.1f}% of sends got a reply back; low engagement is what the quality rating tracks"))
        elif reply_rate >= 25.0:
            drivers.append(("reply rate", f"{reply_rate:.1f}% of sends got a reply back, which supports the rating"))

    if red:
        quality = "red"
    elif yellow:
        quality = "yellow"
    else:
        quality = "green"

    if quality == "green":
        limit = TIERS[min(len(TIERS) - 1, 2 if recipients >= 10_000 else 1 if recipients >= 2_000 else 0)]
    elif quality == "yellow":
        limit = TIERS[1] if recipients >= 2_000 else TIERS[0]
    else:
        limit = TIERS[0]

    direction = "stable"
    if red or yellow:
        direction = "worsening"
    elif opt_outs == 0 and window_violations == 0 and not throttled and recipients:
        direction = "improving"

    next_note = (
        f"Meta's ladder runs {' -> '.join(TIERS)} unique recipients per 30 days. "
        "The limit moves on Meta's own scaling review, not on this report."
    )
    if quality == "red":
        next_note += " While the drivers above are present, expect the limit to fall rather than climb."
    return RiskModel(quality=quality, limit=limit, direction=direction, drivers=drivers, next_tier_note=next_note)
