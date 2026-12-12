#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Core logic for the opencode-local-setup companion (no GUI imports).

Kept separate from the Tkinter app so it can be tested headlessly.
"""

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

APP_NAME = "opencode-local-setup-companion"
VERSION = "1.0.0"
MAIN_REPO = "UsualGothubGeek92735/opencode-local-setup"
RELEASES_API = "https://api.github.com/repos/%s/releases/latest" % MAIN_REPO
SOURCE_ASSET = "opencode-local-setup.py"

DEFAULT_SETTINGS = {
    "script_path": "",
    "slow_mode": False,
    "tiny_mode": False,
    "auto_repair": True,
    "self_review": True,
    "beefy_mode": False,
    "quiet_mode": False,
    "target": "auto",
}


def config_dir():
    home = os.path.expanduser("~")
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming")
    elif sys.platform == "darwin":
        base = os.path.join(home, "Library", "Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    return os.path.join(base, APP_NAME)


def settings_path():
    return os.path.join(config_dir(), "settings.json")


def load_settings(path=None):
    data = dict(DEFAULT_SETTINGS)
    target = path or settings_path()
    try:
        with open(target, encoding="utf-8") as fh:
            loaded = json.load(fh)
        if isinstance(loaded, dict):
            for key in DEFAULT_SETTINGS:
                if key in loaded:
                    data[key] = loaded[key]
    except (OSError, ValueError):
        pass
    data["slow_mode"] = bool(data.get("slow_mode", False))
    # Tiny mode is never enabled by default.
    data["tiny_mode"] = bool(data.get("tiny_mode", False))
    data["auto_repair"] = bool(data.get("auto_repair", True))
    data["self_review"] = bool(data.get("self_review", True))
    data["beefy_mode"] = bool(data.get("beefy_mode", False))
    data["quiet_mode"] = bool(data.get("quiet_mode", False))
    if data["slow_mode"] and data["tiny_mode"]:
        data["tiny_mode"] = False
    return data


def save_settings(settings, path=None):
    target = path or settings_path()
    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
    data = dict(DEFAULT_SETTINGS)
    for key in DEFAULT_SETTINGS:
        if key in settings:
            data[key] = settings[key]
    data["slow_mode"] = bool(data["slow_mode"])
    data["tiny_mode"] = bool(data["tiny_mode"])
    data["auto_repair"] = bool(data["auto_repair"])
    data["self_review"] = bool(data["self_review"])
    data["beefy_mode"] = bool(data["beefy_mode"])
    data["quiet_mode"] = bool(data["quiet_mode"])
    if data["slow_mode"] and data["tiny_mode"]:
        data["tiny_mode"] = False
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")
    os.replace(tmp, target)
    return target


def candidate_script_paths():
    home = os.path.expanduser("~")
    paths = []
    which = shutil.which("opencode-local-setup")
    if which:
        paths.append(which)
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local")
        paths.append(os.path.join(base, "Programs", "opencode-local-setup",
                                  "opencode-local-setup.exe"))
    elif sys.platform == "darwin":
        paths.append("/usr/local/bin/opencode-local-setup")
    else:
        paths.append("/usr/bin/opencode-local-setup")
    paths += [
        os.path.join(home, ".local", "bin", "opencode-local-setup"),
        os.path.join(home, "projects", "opencode-local-setup", "opencode-local-setup.py"),
    ]
    return paths


def find_script(settings=None):
    settings = settings or {}
    configured = (settings.get("script_path") or "").strip()
    if configured and os.path.exists(configured):
        return configured
    for path in candidate_script_paths():
        if os.path.exists(path):
            return path
    return configured


def is_python_source(path):
    if path.endswith(".py"):
        return True
    try:
        with open(path, "rb") as fh:
            first = fh.readline(200)
        return first.startswith(b"#!") and b"python" in first
    except OSError:
        return False


def health_check(path):
    """Return (ok, reason) for a setup script."""
    if not path:
        return False, "no script selected"
    if not os.path.exists(path):
        return False, "script not found: %s" % path
    if not os.access(path, os.R_OK):
        return False, "script is not readable"
    if is_python_source(path):
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                source = fh.read()
        except OSError as exc:
            return False, "cannot read script: %s" % exc
        try:
            compile(source, path, "exec")
        except SyntaxError as exc:
            return False, "syntax error: %s (line %s)" % (exc.msg, exc.lineno)
        if "opencode-local-setup" not in source and "opencode" not in source:
            return False, "file does not look like opencode-local-setup"
    # Prove it actually runs: a script that hangs or exits non-zero is broken.
    argv = ([sys.executable, path] if is_python_source(path) else [path]) + ["--list-backends"]
    try:
        res = subprocess.run(argv, capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, "script does not run: %s" % exc
    if res.returncode != 0:
        return False, "script exits with code %d" % res.returncode
    return True, "ok"


def script_text(path):
    """Help output plus embedded source text, so hidden flags still count."""
    text = script_help(path)
    try:
        with open(path, "rb") as fh:
            text += fh.read(50 * 1024 * 1024).decode("utf-8", "replace")
    except OSError:
        pass
    return text


def script_help(path):
    try:
        res = subprocess.run([sys.executable, path, "--help"],
                             capture_output=True, text=True, timeout=30)
        return (res.stdout or "") + (res.stderr or "")
    except Exception:  # noqa: BLE001
        return ""


def build_args(settings, help_text=None):
    args = []
    slow = bool(settings.get("slow_mode"))
    tiny = bool(settings.get("tiny_mode"))
    review = bool(settings.get("self_review"))
    beefy = bool(settings.get("beefy_mode"))
    quiet = bool(settings.get("quiet_mode"))
    if help_text is None:
        if slow:
            args.append("--slow-mode")
        if tiny:
            args.append("--tiny-mode")
    else:
        if slow and "--slow-mode" in help_text:
            args.append("--slow-mode")
        elif tiny and "--tiny-mode" in help_text:
            args.append("--tiny-mode")
        elif tiny:
            # Script version without the mode flags: emulate tiny mode.
            args += ["--context", "4096", "--output", "1024"]
    if review and (help_text is None or "--self-review" in help_text):
        args.append("--self-review")
    if beefy and (help_text is None or "--beefy-mode" in help_text):
        args.append("--beefy-mode")
    if quiet and (help_text is None or "--quiet-mode" in help_text):
        args.append("--quiet-mode")
    target = settings.get("target") or "auto"
    if target != "auto":
        args += ["--target", target]
    if help_text is not None:
        args = filter_supported(args, help_text)
    return args


def filter_supported(args, help_text):
    out = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg.startswith("--") and arg in help_text:
            out.append(arg)
            if i + 1 < len(args) and not args[i + 1].startswith("-"):
                out.append(args[i + 1])
                i += 1
        i += 1
    return out


def latest_release(timeout=15):
    req = urllib.request.Request(RELEASES_API, headers={
        "User-Agent": "%s/%s" % (APP_NAME, VERSION),
        "Accept": "application/vnd.github+json",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def source_asset_url(release):
    for asset in release.get("assets", []):
        if asset.get("name") == SOURCE_ASSET:
            return asset.get("browser_download_url")
    return None


def download_script(dest, release=None, opener=urllib.request.urlopen, timeout=60):
    rel = release or latest_release(timeout=timeout)
    url = source_asset_url(rel)
    if not url:
        raise RuntimeError("the latest release has no %s asset" % SOURCE_ASSET)
    req = urllib.request.Request(url, headers={
        "User-Agent": "%s/%s" % (APP_NAME, VERSION)})
    with opener(req, timeout=timeout) as resp:
        data = resp.read()
    os.makedirs(os.path.dirname(os.path.abspath(dest)) or ".", exist_ok=True)
    tmp = dest + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.chmod(tmp, 0o755)
    os.replace(tmp, dest)
    return dest


def repair_script(path, downloader=None, release=None):
    """Reinstall the latest release when the script is broken.

    Returns (repaired, message). Binaries are not overwritten with source.
    """
    ok, reason = health_check(path)
    if ok:
        return True, "script is healthy"
    if not path or not os.path.exists(path):
        return False, "nothing to repair (%s)" % reason
    if not is_python_source(path):
        return False, ("this is a compiled install; run 'opencode-local-setup --update' "
                       "or reinstall it")
    backup = path + ".broken." + time.strftime("%Y%m%d-%H%M%S")
    try:
        shutil.copy2(path, backup)
    except OSError:
        backup = None
    try:
        (downloader or download_script)(path, release=release)
    except Exception as exc:  # noqa: BLE001
        return False, "repair failed: %s" % exc
    ok, reason = health_check(path)
    if not ok:
        return False, "repair did not fix it: %s" % reason
    msg = "repaired from the latest GitHub release"
    if backup:
        msg += " (old copy saved as %s)" % os.path.basename(backup)
    return True, msg


def delete_setup(path, runner=None):
    """Uninstall the generated setup.

    A healthy script is asked to undo itself (--uninstall). A broken one is
    removed directly together with its update helper. Returns (ok, output).
    """
    if not path:
        return False, "no script selected"
    ok, reason = health_check(path)
    if ok:
        argv = ([sys.executable, path] if is_python_source(path) else [path])
        argv += ["--uninstall", "--yes"]
        try:
            res = (runner or subprocess.run)(
                argv, capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return False, "could not run uninstall: %s" % exc
        output = ((res.stdout or "") + (res.stderr or "")).strip()
        return res.returncode == 0, output or "uninstall finished"
    removed = []
    helper_dir = os.path.dirname(os.path.abspath(path))
    for candidate in (path,
                      os.path.join(helper_dir, "script.update"),
                      os.path.join(helper_dir, "script.update.cmd")):
        try:
            if os.path.exists(candidate):
                os.remove(candidate)
                removed.append(candidate)
        except OSError as exc:
            return False, "could not remove %s: %s" % (candidate, exc)
    return True, ("script was broken (%s); removed %s"
                  % (reason, ", ".join(removed) or "nothing"))
