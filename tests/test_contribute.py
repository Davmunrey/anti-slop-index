# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Plan contributor checks without touching a checkout, fetching or invoking them."""
import io
import json
import runpy
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from scripts import contribute

VALIDATE = "python3 scripts/validate.py"
TESTS = "python3 -m unittest discover -s tests"
INDEX = "python3 scripts/build_index.py"
SITE = "python3 scripts/build_site.py"


class ContributionPlan(unittest.TestCase):
    def invoke(self, *args):
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(contribute.main(args), 0)
        return json.loads(out.getvalue()) if "--json" in args else out.getvalue()

    def invalid(self, *args):
        with redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as result:
            contribute.main(args)
        self.assertEqual(result.exception.code, 2)
        return err.getvalue()

    def test_explicit_paths_do_not_need_git_or_read_the_named_file(self):
        with patch.object(subprocess, "run") as run:
            report = self.invoke("--json", "./index/code/example--repo.json", "index/code/example--repo.json")
            run.assert_not_called()
        self.assertEqual(report["mode"], "paths")
        self.assertEqual(report["paths"], ["index/code/example--repo.json"])
        self.assertEqual(report["rebuild"], [INDEX, SITE])
        self.assertEqual(report["checks"], [VALIDATE, TESTS])
        self.assertIn("ownership", " ".join(report["checklist"]))
        self.assertIn("1 path)", self.invoke("notes.md"))
        self.assertIn("No checks ran", self.invoke("notes.md"))

    def test_mixed_selection_deduplicates_rebuilds_and_only_suggests_dry_evaluations(self):
        report = self.invoke("skills/anti-slop-writing/SKILL.md", "skills/anti-slop-writing/SOURCES.md",
                             "scorer/rules/writing-es.json", "docs/review/index.html", "index/writing.md",
                             "scripts/review/score.js", "--json")
        self.assertEqual(report["rebuild"], [INDEX, SITE])
        self.assertEqual(report["checks"], [
            VALIDATE, TESTS, "python3 evals/run_evals.py --domain writing --runs 3 --dry-run",
            "python3 scripts/check_web_rules.py --evals", "python3 scripts/check_site_browser.py firefox"])
        notes = " ".join(report["checklist"])
        for text in ("human near miss", "--domain writing-es", "SOURCES.md", "800 words",
                     "generated pages", "regression test", "model account"):
            self.assertIn(text, notes)
        self.assertNotIn("ownership", notes)

    def test_skill_without_prompts_and_hostile_names(self):
        text = self.invoke("skills/anti-slop-docs/SKILL.md", "skills/anti-slop-x;ls/SKILL.md",
                           "scorer/rules/writing$(date).json", "file\n::warning::bad", "file\x1b[2J")
        self.assertIn("evaluation prompts for docs", text)
        self.assertIn("- [ ]", text)
        for value in ("run_evals.py", "false_positives.py", ";ls", "$(date)", "::warning", "\x1b", "- [x]"):
            self.assertNotIn(value, text)

    def test_tools_and_generated_files_have_different_guidance(self):
        text = self.invoke("scorer/console/index.html", ".github/workflows/ci.yml", "package.json")
        self.assertIn("disposable database", text)
        self.assertIn("workflow permissions", text)
        self.assertIn("node tests/test_npx.cjs", text)
        self.assertIn(SITE, text)
        self.assertNotIn(SITE, self.invoke("scorer/console_store.py"))
        self.assertIn("pinned commit", self.invoke("Formula/anti-slop.rb"))
        self.assertIn("manual README edits", self.invoke("README.md"))
        self.assertIn(INDEX, self.invoke("evals/results/new/scores.json"))
        self.assertIn(SITE, self.invoke("research/star-history/bootstrap.json"))
        for name in ("scripts/directory.css", "scripts/build_site.py", "evals/compare.json",
                     "scorer/case_replay.py", "examples/maintenance/fee.json"):
            self.assertEqual(self.invoke(name, "--json")["rebuild"], [SITE])
        self.assertIn("generated pages", self.invoke("index/code.md"))
        self.assertEqual(self.invoke("scorer/rules/code.json", "--json")["rebuild"], [SITE])

    def test_refuse_ambiguous_path_and_mode_combinations(self):
        for args in (("",), ("a/../b",), ("/outside/file",), ("C:/file",), ("a\\b",), ("./",),
                     ("--base", "main", "notes"), ("--staged", "notes"), ("--base", "main", "--staged")):
            with self.subTest(args=args):
                self.invalid(*args)

    def _git(self, *results):
        return patch.object(subprocess, "run", side_effect=[
            subprocess.CompletedProcess([], 0, stdout=result, stderr=b"") for result in results])

    def test_worktree_includes_staged_untracked_and_deleted_names_once(self):
        with self._git(b"gone\0a b\0", b"a b\0new\nfile\0") as run:
            report = self.invoke("--json")
        self.assertEqual(report["mode"], "worktree")
        self.assertEqual(report["paths"], ["a b", "gone", "new\nfile"])
        self.assertEqual(run.call_count, 2)
        diff, extra = (call.args[0] for call in run.call_args_list)
        for flag in ("--cached", "--no-renames", "--no-ext-diff", "--no-textconv"):
            self.assertIn(flag, diff)
        for flag in ("--modified", "--others", "--exclude-standard"):
            self.assertIn(flag, extra)
        for call in run.call_args_list:
            for flag in ("--no-lazy-fetch", "--no-optional-locks", "core.fsmonitor=false", "-z"):
                self.assertIn(flag, call.args[0])
            self.assertIn("protocol.allow=never", call.args[0])
            self.assertNotIn("shell", call.kwargs)

    def test_staged_only_and_clean_worktree(self):
        with self._git(b"a\0") as run:
            self.assertIn("staged changes", self.invoke("--staged"))
        run.assert_called_once()
        with self._git(b"", b""):
            self.assertIn("No changed paths", self.invoke())
        with self._git(b""):
            self.assertEqual(self.invoke("--staged", "--json")["checks"], [])

    def test_base_uses_local_object_id_and_never_checks_out_a_branch(self):
        oid = "a" * 40
        with self._git(b"refs/remotes/origin/main\n", oid.encode() + b"\n", b"a\0b\0") as run:
            self.assertIn("committed changes (2 paths)", self.invoke("--base", "origin/main~1"))
        self.assertEqual(run.call_count, 3)
        lookup, rev, diff = (call.args[0] for call in run.call_args_list)
        self.assertEqual(lookup[-2:], ["--end-of-options", "origin/main"])
        self.assertEqual(rev[-2:], ["--end-of-options", "refs/remotes/origin/main~1^{commit}"])
        self.assertEqual(diff[-4:], ["--merge-base", oid, "HEAD", "--"])

    def test_failures_never_look_like_a_clean_diff(self):
        with self._git() as run:
            self.invalid("--base=--output=bad")
            run.assert_not_called()
        with self._git(b"not-a-commit"):
            self.invalid("--base", "main")
        with self._git(b"truncated"):
            self.invalid("--staged")
        with self._git(b""):
            self.invalid("--base", "ambiguous")
        failure = subprocess.CompletedProcess([], 1, stdout=b"", stderr=b"private_name")
        with patch.object(subprocess, "run", return_value=failure):
            self.assertNotIn("private_name", self.invalid("--base", "main"))
        for error in (OSError(), FileNotFoundError()):
            with patch.object(subprocess, "run", side_effect=error):
                self.assertIn("pass paths", self.invalid())
        with patch.object(contribute, "ROOT", contribute.ROOT.parent):
            self.assertIn("pass paths", self.invalid())

    def test_static_review_gets_a_network_boundary_check(self):
        for path in ("examples/amplify/app/app.js", "tests/amplify_browser.cjs"):
            plan = self.invoke(path, "--json")
            self.assertIn("node tests/amplify_browser.cjs", plan["checks"])
            self.assertIn(SITE, plan["rebuild"])

    def test_hosting_specs_remind_contributors_to_check_the_output(self):
        for path in ("scripts/build_amplify.py", "examples/amplify/amplify.yml", "examples/amplify/customHttp.yml"):
            self.assertIn("response headers", " ".join(self.invoke(path, "--json")["checklist"]))

    def test_main_prints_a_checklist_without_running_commands(self):
        with patch.object(sys, "argv", ["contribute", "README.md"]), redirect_stdout(io.StringIO()) as out, \
                self.assertRaises(SystemExit) as result:
            runpy.run_path(contribute.__file__, run_name="__main__")
        self.assertEqual(result.exception.code, 0)
        self.assertIn("- [ ]", out.getvalue())
