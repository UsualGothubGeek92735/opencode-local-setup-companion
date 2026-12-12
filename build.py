#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a standalone companion executable with PyInstaller.

    python3 -m pip install pyinstaller
    python3 build.py

Output: dist/opencode-local-setup-companion (or .exe on Windows).
"""

import os
import subprocess
import sys

NAME = "opencode-local-setup-companion"
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    os.chdir(HERE)
    sep = ";" if os.name == "nt" else ":"
    args = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--name", NAME,
        "--add-data", "assets%sassets" % sep,
        "--noconfirm",
    ]
    if os.name == "nt":
        args += ["--windowed", "--icon", os.path.join("assets", "icon.ico")]
    args.append("companion.py")
    print(" ".join(args))
    return subprocess.call(args)


if __name__ == "__main__":
    sys.exit(main())
