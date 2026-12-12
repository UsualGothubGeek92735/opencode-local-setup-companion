#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Companion app for opencode-local-setup.

A small Tkinter control panel with slow mode, tiny mode, automatic repair and
a one-click setup runner. Standard library only (Tkinter ships with Python).
"""

import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import companion_core as core

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
ICON = os.path.join(ASSETS, "icon.png")

SLOW_HELP = ("Slow mode: allow the biggest, smartest model that fits in RAM, "
             "even if replies take a long time.")
TINY_HELP = ("Tiny mode: only tiny models and a small context, for weak PCs. "
             "Off by default.")
REPAIR_HELP = ("Auto-repair: if the setup script is broken, reinstall the latest "
               "GitHub release automatically.")
REVIEW_HELP = ("Self-review: the AI checks its own work - including code - and "
               "fixes mistakes before answering.")
BEEFY_HELP = ("Beefy mode: for powerful PCs - allows the biggest models and a "
              "large context. Off by default.")
QUIET_HELP = ("Quiet mode: limits Ollama to half the CPU threads and low "
              "priority so the fans stay quiet, even for a running model. Off by default.")


class CompanionApp:
    def __init__(self, root):
        self.root = root
        self.settings = core.load_settings()
        self.log_queue = queue.Queue()
        self.proc = None
        self.reader = None
        self.icon = None

        root.title("opencode-local-setup companion")
        self._apply_theme()
        root.geometry("820x620")
        root.minsize(700, 520)
        if os.path.exists(ICON):
            try:
                self.icon = tk.PhotoImage(file=ICON)
                root.iconphoto(True, self.icon)
            except tk.TclError:
                self.icon = None

        self.script_var = tk.StringVar(value=self.settings.get("script_path", ""))
        self.slow_var = tk.BooleanVar(value=self.settings.get("slow_mode", False))
        self.tiny_var = tk.BooleanVar(value=self.settings.get("tiny_mode", False))
        self.repair_var = tk.BooleanVar(value=self.settings.get("auto_repair", True))
        self.review_var = tk.BooleanVar(value=self.settings.get("self_review", True))
        self.beefy_var = tk.BooleanVar(value=self.settings.get("beefy_mode", False))
        self.quiet_var = tk.BooleanVar(value=self.settings.get("quiet_mode", False))
        self.target_var = tk.StringVar(value=self.settings.get("target", "auto"))
        self.status_var = tk.StringVar(value="Ready.")

        self._build_ui()
        self.refresh_health()
        self._poll_log()
        if self.repair_var.get():
            self.root.after(250, self.auto_repair)

    # -- UI ---------------------------------------------------------------
    def _apply_theme(self):
        bg, panel, fg, dim, accent = "#0b0f14", "#131a24", "#dbe7f3", "#7d8ea3", "#4fd1e8"
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.root.configure(bg=bg)
        style.configure(".", background=bg, foreground=fg, fieldbackground=panel)
        style.configure("TFrame", background=bg)
        style.configure("TLabel", background=bg, foreground=fg)
        style.configure("TLabelframe", background=bg, bordercolor="#243244")
        style.configure("TLabelframe.Label", background=bg, foreground=accent,
                        font=("TkDefaultFont", 10, "bold"))
        style.configure("TButton", background=panel, foreground=fg,
                        bordercolor="#243244", focuscolor=bg)
        style.map("TButton", background=[("active", "#1d2a3d")])
        style.configure("TCheckbutton", background=bg, foreground=fg)
        style.map("TCheckbutton", background=[("active", bg)])
        style.configure("TCombobox", fieldbackground=panel, foreground=fg,
                        background=panel, arrowcolor=accent)
        style.configure("TEntry", fieldbackground=panel, foreground=fg,
                        insertcolor=fg)
        style.configure("Horizontal.TScrollbar", background=panel)
        style.configure("Vertical.TScrollbar", background=panel)

    def _build_ui(self):
        pad = {"padx": 10, "pady": 5}
        top = ttk.Frame(self.root)
        top.pack(fill="x", **pad)

        ttk.Label(top, text="Setup script:").pack(side="left")
        ttk.Entry(top, textvariable=self.script_var).pack(
            side="left", fill="x", expand=True, padx=6)
        ttk.Button(top, text="Browse...", command=self.browse_script).pack(side="left")
        ttk.Button(top, text="Check", command=self.refresh_health).pack(side="left", padx=4)

        self.health_label = ttk.Label(self.root, text="")
        self.health_label.pack(fill="x", padx=12)

        modes = ttk.LabelFrame(self.root, text="Modes")
        modes.pack(fill="x", **pad)
        ttk.Checkbutton(modes, text="Slow mode (bigger, smarter models)",
                        variable=self.slow_var, command=self.on_slow).pack(
            anchor="w", padx=8, pady=(6, 0))
        ttk.Label(modes, text=SLOW_HELP, wraplength=740).pack(anchor="w", padx=28)
        ttk.Checkbutton(modes, text="Tiny mode (small models, weak PCs)",
                        variable=self.tiny_var, command=self.on_tiny).pack(
            anchor="w", padx=8, pady=(6, 0))
        ttk.Label(modes, text=TINY_HELP, wraplength=740).pack(anchor="w", padx=28)
        ttk.Checkbutton(modes, text="Self-review before answering",
                        variable=self.review_var).pack(anchor="w", padx=8, pady=(6, 0))
        ttk.Label(modes, text=REVIEW_HELP, wraplength=740).pack(anchor="w", padx=28)
        ttk.Checkbutton(modes, text="Beefy mode (powerful PCs)",
                        variable=self.beefy_var).pack(anchor="w", padx=8, pady=(6, 0))
        ttk.Label(modes, text=BEEFY_HELP, wraplength=740).pack(anchor="w", padx=28)
        ttk.Checkbutton(modes, text="Quiet mode (keep the fans down)",
                        variable=self.quiet_var).pack(anchor="w", padx=8, pady=(6, 0))
        ttk.Label(modes, text=QUIET_HELP, wraplength=740).pack(anchor="w", padx=28)
        ttk.Checkbutton(modes, text="Auto-repair broken script",
                        variable=self.repair_var).pack(anchor="w", padx=8, pady=(6, 0))
        ttk.Label(modes, text=REPAIR_HELP, wraplength=740).pack(anchor="w", padx=28,
                                                               pady=(0, 8))

        row = ttk.Frame(self.root)
        row.pack(fill="x", **pad)
        ttk.Label(row, text="Target:").pack(side="left")
        ttk.Combobox(row, textvariable=self.target_var, state="normal",
                     values=["auto", "all", "opencode", "cursor", "windsurf",
                             "zed", "continue", "aider", "vscode", "gemini",
                             "claude", "openclaw", "antigravity", "deepseek",
                             "base44", "web", "terminal", "qwen", "kiro",
                             "codex", "crush", "amazonq", "droid", "browser", "both"],
                     width=18).pack(side="left", padx=6)
        ttk.Button(row, text="Save settings", command=self.save).pack(side="right")
        ttk.Button(row, text="Run setup", command=self.run_setup).pack(side="right", padx=6)
        ttk.Button(row, text="Update script", command=self.update_script).pack(side="right")
        ttk.Button(row, text="Repair now", command=self.repair_now).pack(side="right", padx=6)
        ttk.Button(row, text="Fix everything", command=self.fix_everything).pack(side="right")
        ttk.Button(row, text="Stop", command=self.stop_process).pack(side="right", padx=6)
        ttk.Button(row, text="Delete setup", command=self.delete_setup).pack(side="right")

        cmd_row = ttk.Frame(self.root)
        cmd_row.pack(fill="x", **pad)
        ttk.Label(cmd_row, text="Shell command:").pack(side="left")
        self.cmd_var = tk.StringVar()
        self.cmd_combo = ttk.Combobox(cmd_row, textvariable=self.cmd_var, state="normal")
        self.cmd_combo.pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(cmd_row, text="Run command",
                   command=self.run_shell_command).pack(side="left")
        ttk.Button(cmd_row, text="Fill from setup",
                   command=self.fill_command).pack(side="left", padx=6)

        log_frame = ttk.LabelFrame(self.root, text="Output")
        log_frame.pack(fill="both", expand=True, **pad)
        self.log_text = tk.Text(log_frame, height=12, wrap="word", state="disabled")
        scroll = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        ttk.Label(self.root, textvariable=self.status_var,
                  anchor="w").pack(fill="x", padx=12, pady=(0, 8))

    # -- helpers ----------------------------------------------------------
    def log(self, message):
        self.log_queue.put(str(message))

    def _poll_log(self):
        while True:
            try:
                message = self.log_queue.get_nowait()
            except queue.Empty:
                break
            self.log_text.configure(state="normal")
            self.log_text.insert("end", message.rstrip() + "\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
        self.root.after(120, self._poll_log)

    def on_slow(self):
        if self.slow_var.get():
            self.tiny_var.set(False)

    def on_tiny(self):
        if self.tiny_var.get():
            self.slow_var.set(False)

    def current_settings(self):
        return {
            "script_path": self.script_var.get().strip(),
            "slow_mode": bool(self.slow_var.get()),
            "tiny_mode": bool(self.tiny_var.get()),
            "auto_repair": bool(self.repair_var.get()),
            "self_review": bool(self.review_var.get()),
            "beefy_mode": bool(self.beefy_var.get()),
            "quiet_mode": bool(self.quiet_var.get()),
            "target": self.target_var.get(),
        }

    def save(self):
        try:
            path = core.save_settings(self.current_settings())
        except OSError as exc:
            messagebox.showerror("Settings", "Could not save: %s" % exc)
            return
        self.settings = self.current_settings()
        self.status_var.set("Settings saved to %s" % path)
        self.log("Settings saved: %s" % path)

    def browse_script(self):
        path = filedialog.askopenfilename(
            title="Select opencode-local-setup",
            filetypes=[("Setup script", "opencode-local-setup* *.py *.exe"),
                       ("All files", "*")])
        if path:
            self.script_var.set(path)
            self.refresh_health()

    def script_path(self):
        return self.script_var.get().strip() or core.find_script(self.current_settings())

    def refresh_health(self):
        path = self.script_path()
        if path and not self.script_var.get().strip():
            self.script_var.set(path)
        ok, reason = core.health_check(path)
        if ok:
            self.health_label.configure(text="Script: OK - %s" % path, foreground="#1a7f37")
        else:
            self.health_label.configure(text="Script: %s" % reason, foreground="#b42318")
        self.cmd_combo["values"] = self.command_presets()
        return ok

    # -- actions ----------------------------------------------------------
    def auto_repair(self):
        path = self.script_path()
        ok, _reason = core.health_check(path)
        if not ok and path:
            self.log("Script looks broken; repairing automatically ...")
            self.repair_now(automatic=True)

    def repair_now(self, automatic=False):
        path = self.script_path()
        if not path:
            if not automatic:
                messagebox.showinfo("Repair", "Select the setup script first.")
            return

        def work():
            self.log("Checking %s" % path)
            repaired, message = core.repair_script(path)
            self.log(("Repair: " if repaired else "Repair failed: ") + message)
            self.root.after(0, self.refresh_health)
            if not repaired and not automatic:
                self.root.after(0, lambda: messagebox.showwarning("Repair", message))
        threading.Thread(target=work, daemon=True).start()

    def _busy(self):
        if self.proc is not None and self.proc.poll() is None:
            messagebox.showinfo("Busy", "A command is already running.")
            return True
        return False

    def _start_reader(self):
        proc = self.proc

        def reader():
            for line in proc.stdout:
                self.log(line.rstrip())
            code = proc.wait()
            self.log("Exit code: %d" % code)
            self.root.after(0, self.refresh_health)
            self.root.after(0, lambda: self.status_var.set("Done (exit %d)." % code))
        self.reader = threading.Thread(target=reader, daemon=True)
        self.reader.start()

    def _run_command(self, argv):
        if self._busy():
            return
        self.log("$ " + " ".join(argv))
        try:
            self.proc = subprocess.Popen(
                argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1)
        except OSError as exc:
            self.log("Could not start: %s" % exc)
            return
        self._start_reader()

    def _run_shell(self, command):
        if self._busy():
            return
        self.log("$ " + command)
        try:
            self.proc = subprocess.Popen(
                command, shell=True, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, bufsize=1)
        except OSError as exc:
            self.log("Could not start: %s" % exc)
            return
        self._start_reader()

    def _script_prefix(self):
        path = self.script_path()
        if not path:
            return ""
        quoted = '"%s"' % path if " " in path else path
        if core.is_python_source(path):
            py = '"%s"' % sys.executable if " " in sys.executable else sys.executable
            return "%s %s" % (py, quoted)
        return quoted

    def command_presets(self):
        prefix = self._script_prefix()
        if not prefix:
            return []
        return [
            prefix + " --list-backends",
            prefix + " --doctor --yes",
            prefix + " --check-update",
            prefix + " --update",
            prefix + " script.update",
            prefix + " --uninstall --yes",
        ]

    def fill_command(self):
        presets = self.command_presets()
        self.cmd_combo["values"] = presets
        if presets:
            self.cmd_var.set(presets[0])

    def run_shell_command(self):
        command = self.cmd_var.get().strip()
        if not command:
            messagebox.showinfo("Shell", "Type a command first (or use Fill from setup).")
            return
        self.status_var.set("Running shell command ...")
        self._run_shell(command)

    def run_setup(self):
        path = self.script_path()
        if not path:
            messagebox.showinfo("Run", "Select the setup script first.")
            return
        ok, reason = core.health_check(path)
        if not ok:
            messagebox.showwarning("Run", "Script is broken: %s\nUse Repair now." % reason)
            return
        help_text = core.script_text(path)
        args = core.build_args(self.current_settings(), help_text)
        argv = ([sys.executable, path] if core.is_python_source(path) else [path]) + args
        self.status_var.set("Running setup ...")
        self._run_command(argv)

    def update_script(self):
        path = self.script_path()
        if not path:
            messagebox.showinfo("Update", "Select the setup script first.")
            return
        ok, _reason = core.health_check(path)
        if not ok:
            messagebox.showinfo("Update", "Script is broken; using Repair instead.")
            self.repair_now()
            return
        argv = ([sys.executable, path] if core.is_python_source(path) else [path]) + ["--update"]
        self.status_var.set("Updating ...")
        self._run_command(argv)

    def stop_process(self):
        if self.proc is not None and self.proc.poll() is None:
            try:
                self.proc.terminate()
            except OSError:
                pass
            self.log("Stopped the running process.")
            self.status_var.set("Stopped.")
        else:
            self.log("Nothing is running.")

    def fix_everything(self):
        path = self.script_path()
        if not path:
            messagebox.showinfo("Fix", "Select the setup script first.")
            return

        def work():
            repaired, message = core.repair_script(path)
            self.log(("Repair: " if repaired else "Repair failed: ") + message)
            if repaired and "--doctor" in core.script_text(path):
                argv = ([sys.executable, path] if core.is_python_source(path)
                        else [path]) + ["--doctor", "--yes"]
                self.log("$ " + " ".join(argv))
                try:
                    res = subprocess.run(argv, capture_output=True, text=True,
                                         timeout=600)
                    for line in ((res.stdout or "") + (res.stderr or "")).splitlines():
                        self.log(line)
                    self.log("Doctor exit code: %d" % res.returncode)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    self.log("Doctor failed: %s" % exc)
            self.root.after(0, self.refresh_health)

        threading.Thread(target=work, daemon=True).start()

    def delete_setup(self):
        path = self.script_path()
        if not path:
            messagebox.showinfo("Delete", "Select the setup script first.")
            return
        if not messagebox.askyesno(
                "Delete setup",
                "Remove the setup and restore the previous AI configuration?"):
            return

        def work():
            ok, output = core.delete_setup(path)
            for line in output.splitlines():
                self.log(line)
            self.log("Delete: %s" % ("done" if ok else "failed"))
            self.root.after(0, self.refresh_health)
            self.root.after(0, lambda: self.status_var.set(
                "Setup deleted." if ok else "Delete failed."))
        threading.Thread(target=work, daemon=True).start()


def main():
    root = tk.Tk()
    CompanionApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
