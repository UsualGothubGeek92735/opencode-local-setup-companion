# opencode-local-setup companion

A small desktop control panel for
[opencode-local-setup](https://github.com/UsualGothubGeek92735/opencode-local-setup).

![icon](assets/icon.png)

It gives the setup script a friendly UI with:

- **Slow mode** - lets the biggest, smartest model that fits in RAM be used,
  even if replies take a long time.
- **Tiny mode** - restricts everything to tiny models and a small context, for
  weak PCs. **Off by default**; slow mode and tiny mode are mutually exclusive.
- **Auto-repair** - if the setup script is broken (syntax error, truncated
  download, ...), the companion reinstalls the latest GitHub release
  automatically, keeping the broken copy as a backup.
- **Target picker** - configure OpenCode, Cursor, Windsurf, Zed, Continue,
  Aider, VS Code/Cline - or all of them - against the same local Ollama model.
- **Runner** - starts the setup with your chosen modes and streams its output.
- **Update / Repair / Delete** - update from GitHub, fix a broken script, or
  remove the setup and restore the previous AI configuration.

> **Heads-up:** running a local AI model can spike CPU/GPU usage, heat up your computer, and make the fans loud. That is normal.

Everything is local: the companion only talks to the same GitHub releases as the
main script, and the main script only uses local Ollama models.

## Compatibility with AI app updates

The companion does not hardcode model names or app versions:

- it asks the setup script's `--help` before passing a flag, and falls back to
  `--context` / `--output` on script versions without the mode flags;
- Cursor MCP config is merged into the existing file, understanding both the
  `mcpServers` and newer `servers` keys, so Cursor updates (including newer
  agents/models such as Grok Build) keep working;
- unknown keys in existing config files are preserved.

## Download

Every push to `main` publishes a release with standalone executables:

| Platform | Architecture | File |
| --- | --- | --- |
| Windows | x86_64 | `opencode-local-setup-companion-windows-x86_64.exe` |
| Linux | x86_64 | `opencode-local-setup-companion-linux-x86_64` |
| Linux | arm64 | `opencode-local-setup-companion-linux-arm64` |
| macOS 15/26 | Intel | `opencode-local-setup-companion-macos-15-intel` / `-macos-26-intel` |
| macOS 15/26 | Apple Silicon | `opencode-local-setup-companion-macos-15-arm64` / `-macos-26-arm64` |
| Any | any | `companion.py` + `companion_core.py` (run with Python) |

Latest release: **https://github.com/UsualGothubGeek92735/opencode-local-setup-companion/releases/latest**

Each executable has a matching `.sha256` file, and every build is also published
as an archive - `.tar.gz` on Linux/macOS, `.zip` on Windows - so it is easy to
move to another machine. macOS builds are unsigned; if Gatekeeper blocks one,
run `xattr -d com.apple.quarantine FILE` or right-click the file and choose
**Open**.

## Run it

```bash
git clone https://github.com/UsualGothubGeek92735/opencode-local-setup-companion
cd opencode-local-setup-companion
python3 companion.py
```

Requirements: Python 3.8+ with Tkinter (included in the standard Windows and
macOS installers, and in `python3-tk` on Debian/Ubuntu). No third-party packages
are needed to run the app; Pillow is only used to regenerate the icons.

On Debian/Ubuntu, if Tkinter is missing:

```bash
sudo apt install python3-tk
```

## Settings

Settings live in `settings.json`:

| Platform | Location |
| --- | --- |
| Linux | `~/.config/opencode-local-setup-companion/settings.json` |
| macOS | `~/Library/Application Support/opencode-local-setup-companion/settings.json` |
| Windows | `%APPDATA%\opencode-local-setup-companion\settings.json` |

## How auto-repair works

1. On startup the companion checks the selected script: file exists, is
   readable, and compiles as valid Python.
2. If it is broken and auto-repair is on, the latest `opencode-local-setup.py`
   from GitHub Releases replaces it (the broken file is kept as
   `opencode-local-setup.py.broken.<timestamp>`).
3. Compiled/binary installs are never overwritten with source - the companion
   tells you to reinstall or run `opencode-local-setup --update` instead.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The tests cover settings, health checks, argument building and repair with a
fake downloader, so they run headless.

## Icons

The icons are original artwork drawn by `assets/make_icon.py` (Pillow) and
`assets/icon.svg`. They are released under **CC0-1.0** (public domain dedication),
so they can be used freely without attribution.

## Contributors

See [CONTRIBUTORS.md](CONTRIBUTORS.md).
