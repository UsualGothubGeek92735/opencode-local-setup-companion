#!/usr/bin/env bash
# Install the companion app for the current user.
#
#   ./install.sh            install
#   ./install.sh --remove   uninstall
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="opencode-local-setup-companion"
BIN="${HOME}/.local/bin"
LAUNCHER="${BIN}/${APP}"

die() { echo "error: $*" >&2; exit 1; }

command -v python3 >/dev/null 2>&1 || die "python3 is required"
python3 -c 'import tkinter' 2>/dev/null || {
  echo "error: Tkinter is missing." >&2
  echo "  Debian/Ubuntu: sudo apt install python3-tk" >&2
  echo "  Fedora:        sudo dnf install python3-tkinter" >&2
  exit 1
}

if [[ "${1:-}" == "--remove" ]]; then
  rm -f "$LAUNCHER"
  echo "Removed $LAUNCHER"
  exit 0
fi

mkdir -p "$BIN"
cat > "$LAUNCHER" <<EOF
#!/bin/sh
exec python3 "$HERE/companion.py" "\$@"
EOF
chmod +x "$LAUNCHER"
echo "Installed: $LAUNCHER"
case ":${PATH}:" in
  *":${BIN}:"*) echo "Run it with: ${APP}" ;;
  *) echo "Add ${BIN} to PATH, then run: ${APP}" ;;
esac
