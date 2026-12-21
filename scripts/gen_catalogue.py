#!/usr/bin/env python3
"""Write docs/rule-catalogue.md from the rules themselves."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wapc import catalogue  # noqa: E402

OUT = ROOT / "docs" / "rule-catalogue.md"
OUT_HTML = ROOT / "docs" / "rule-catalogue.html"


def main() -> int:
    text = catalogue.render()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    page = catalogue.render_html()
    OUT_HTML.write_text(page, encoding="utf-8")
    print(f"wrote {OUT} ({len(text):,} bytes) and {OUT_HTML} ({len(page):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
