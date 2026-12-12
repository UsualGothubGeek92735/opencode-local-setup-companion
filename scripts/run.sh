#!/usr/bin/env bash
# Launch the companion app.
set -euo pipefail
cd "$(dirname "$0")/.."
exec python3 companion.py
