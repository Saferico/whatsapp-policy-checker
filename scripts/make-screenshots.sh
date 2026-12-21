#!/usr/bin/env bash
# Regenerate docs/*.png from a real run of the tool.
# Needs google-chrome (or chromium) on PATH. No network, no external services.
set -euo pipefail
cd "$(dirname "$0")/.."

CHROME="${CHROME:-google-chrome}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

shoot() { # shoot <html> <png> <width> <height>
  "$CHROME" --headless=new --no-sandbox --disable-gpu --hide-scrollbars \
    --force-device-scale-factor=2 --window-size="$3,$4" \
    --screenshot="$2" "file://$1" >/dev/null 2>&1
}

# 1. The web UI, with the sample bot loaded.
python3 - "$TMP" <<'PY'
import sys
from pathlib import Path
from wapc.server import form_page
Path(sys.argv[1], "form.html").write_text(form_page(), encoding="utf-8")
PY
shoot "$TMP/form.html" docs/screenshot-web-ui.png 1180 880

# 2. The report for the sample bot.
python3 -m wapc check samples/nile-home-bot.json --html "$TMP/report.html" >/dev/null
shoot "$TMP/report.html" docs/screenshot-report.png 1180 1000

# 3. One finding in full: the clause, its link, and the fix.
python3 - "$TMP" <<'PY'
import sys
from pathlib import Path
from wapc import engine, model, report
result = engine.check(model.load("samples/nile-home-bot.json"))
page = report.to_html(result)
marker = '<section class="finding">'
head = page.split(marker)[0]
cards = [marker + chunk for chunk in page.split(marker)[1:]]
picked = next(c for c in cards if "did not collect on WhatsApp" in c)
picked = picked.split("</section>")[0] + "</section>"
Path(sys.argv[1], "finding.html").write_text(head + picked + "</div></body></html>", encoding="utf-8")
PY
shoot "$TMP/finding.html" docs/screenshot-finding.png 1180 820

# 4. The CLI, rendered from its real output.
python3 - "$TMP" <<'PY'
import html, subprocess, sys
from pathlib import Path
out = subprocess.run(
    [sys.executable, "-m", "wapc", "check", "samples/nile-home-bot.json"],
    capture_output=True, text=True, check=True,
).stdout
Path(sys.argv[1], "cli.html").write_text(
    "<html><body style='margin:0;background:#0b0e14;padding:22px'>"
    "<pre style='color:#d6deeb;font:12.5px/1.45 ui-monospace,Menlo,monospace;white-space:pre-wrap'>"
    + html.escape(out) + "</pre></body></html>",
    encoding="utf-8",
)
PY
shoot "$TMP/cli.html" docs/screenshot-cli.png 1180 940

# 5. A traffic report, from the sample webhook log.
python3 -m wapc scan samples/webhook-log.jsonl --html "$TMP/traffic.html" >/dev/null
shoot "$TMP/traffic.html" docs/screenshot-traffic.png 1180 1000

ls -l docs/*.png
