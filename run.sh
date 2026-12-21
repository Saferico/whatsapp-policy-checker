#!/usr/bin/env bash
# One command: start the local checker in your browser. Nothing leaves this machine.
set -euo pipefail
cd "$(dirname "$0")"
exec python3 -m wapc serve --open "$@"
