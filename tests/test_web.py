# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the local agent installers on disposable projects without a Git checkout."""
import io
import os
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from scorer import web

SOURCE = Path(web.__file__).with_name("website.md").read_text(encoding="utf-8")
BEGIN = "<!-- slop-web:begin -->"
END = "<!-- slop-web:end -->"
BLOCK = f"{BEGIN}\n{SOURCE.rstrip()}\n{END}\n"


class WebInstructions(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.file = self.root / "AGENTS.md"

    def cli(self, *args, status=0, command=web.main):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = command(list(args))
            except SystemExit as exc:
                code = exc.code
        self.assertEqual(code, status, err.getvalue())
        self.assertEqual((bool(out.getvalue()), bool(err.getvalue())), (status == 0, status != 0))
        return err.getvalue() if status else out.getvalue()

    def test_show_prints_the_bundled_text_without_writing(self):
        script = str(web.__file__)
        with patch.object(sys, "argv", [script, "show"]), redirect_stdout(io.StringIO()) as out, \
                self.assertRaises(SystemExit) as result:
            runpy.run_path(script, run_name="__main__")
        self.assertEqual(result.exception.code, 0)
        self.assertEqual(out.getvalue(), SOURCE)
        self.assertNotIn(BEGIN, SOURCE)

    def test_default_target_is_in_the_working_directory(self):
        previous = Path.cwd()
        self.addCleanup(os.chdir, previous)
        os.chdir(self.root)
        self.assertIn("Missing", self.cli("check", status=1))
        self.assertEqual(list(self.root.iterdir()), [])
        self.cli("init")
        self.assertEqual(self.file.read_bytes(), BLOCK.encode())
        self.cli("check")

    def test_each_target_is_independent_and_current_files_are_untouched(self):
        for target, name in (("agents", "AGENTS.md"), ("claude", "CLAUDE.md"),
                             ("copilot", ".github/copilot-instructions.md")):
            with self.subTest(target=target):
                path = self.root / name
                options = ("--target", target, "--root", str(self.root))
                self.cli("check", *options, status=1)
                self.assertFalse(path.exists())
                if target == "copilot":
                    self.assertFalse(path.parent.exists())
                self.cli("init", *options)
                self.assertEqual(path.read_bytes(), BLOCK.encode())
                path.write_bytes(("My project\n\n" + BLOCK + "\nMore notes.").encode())
                before = path.read_bytes()
                os.utime(path, (1000000000, 1000000000))
                stamp = path.stat().st_mtime_ns
                self.cli("check", *options)
                self.cli("init", *options)
                self.assertEqual(path.stat().st_mtime_ns, stamp)
                self.assertEqual(path.read_bytes(), before)

    def test_append_preserves_bom_custom_text_line_endings_and_spacing(self):
        for original, separator in [("", ""), ("café", "\n\n"), ("Review\n", "\n"),
                                    ("Review\n\n\n", ""), ("\ufeffcafé  \r\n", "\r\n")]:
            with self.subTest(original=original):
                self.file.write_bytes(original.encode())
                block = BLOCK.replace("\n", "\r\n") if "\r\n" in original else BLOCK
                for action in ("init", "check", "init"):
                    self.cli(action, "--root", str(self.root))
                    self.assertEqual(self.file.read_bytes(), (original + separator + block).encode())

    def test_neither_command_changes_custom_or_ambiguous_blocks(self):
        for text in (BEGIN, END, END + "\n" + BEGIN, BLOCK * 2, BLOCK + END, "    " + BLOCK,
                     BLOCK.replace(BEGIN, BEGIN.upper()), BLOCK.replace(SOURCE, "Custom instructions\n"),
                     BLOCK.replace(END, END + " edited"), SOURCE):
            with self.subTest(prefix=text[:30]):
                self.file.write_bytes(text.encode())
                for action in ("init", "check"):
                    error = self.cli(action, "--root", str(self.root), status=1)
                    self.assertIn("slop-web show", error)
                    self.assertEqual(self.file.read_bytes(), text.encode())

    def test_refuses_linked_files_and_directories(self):
        outside = self.root / "other"
        outside.mkdir()
        original = outside / "project.md"
        original.write_bytes(b"Keep me")
        self.file.symlink_to(original)
        (self.root / ".github").symlink_to(outside, target_is_directory=True)
        for action in ("init", "check"):
            self.cli(action, "--root", str(self.root), status=2)
            self.cli(action, "--root", str(self.root), "--target", "copilot", status=2)
            self.cli(action, "--root", str(self.root / ".github"), status=2)
        self.file.unlink()
        os.link(original, self.file)
        self.cli("init", "--root", str(self.root), status=2)
        self.assertEqual(original.read_bytes(), b"Keep me")
        self.assertEqual(list(outside.iterdir()), [original])

    def test_bad_paths_and_non_text_files_fail_without_writes(self):
        missing = self.root / "missing"
        self.cli("init", "--root", str(missing), status=2)
        self.assertFalse(missing.exists())
        self.cli("init", "--root", str(self.root), "--target", "../other", status=2)
        for content in [b"\x00text", b"\xff"]:
            self.file.write_bytes(content)
            self.cli("init", "--root", str(self.file), status=2)
            self.cli("init", "--root", str(self.root), status=2)
            self.assertEqual(self.file.read_bytes(), content)
        self.file.unlink()
        self.file.mkdir()
        self.cli("init", "--root", str(self.root), status=2)

    def test_concurrent_edit_is_preserved(self):
        self.file.write_bytes(b"Original")
        system_open = os.open

        def edit_before_append(name, flags):
            if flags & os.O_APPEND:
                self.file.write_bytes(b"Edited by another process")
            return system_open(name, flags)

        with patch.object(os, "open", side_effect=edit_before_append):
            self.cli("init", "--root", str(self.root), status=2)
        self.assertEqual(self.file.read_bytes(), b"Edited by another process")

    def test_code_and_website_blocks_coexist_and_are_checked_independently(self):
        coding = Path(web.__file__).with_name("coding.md").read_text(encoding="utf-8")
        self.assertEqual(self.cli("show", command=web.code_main), coding)
        options = ("--root", str(self.root), "--target", "claude")
        path = self.root / "CLAUDE.md"
        self.cli("init", *options)
        self.cli("check", *options, status=1, command=web.code_main)
        self.cli("init", *options, command=web.code_main)
        pair = BLOCK + "\n<!-- slop-code:begin -->\n" + coding + "<!-- slop-code:end -->\n"
        for command in (web.code_main, web.main):
            self.cli("check", *options, command=command)
            self.cli("init", *options, command=command)
        self.assertEqual(path.read_bytes(), pair.encode())
        custom = pair.replace(coding, "Our coding guidelines\n")
        path.write_bytes(custom.encode())
        self.cli("check", *options)
        for action in ("init", "check"):
            error = self.cli(action, *options, status=1, command=web.code_main)
            self.assertIn("slop-code show", error)
        self.assertEqual(path.read_bytes(), custom.encode())

    def test_compare_command_is_specific_to_code(self):
        compare = Mock()
        compare.main.return_value = 1
        args = ["--base", "main", "--head", "topic", "--json"]
        with patch.dict(sys.modules, {"scorer.verify_compare": compare}):
            self.cli("compare", *args, status=2)
            compare.main.assert_not_called()
            self.assertEqual(web.code_main(["compare", *args]), 1)
            compare.main.assert_called_once_with(args)
        self.assertIn("compare", self.cli("--help", command=web.code_main))

    def test_only_code_forwards_verify_options_and_exit_status(self):
        verify = Mock()
        verify.main.return_value = 7
        with patch.dict(sys.modules, {"scorer.verify": verify}):
            self.cli("verify", "a.py", status=2)
            verify.main.assert_not_called()
            self.assertEqual(web.code_main(["verify", "a.py"]), 7)
            verify.main.assert_called_once_with(["a.py"])
            with patch.object(sys, "argv", ["slop-code", "verify", "--json", "a.py", "b.js"]):
                self.assertEqual(web.code_main(), 7)
            verify.main.assert_called_with(["--json", "a.py", "b.js"])
        self.assertIn("verify", self.cli("--help", command=web.code_main))
        self.assertNotIn("verify", self.cli("--help"))

    def test_only_code_forwards_coverage_arguments_and_exit_status(self):
        with patch("scorer.patch_coverage.main", return_value=2) as review:
            args = ["coverage", "--base", "main", "coverage.json"]
            self.cli(*args, status=2)
            review.assert_not_called()
            self.assertEqual(web.code_main(args), 2)
            review.assert_called_once_with(args[1:])
        self.assertIn("coverage", self.cli("--help", command=web.code_main))
        self.assertNotIn("coverage", self.cli("--help"))
