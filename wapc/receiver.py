"""Receive Meta's webhooks yourself, and watch the account from a page.

Paid dashboards are mostly this: a webhook endpoint, a log, and a page that reads it.
`wapc serve --webhook-log FILE` adds the three to the local server:

- `GET /webhook` answers Meta's subscription check (hub.mode, hub.verify_token,
  hub.challenge) when the token matches WAPC_VERIFY_TOKEN;
- `POST /webhook` checks Meta's X-Hub-Signature-256 against WAPC_APP_SECRET and
  appends the payload, one JSON object per line, to FILE;
- `GET /dashboard` reads FILE back: account health (restrictions, bans, paused
  or red templates, category moves) and the traffic rules on the messages.

The secrets come from the environment only, never from the command line, so they
stay out of shell history and process lists. The dashboard is open to the machine
itself; anyone else needs WAPC_DASHBOARD_TOKEN in the address. Nothing is sent
anywhere: the log stays on the disk you point it at.
"""

from __future__ import annotations

import hashlib
import hmac
import html
import json
import os
import re
import threading
from dataclasses import dataclass
from pathlib import Path

MAX_LOG_BYTES = int(os.environ.get("WAPC_WEBHOOK_MAX_MB", "100")) * 1_000_000
READ_TAIL_BYTES = 20_000_000
_CHALLENGE = re.compile(r"^[A-Za-z0-9_\-.]{1,128}$")
_LOCK = threading.Lock()


class ReceiverError(ValueError):
    """The receiver is not set up correctly."""


@dataclass
class Config:
    log_path: Path
    app_secret: str
    verify_token: str
    dashboard_token: str = ""

    @classmethod
    def from_env(cls, log_path: str) -> "Config":
        secret = os.environ.get("WAPC_APP_SECRET", "")
        token = os.environ.get("WAPC_VERIFY_TOKEN", "")
        if not secret or not token:
            raise ReceiverError(
                "set WAPC_APP_SECRET (your Meta app secret) and WAPC_VERIFY_TOKEN (any string you also give "
                "Meta) in the environment before turning on the webhook receiver"
            )
        path = Path(log_path)
        if path.exists() and path.is_dir():
            raise ReceiverError(f"{path} is a folder; pass a file for the webhook log")
        path.parent.mkdir(parents=True, exist_ok=True)
        return cls(log_path=path, app_secret=secret, verify_token=token,
                   dashboard_token=os.environ.get("WAPC_DASHBOARD_TOKEN", ""))


def verify_subscription(config: Config, query: dict[str, list[str]]) -> str | None:
    """The challenge to echo back, or None when the check fails."""
    mode = (query.get("hub.mode") or [""])[0]
    token = (query.get("hub.verify_token") or [""])[0]
    challenge = (query.get("hub.challenge") or [""])[0]
    if mode != "subscribe" or not _CHALLENGE.match(challenge):
        return None
    if not hmac.compare_digest(token.encode(), config.verify_token.encode()):
        return None
    return challenge


def signature_ok(config: Config, body: bytes, header: str) -> bool:
    """Meta signs the raw body with the app secret: X-Hub-Signature-256: sha256=<hex>."""
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(config.app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(header[7:].strip().lower(), expected)


def append(config: Config, body: bytes) -> tuple[int, str]:
    """(status, message) after storing one payload."""
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 400, "not JSON"
    if not isinstance(data, dict):
        return 400, "not a webhook payload"
    line = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
    with _LOCK:
        size = config.log_path.stat().st_size if config.log_path.exists() else 0
        if size + len(line) > MAX_LOG_BYTES:
            # Answer 200 so Meta does not retry for days; the dashboard says the log is full.
            return 200, "log full"
        with config.log_path.open("a", encoding="utf-8") as handle:
            handle.write(line)
    return 200, "ok"


def dashboard_allowed(config: Config, client: str, query: dict[str, list[str]]) -> bool:
    if config.dashboard_token:
        given = (query.get("token") or [""])[0]
        return hmac.compare_digest(given.encode(), config.dashboard_token.encode())
    return client in {"127.0.0.1", "::1"}


def _tail(path: Path) -> str:
    if not path.exists():
        return ""
    size = path.stat().st_size
    with path.open("rb") as handle:
        if size > READ_TAIL_BYTES:
            handle.seek(size - READ_TAIL_BYTES)
            handle.readline()  # drop the partial first line
        return handle.read().decode("utf-8", "replace")


def dashboard(config: Config) -> str:
    from . import engine, health, report, traffic

    text = _tail(config.log_path)
    sections = []
    lines = text.count("\n")
    full = config.log_path.exists() and config.log_path.stat().st_size >= MAX_LOG_BYTES * 0.98
    head = f"{lines:,} payloads in {html.escape(str(config.log_path))}" + (" (the log is full; new payloads are dropped)" if full else "")
    if not text.strip():
        sections.append("<p>No webhooks yet. Point the callback URL in your Meta app at /webhook on this server.</p>")
    else:
        try:
            reading = health.run(text, source=str(config.log_path))
            sections.append(f"<h2>Account health</h2><pre>{html.escape(health.to_text(reading))}</pre>")
        except health.HealthError:
            sections.append("<h2>Account health</h2><p>No account or template events in the log yet.</p>")
        try:
            log = traffic.loads(text, source=str(config.log_path))
            result = engine.check_traffic(log)
            sections.append(f"<h2>Traffic</h2><pre>{html.escape(report.to_text(result))}</pre>")
        except traffic.TrafficError:
            sections.append("<h2>Traffic</h2><p>No messages in the log yet.</p>")
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta http-equiv="refresh" content="60"><title>wa-policy-check: live dashboard</title>'
        "<style>body{font:15px/1.5 -apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;background:#fbfbfc;color:#101828}"
        ".wrap{max-width:1040px;margin:0 auto;padding:24px 20px}pre{white-space:pre-wrap;background:#fff;"
        "border:1px solid #e4e7ec;border-radius:10px;padding:12px;font-size:13px}</style></head>"
        f'<body><div class="wrap"><h1>Live dashboard</h1><p>{head}. The page reloads every minute.</p>'
        f"{''.join(sections)}</div></body></html>"
    )
