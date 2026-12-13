# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review coverage from local fixtures without importing or executing the changed files."""
import io
import json
import os
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scorer import slop_score, web


def row(executed, missing, excluded=None):
    return {"executed_lines": executed, "missing_lines": missing, "excluded_lines": excluded or []}


class PatchCoverage(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.report = self.root / "coverage.json"
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)

    def cli(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = web.code_main(["coverage", "--base", "HEAD", *args, str(self.report)])
            except SystemExit as exc:
                code = exc.code
        self.assertEqual(code, status, err.getvalue() + out.getvalue())
        return out.getvalue() + err.getvalue()

    def compare(self, changes, files, *args, status=0):
        self.report.write_text(json.dumps({"files": files}), encoding="utf-8")
        paths = {self.root / name: lines for name, lines in changes.items()}
        with patch.object(slop_score, "_git", return_value=str(self.root)), \
                patch.object(slop_score, "changed_lines", return_value=paths) as changed:
            output = self.cli(*args, status=status)
            changed.assert_called_once_with("HEAD", self.root)
            return output

    def test_intersection_ignores_unchanged_unreported_excluded_and_non_python_lines(self):
        output = self.compare({"a.py": {2, 3, 4, 5}, "b.js": None, "new.py": None},
                              {"a.py": row([2, 4], [1, 3], [4]),
                               str(self.root / "new.py"): row([1, 2], [6, 3])})
        self.assertIn("3/6 (50.0%)", output)
        self.assertIn('"a.py"  L3', output)
        self.assertIn('"new.py"  L3, L6', output)
        self.assertNotIn("L1", output)
        self.assertNotIn("b.js", output)
        self.assertIn("Changed Python files in the report  2/2", output)
        self.assertIn("Untracked files counted from report entries only  1", output)

    def test_only_changed_exclusions_and_unlisted_lines_are_counted(self):
        # A multiline expression can have just one entry in coverage.py.
        out = self.compare({"a.py": {3, 5, 11, 13, 14, 15}, "b.py": {1}},
                           {"a.py": row([1, 2, 8, 9, 15, 16, 17], [], [13, 14, 18]),
                            "b.py": row([1], [], [1])})
        self.assertIn("1/1 (100.0%)", out)
        self.assertIn("Changed lines excluded from coverage  3", out)
        self.assertIn("Tracked changes without a line entry in reported files  3", out)
        self.assertNotIn("Untracked", out)

    def test_untracked_files_only_count_reported_lines(self):
        out = self.compare({"new.py": None}, {"new.py": row([3], [8], [5])})
        self.assertIn("1/2 (50.0%)", out)
        self.assertIn("Changed lines excluded from coverage  1", out)
        self.assertNotIn("without a line entry", out)
        self.assertIn("Untracked files counted from report entries only  1", out)

    def test_rounding_never_claims_full_or_zero_coverage_for_a_mixed_result(self):
        many = list(range(2, 2002))
        for executed, missing, expected in ((many, [1], "2000/2001 (>99.9%)"),
                                            ([1], many, "1/2001 (<0.1%)"),
                                            ([], [1], "0/1 (0.0%)")):
            with self.subTest(expected=expected):
                out = self.compare({"a.py": None}, {"a.py": row(executed, missing)})
                self.assertIn(expected, out)
                self.assertIn("Uncovered", out)

    def test_unmeasured_files_make_the_result_incomplete_even_with_full_measured_coverage(self):
        output = self.compare({"ok.py": {2}, "new\n##[message].py": None}, {"ok.py": row([2], [])}, status=2)
        self.assertIn("Unmeasured", output)
        self.assertIn("Incomplete", output)
        self.assertIn("Changed Python files in the report  1/2", output)
        self.assertIn("1/1", output)
        self.assertNotIn("##[", output)
        self.assertNotIn("new\n", output)

    def test_no_python_changes_are_distinct_from_unmeasured_files(self):
        out = self.compare({"new.js": None}, {})
        self.assertIn("No changed Python files in scope", out)
        self.assertIn("n/a", out)
        self.assertNotIn("0/0", out)

    def test_zero_statements_is_not_a_perfect_score(self):
        out = self.compare({"notes.py": {1}}, {"notes.py": row([2], [4])})
        self.assertIn("n/a", out)
        self.assertNotIn("%", out)

    def test_directory_filters_use_whole_path_components(self):
        for name in ("src", "evals"):
            (self.root / name).mkdir()
        out = self.compare({"src/a.py": None, "evals/b.py": None, "src2/a.py": None, "evals/runs/c.py": None},
                           {"src/a.py": row([1], []), "evals/b.py": row([], [5])},
                           "--include", "src", "--include", "evals", "--exclude", "evals/runs")
        self.assertIn("1/2", out)
        self.assertIn("evals/b.py", out)
        self.assertIn("Changed Python files in the report  2/2", out)

    def test_missing_and_malformed_reports_fail_without_echoing_content(self):
        with patch.object(slop_score, "_git", return_value=str(self.root)), \
                patch.object(slop_score, "changed_lines", return_value={}):
            self.assertIn("coverage.py", self.cli(status=2))
            for report in ("private contents", "[]", '{"files":{},"files":{}}'):
                self.report.write_text(report, encoding="utf-8")
                out = self.cli(status=2)
                self.assertIn("coverage.py", out)
                self.assertNotIn("private contents", out)
        for record in (None, {}, {"missing_lines": []}, row([1], [1]), row([False], []),
                       row([1, 1], []), row([], [0]), row("1", [])):
            with self.subTest(record=record):
                self.compare({}, {"a.py": record}, status=2)

    def test_bad_refs_and_filters_do_not_create_empty_successes(self):
        self.cli("--base=-v", status=2)
        self.assertIn("Git", self.cli(status=2))
        with patch.object(slop_score, "_git", return_value=str(self.root)), \
                patch.object(slop_score, "changed_lines", return_value={}):
            self.assertIn("inside", self.cli("--exclude", "..", status=2))
            self.assertIn("exist", self.cli("--include", "missing", status=2))

    def test_ci_entry_point_requires_a_git_repository(self):
        args = ["patch_coverage", "--base", "HEAD", "coverage.json"]
        with patch.object(sys, "argv", args), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            runpy.run_module("scorer.patch_coverage", run_name="__main__")
        self.assertEqual(error.exception.code, 2)

    def test_real_git_worktree_includes_new_files_and_only_edited_lines(self):
        # Do not let an inherited GIT_DIR, index or user hook change another checkout.
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        clean.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TEMPLATE_DIR="")
        environment = patch.dict(os.environ, clean, clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        hooks = self.root / "no-hooks"
        hooks.mkdir()

        def git(*args):
            slop_score._git(["-c", f"core.hooksPath={hooks}", "-c", "user.name=ci",
                             "-c", "user.email=ci@example.invalid", *args], self.root)

        git("init")
        self.assertEqual(Path(slop_score._git(["rev-parse", "--show-toplevel"], self.root).strip()), self.root)
        tracked = self.root / "app.py"
        tracked.write_text("unchanged = 1\nvalue = 2\n", encoding="utf-8")
        git("add", "app.py")
        git("commit", "-m", "base")
        tracked.write_text("unchanged = 1\nvalue = 3\n", encoding="utf-8")
        Path("new.py").write_text("raise Exception('never execute')\n", encoding="utf-8")
        data = {"files": {"app.py": row([2], [1]), "new.py": row([], [1])}}
        self.report.write_text(json.dumps(data), encoding="utf-8")
        out = self.cli()
        self.assertIn("1/2", out)
        self.assertIn('"new.py"  L1', out)
        self.assertNotIn("app.py", out)
        self.assertNotIn("never execute", out)
