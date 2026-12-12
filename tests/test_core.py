#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Headless tests for companion_core."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import companion_core as core  # noqa: E402

VALID = '''#!/usr/bin/env python3
"""opencode-local-setup fake"""
VERSION = "0.0.1"
'''


class SettingsTests(unittest.TestCase):
    def test_defaults_tiny_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings = core.load_settings(os.path.join(tmp, "settings.json"))
        self.assertFalse(settings["tiny_mode"])
        self.assertFalse(settings["slow_mode"])
        self.assertTrue(settings["auto_repair"])
        self.assertTrue(settings["self_review"])

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "settings.json")
            core.save_settings({"slow_mode": True, "tiny_mode": False,
                                "auto_repair": False, "target": "both"}, path)
            loaded = core.load_settings(path)
        self.assertTrue(loaded["slow_mode"])
        self.assertFalse(loaded["auto_repair"])
        self.assertEqual(loaded["target"], "both")

    def test_slow_and_tiny_are_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "settings.json")
            core.save_settings({"slow_mode": True, "tiny_mode": True}, path)
            loaded = core.load_settings(path)
        self.assertTrue(loaded["slow_mode"])
        self.assertFalse(loaded["tiny_mode"])


class ScriptTests(unittest.TestCase):
    def test_health_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = os.path.join(tmp, "good.py")
            with open(good, "w", encoding="utf-8") as fh:
                fh.write(VALID)
            bad = os.path.join(tmp, "bad.py")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write("def broken(:\n")
            self.assertEqual(core.health_check(good), (True, "ok"))
            ok, reason = core.health_check(bad)
            self.assertFalse(ok)
            self.assertIn("syntax error", reason)
            self.assertFalse(core.health_check(os.path.join(tmp, "missing.py"))[0])

    def test_build_args(self):
        settings = {"slow_mode": True, "tiny_mode": False, "target": "cursor"}
        self.assertEqual(core.build_args(settings), ["--slow-mode", "--target", "cursor"])
        self.assertEqual(core.build_args(settings, help_text="--slow-mode --target"),
                         ["--slow-mode", "--target", "cursor"])
        self.assertEqual(core.build_args(settings, help_text=""), [])

    def test_self_review_flag(self):
        settings = {"slow_mode": False, "tiny_mode": False, "target": "auto",
                    "self_review": True}
        self.assertEqual(core.build_args(settings), ["--self-review"])
        self.assertEqual(core.build_args(settings, help_text="--self-review"),
                         ["--self-review"])
        self.assertEqual(core.build_args(settings, help_text="--model"), [])

    def test_build_args_falls_back_for_old_script(self):
        settings = {"slow_mode": False, "tiny_mode": True, "target": "auto"}
        self.assertEqual(
            core.build_args(settings, help_text="--model --context --output"),
            ["--context", "4096", "--output", "1024"])

    def test_delete_broken_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "opencode-local-setup.py")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("def broken(:\n")
            ok, output = core.delete_setup(path)
            self.assertTrue(ok, output)
            self.assertFalse(os.path.exists(path))

    def test_delete_healthy_script_uses_uninstall(self):
        seen = {}

        class Result:
            returncode = 0
            stdout = "uninstalled"
            stderr = ""

        def runner(argv, **kwargs):
            seen["argv"] = argv
            return Result()

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "opencode-local-setup.py")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(VALID)
            ok, output = core.delete_setup(path, runner=runner)
        self.assertTrue(ok)
        self.assertIn("--uninstall", seen["argv"])
        self.assertIn("--yes", seen["argv"])

    def test_repair_replaces_broken_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "opencode-local-setup.py")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("def broken(:\n")

            def fake_downloader(dest, release=None):
                with open(dest, "w", encoding="utf-8") as fh:
                    fh.write(VALID)
                return dest

            repaired, message = core.repair_script(path, downloader=fake_downloader)
            self.assertTrue(repaired, message)
            self.assertIn("repaired", message)
            with open(path, encoding="utf-8") as fh:
                self.assertIn("opencode-local-setup fake", fh.read())

    def test_repair_healthy_script_is_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "opencode-local-setup.py")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(VALID)
            repaired, message = core.repair_script(path)
            self.assertTrue(repaired)
            self.assertEqual(message, "script is healthy")


if __name__ == "__main__":
    unittest.main()
