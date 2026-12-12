#!/usr/bin/env bash
# Build a standalone executable with PyInstaller.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m pip install --upgrade pyinstaller >/dev/null
exec python3 build.py
