# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the optional Git build and headers separately from the release ZIP."""
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import re
import runpy
import tempfile
import unittest
from unittest.mock import patch

from scripts import build_amplify as hosting

GUIDE = Path(__file__).resolve().parents[1] / "examples" / "amplify"


class HostingTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.app = self.root / "examples" / "amplify" / "app"
        self.app.mkdir(parents=True)
        for name in hosting.FILES:
            (self.app / name).write_bytes((GUIDE / "app" / name).read_bytes())
        self.output = self.root / hosting.OUTPUT

    def test_build_ignores_reports_and_extra_files(self):
        (self.app / "team.json").write_text("private", encoding="utf-8")
        (self.app / ".env").write_text("private", encoding="utf-8")
        with patch.object(Path, "cwd", return_value=self.root), redirect_stdout(io.StringIO()) as out, \
                self.assertRaises(SystemExit) as result:
            runpy.run_path(hosting.__file__, run_name="__main__")
        self.assertEqual(result.exception.code, 0)
        self.assertIn("3 files", out.getvalue())
        self.assertEqual({item.name for item in self.output.iterdir()}, {"index.html", "app.css", "app.js"})
        for item in self.output.iterdir():
            self.assertEqual(item.read_bytes(), (GUIDE / "app" / item.name).read_bytes())

    def test_stale_output_is_never_reused_or_removed(self):
        self.output.mkdir()
        (self.output / "other.json").write_bytes(b"keep")
        with patch.object(Path, "cwd", return_value=self.root), redirect_stderr(io.StringIO()) as err:
            self.assertEqual(hosting.main(), 1)
        self.assertIn("clean checkout", err.getvalue())
        self.assertEqual((self.output / "other.json").read_bytes(), b"keep")
        self.assertFalse((self.output / "index.html").exists())

    def test_missing_empty_oversize_or_non_file_inputs_fail_before_publication(self):
        asset = self.app / "app.js"
        asset.unlink()
        for content in (None, b"", b"x" * (2 * 1024 * 1024 + 1)):
            if content is not None:
                asset.write_bytes(content)
            with self.assertRaises(ValueError):
                hosting.build(self.root)
        asset.unlink()
        asset.mkdir()
        with self.assertRaises(ValueError):
            hosting.build(self.root)
        with self.assertRaises(ValueError):
            hosting.build(self.app)
        self.assertFalse(self.output.exists())

    def test_links_cannot_substitute_a_file_or_directory(self):
        asset = self.app / "app.js"
        asset.unlink()
        asset.symlink_to(self.app / "app.css")
        with self.assertRaises(ValueError):
            hosting.build(self.root)
        asset.unlink()
        asset.write_bytes(b"fixture")
        moved = self.app.rename(self.app.with_name("moved"))
        self.app.symlink_to(moved, target_is_directory=True)
        with self.assertRaises(ValueError):
            hosting.build(self.root)
        self.assertFalse(self.output.exists())

    def test_spec_names_the_exact_builder_and_three_files(self):
        spec = (GUIDE / "amplify.yml").read_text(encoding="utf-8")
        self.assertIn(f"baseDirectory: {hosting.OUTPUT}\n", spec)
        self.assertEqual(re.findall(r"^ +- (.+)$", spec, re.M),
                         ["python3 -I -S scripts/build_amplify.py", *hosting.FILES])
        self.assertNotIn("backend:", spec)
        self.assertNotIn("env:", spec)

    def test_headers_extend_the_page_policy_and_forbid_framing(self):
        html = (self.app / "index.html").read_text(encoding="utf-8")
        policy = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html)[1]
        headers = (GUIDE / "customHttp.yml").read_text(encoding="utf-8")
        self.assertIn("pattern: '**'", headers)
        expected = policy + "; frame-ancestors 'none'"
        self.assertIn(f'value: "{expected}"', headers)
        for key, value in (("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"),
                           ("Referrer-Policy", "no-referrer")):
            self.assertIn(f"key: {key}\n        value: {value}\n", headers)
