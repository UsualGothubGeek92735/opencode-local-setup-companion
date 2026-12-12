#!/usr/bin/env bash
# Update from the latest GitHub release (source checkout: git pull).
set -euo pipefail
cd "$(dirname "$0")/.."
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git pull --ff-only
  python3 -m unittest discover -s tests
else
  echo "Not a git checkout - download the latest release instead:" >&2
  echo "https://github.com/UsualGothubGeek92735/opencode-local-setup-companion/releases/latest" >&2
  exit 1
fi
