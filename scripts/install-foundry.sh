#!/bin/bash
# Thin entry point: the Python planner owns validation, reporting, apply, and rollback.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
exec "${PYTHON:-python3}" "$HERE/scripts/install_foundry.py" "$@"
