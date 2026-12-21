#!/usr/bin/env python3
"""Generate docs/ARCHITECTURE.md from the real module tree.

Reads every .py file in the package and the top-level app file, pulls the
imports that point at other modules in this repository, and writes a Mermaid
graph of the modules and the imports that actually exist between them, plus a
table of line counts. Nothing in the output is typed by hand.

    python3 docs/gen_architecture.py
"""
from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"tests", "docs", "samples", "scripts", ".git", "__pycache__", "data"}
PACKAGE = "wapc" if (ROOT / "wapc").is_dir() else "assistant"


def modules() -> list[Path]:
    found: list[Path] = []
    pkg = ROOT / PACKAGE
    if pkg.is_dir():
        found += sorted(p for p in pkg.rglob("*.py") if "__pycache__" not in p.parts)
    for p in sorted(ROOT.glob("*.py")):
        found.append(p)
    return found


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def module_name(p: Path) -> str:
    parts = list(p.relative_to(ROOT).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def imports_of(p: Path, known: dict[str, str]) -> list[str]:
    src = p.read_text(encoding="utf-8")
    deps: set[str] = set()
    for m in re.finditer(r"^\s*from\s+([.\w]+)\s+import\s+(.+)$", src, re.M):
        target, names = m.group(1), m.group(2)
        if target.startswith("."):
            base = module_name(p).rsplit(".", target.count("."))[0]
            target = (base + "." + target.lstrip(".")).strip(".")
        if target in known:
            deps.add(known[target])
        for name in re.findall(r"[A-Za-z_]\w*", names):
            candidate = f"{target}.{name}"
            if candidate in known:
                deps.add(known[candidate])
    for m in re.finditer(r"^\s*import\s+([\w.]+)", src, re.M):
        if m.group(1) in known:
            deps.add(known[m.group(1)])
    deps.discard(rel(p))
    return sorted(deps)


def main() -> int:
    mods = modules()
    known = {module_name(p): rel(p) for p in mods}
    rows = []
    for p in mods:
        src = p.read_text(encoding="utf-8")
        rows.append({"file": rel(p), "lines": src.count("\n"), "deps": imports_of(p, known)})

    def ident(name: str) -> str:
        return re.sub(r"[^A-Za-z0-9]", "_", name)

    groups: dict[str, list[dict]] = {}
    for r in rows:
        parts = r["file"].split("/")
        groups.setdefault(parts[0] if len(parts) > 1 else "root", []).append(r)

    out = ["# Architecture", ""]
    out.append("Generated from the module tree by `python3 docs/gen_architecture.py`.")
    out.append(
        "The nodes and the arrows below are the files in this repository and the imports that exist "
        "between them; nothing here is drawn by hand."
    )
    out += ["", "```mermaid", "flowchart TD"]
    for group in sorted(groups):
        out.append(f'  subgraph {ident(group)}["{group}"]')
        for r in sorted(groups[group], key=lambda x: x["file"]):
            out.append(f'    {ident(r["file"])}["{r["file"].split("/")[-1]}"]')
        out.append("  end")
    for r in rows:
        for d in r["deps"]:
            out.append(f'  {ident(r["file"])} --> {ident(d)}')
    out += ["```", "", "## Modules", ""]
    out.append("| File | Lines | Imports from this repository |")
    out.append("| --- | ---: | --- |")
    for r in sorted(rows, key=lambda x: x["file"]):
        deps = "<br>".join(f"`{d}`" for d in r["deps"]) or "—"
        out.append(f'| `{r["file"]}` | {r["lines"]} | {deps} |')
    total = sum(r["lines"] for r in rows)
    out += ["", f"{len(rows)} modules, {total:,} lines of Python outside `tests/`, `docs/`, `samples/` and `scripts/`.", ""]
    out.append(f"Generated {date.today().isoformat()}.")
    out.append("")

    (ROOT / "docs" / "ARCHITECTURE.md").write_text("\n".join(out), encoding="utf-8")
    print(f'{{"modules": {len(rows)}, "lines": {total}, "edges": {sum(len(r["deps"]) for r in rows)}}}')
    return 0


if __name__ == "__main__":
    sys.exit(main())
