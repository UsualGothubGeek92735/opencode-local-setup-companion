#!/usr/bin/env bash
# Run the headless core tests.
set -euo pipefail
cd "$(dirname "$0")/.."
exec python3 -m unittest discover -s tests -v
