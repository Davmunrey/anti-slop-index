# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Offline command tests. Only the model process is simulated during a run."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals"))
import analyze  # noqa: E402
import blind_sheet  # noqa: E402
import check_outcomes  # noqa: E402
import run_evals  # noqa: E402


class Commands(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def invoke(self, entry, *args):
        self.stdout, self.stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(self.stdout), redirect_stderr(self.stderr):
            return entry(*args)


class Runner(Commands):
    def setUp(self):
        super().setUp()
        prompts = self.root / "prompts"
        prompts.mkdir()
        (prompts / "code.json").write_text(json.dumps({
            "system": "Write Python.",
            "prompts": [{"id": "copy", "prompt": "Copy a list.", "ext": "py"},
                        {"id": "other", "prompt": "Describe a list."}],
        }), encoding="utf-8")
        skills = self.root / "skills"
        (skills / "anti-slop-code").mkdir(parents=True)
        (skills / "anti-slop-code/SKILL.md").write_text(
            "---\nname: test\n---\nUse a slice.\n", encoding="utf-8")

        paths = patch.multiple(run_evals, ROOT=self.root, PROMPTS_DIR=prompts, SKILLS_DIR=skills)
        paths.start()
        self.addCleanup(paths.stop)
        process = patch.object(run_evals.subprocess, "run", side_effect=AssertionError("unexpected call"))
        self.model = process.start()
        self.addCleanup(process.stop)
        lookup = patch.object(run_evals.shutil, "which", return_value=None)
        self.which = lookup.start()
        self.addCleanup(lookup.stop)

    def runner(self, *args):
        with patch.object(sys, "argv", ["run_evals.py", *args]):
            return self.invoke(run_evals.main)

    def test_preview_and_export_do_not_need_a_model(self):
        options = ("--only", "copy", "--runs", "2")
        self.assertEqual(self.runner(*options, "--dry-run"), 0)
        self.assertIn("4 model calls", self.stdout.getvalue())
        self.assertNotIn("other", self.stdout.getvalue())
        self.assertEqual(self.runner(*options, "--dump-jobs"), 0)
        jobs = json.loads(self.stdout.getvalue())
        self.assertEqual(len(jobs), 4)
        self.assertEqual({(j["run"], j["arm"]) for j in jobs},
                         {(1, "baseline"), (1, "skill"), (2, "baseline"), (2, "skill")})
        for job in jobs:
            self.assertEqual(job["prompt"], "Copy a list.")
            extra = "\n\nUse a slice." if job["arm"] == "skill" else ""
            self.assertEqual(job["system"], "Write Python." + extra)
        self.which.assert_not_called()
        self.model.assert_not_called()
        self.assertFalse((self.root / "evals").exists())

    def test_missing_cli_leaves_no_archive(self):
        self.assertEqual(self.runner("--domain", "code"), 2)
        self.assertIn("command was not found", self.stderr.getvalue())
        self.model.assert_not_called()
        self.assertFalse((self.root / "evals").exists())

    def test_paired_run_saves_only_code_and_can_be_rescored(self):
        self.which.return_value = "claude"
        code = "def copy(items):\n    return items[:]\n"
        reply = f"An example\n```py\nx = 1\n```\nThe function\n```python\n{code}```\n"
        self.model.side_effect = None
        self.model.return_value = subprocess.CompletedProcess([], 0, stdout=reply)
        self.assertEqual(self.runner("--only", "copy", "--model", "offline", "--timeout", "8",
                                     "--runs", "2", "--jobs", "1"), 0)
        self.assertEqual(self.model.call_count, 4)
        for call in self.model.call_args_list:
            command = call.args[0]
            self.assertIn("--safe-mode", command)
            self.assertEqual(command[command.index("--tools") + 1], "")
            self.assertEqual(command[command.index("--model") + 1], "offline")
            self.assertEqual(call.kwargs["timeout"], 8)
        [folder] = (self.root / "evals/runs").iterdir()
        rows = json.loads((folder / "results.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 4)
        for result in rows:
            self.assertNotIn("system", result)
            self.assertEqual(result["file"], f'code/copy.{result["arm"]}.{result["run"]}.py')
            self.assertEqual((folder / result["file"]).read_text(encoding="utf-8"), code)
        summary = (folder / "results.md").read_text(encoding="utf-8")
        self.assertIn("lowest and highest", self.stdout.getvalue())
        self.assertEqual(self.runner("--score", str(folder)), 0)
        self.assertEqual((folder / "results.md").read_text(encoding="utf-8"), summary)
        self.assertEqual(self.model.call_count, 4)

    def test_failed_calls_preserve_diagnostics_without_fake_scores(self):
        self.which.return_value = "claude"
        self.model.side_effect = [subprocess.CompletedProcess([], 1, stderr="Not logged in " + "x" * 500),
                                  subprocess.TimeoutExpired("claude", 15)]
        self.assertEqual(self.runner("--only", "copy", "--jobs", "1"), 1)
        self.assertIn("sign in", self.stderr.getvalue())
        self.assertIn("failed | failed", self.stdout.getvalue())
        [folder] = (self.root / "evals/runs").iterdir()
        failed, timeout = json.loads((folder / "results.json").read_text(encoding="utf-8"))
        self.assertEqual(len(failed["error"]), 300)
        self.assertIn("timed out", timeout["error"])
        for row in (failed, timeout):
            self.assertNotIn("score", row)
            self.assertNotIn("system", row)
        self.assertEqual(list((folder / "code").iterdir()), [])

    def test_unrelated_files_do_not_count_as_replies(self):
        replies = self.root / "replies"
        for name in ("writing/x.draft.1.md", "unknown/x.skill.1.txt"):
            (replies / name).parent.mkdir(parents=True)
            (replies / name).write_text("Ignore me.", encoding="utf-8")
        self.assertEqual(self.runner("--score", str(replies)), 2)
        self.assertIn("no replies found", self.stderr.getvalue())
        self.assertFalse((replies / "results.json").exists())


class OutcomeReports(Commands):
    def test_json_identifies_which_repeat_broke_and_which_stayed_broken(self):
        path = self.root / "report.json"
        rows = [{"case": "search", "run": number, "baseline": {"checks": {"empty": passed}},
                 "candidate": {"checks": {"empty": False}}} for number, passed in [(5, True), (2, False)]]
        path.write_text(json.dumps(rows), encoding="utf-8")
        self.assertEqual(self.invoke(check_outcomes.main, [str(path), "--json", "--fail-on-regression"]), 1)
        [check] = json.loads(self.stdout.getvalue())["checks"]
        self.assertEqual(check["regressions"], [5])
        self.assertEqual(check["remaining_failures"], [2])
        self.assertEqual(self.invoke(check_outcomes.main, [str(path)]), 0)
        self.assertIn("| `search` | `empty` | 2 | 1 | 0 | 1 |", self.stdout.getvalue())

    def test_bad_files_cannot_emit_a_partial_summary(self):
        path = self.root / "input.json"
        for data, message in [(None, "UTF-8"), ("[", "invalid JSON"),
                              ('[{"checks":{"x":true,"x":false}}]', "duplicate JSON key")]:
            with self.subTest(data=data):
                if data is not None:
                    path.write_text(data, encoding="utf-8")
                with self.assertRaises(SystemExit) as caught:
                    self.invoke(check_outcomes.main, [str(path)])
                self.assertEqual(caught.exception.code, 2)
                self.assertIn(message, self.stderr.getvalue())
                self.assertFalse(self.stdout.getvalue())


class ArchiveChecks(Commands):
    def test_rescored_markdown_shows_removed_matches_and_rejects_empty_replies(self):
        (self.root / "writing").mkdir()
        rows = []
        for arm, text in [("baseline", "I hope this helps!"), ("skill", "We close at six.")]:
            name = f"writing/close.{arm}.1.md"
            (self.root / name).write_text(text, encoding="utf-8")
            rows.append({"domain": "writing", "id": "close", "run": 1, "arm": arm,
                         "ext": "md", "file": name})
        (self.root / "results.json").write_text(json.dumps(rows), encoding="utf-8")
        args = [str(self.root), "--rescore"]
        self.assertEqual(self.invoke(analyze.main, args), 0)
        self.assertRegex(self.stdout.getvalue(), r"\| writing \| W004 .* \| 1 \| 0 \| -1 \|")
        with self.assertRaisesRegex(ValueError, "invalid extension"):
            analyze.rescore(self.root, dict(rows[1], ext="../md"))
        (self.root / rows[1]["file"]).write_text("  \n", encoding="utf-8")
        with self.assertRaises(SystemExit) as caught:
            self.invoke(analyze.main, args)
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("empty reply", self.stderr.getvalue())

    def test_invalid_archive_entries_cannot_disappear_in_a_report(self):
        valid = {"domain": "writing", "arm": "skill", "run": 1, "id": "a", "score": 0, "size": 1}
        for data, message in [([], "nonempty"), ([dict(valid, arm="other")], "arm"),
                              ([dict(valid, domain="unknown")], "unknown domain"),
                              ([dict(valid, run=True)], "positive run")]:
            with self.subTest(data=data), self.assertRaisesRegex(ValueError, message):
                (self.root / "results.json").write_text(json.dumps(data), encoding="utf-8")
                analyze.analyze(self.root, set())
        (self.root / "results.json").write_text(json.dumps([valid]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "no matching results"):
            analyze.analyze(self.root, {"code"})

    def test_blind_sheet_needs_a_pair(self):
        out = self.root / "sheet"
        self.assertEqual(self.invoke(blind_sheet.main, [str(self.root), "--out", str(out)]), 1)
        self.assertIn("both arms", self.stdout.getvalue())
        self.assertFalse(out.exists())
        with self.assertRaises(SystemExit) as caught:
            self.invoke(blind_sheet.main, [str(self.root), str(out)])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("one results folder", self.stderr.getvalue())

    def test_tally_rejects_an_invalid_vote_instead_of_counting_a_tie(self):
        key = self.root / "key.json"
        key.write_text(json.dumps({"pairs": {"P01": {"domain": "code", "prompt": "copy",
                                                      "A": "skill", "B": "baseline"}}}), encoding="utf-8")
        votes = self.root / "votes.csv"
        notes = self.root / "notes.md"
        notes.write_text("No votes here.", encoding="utf-8")
        votes.write_text("rater,pair,choice,reason\na,P01,C,unclear\nb,P01,,\n", encoding="utf-8")
        self.assertEqual(self.invoke(blind_sheet.main, ["--tally", str(key), str(notes), str(votes)]), 1)
        report = self.stdout.getvalue()
        self.assertIn("no answers found", report)
        self.assertIn("P01 has choice 'C'", report)
        self.assertEqual(report.count("skipped:"), 1)

    def test_page_votes_distinguish_bad_choices_from_abstentions(self):
        domain = self.root / "writing"
        domain.mkdir()
        config = self.root / "compare.json"
        area = {"domain": "writing", "baseline": str(self.root), "skill": str(self.root)}
        config.write_text(json.dumps({"run": 1, "areas": [area]}), encoding="utf-8")
        ids = []
        for arm, text in (("baseline", "Before"), ("skill", "After")):
            reply = domain / f"note.{arm}.1.md"
            reply.write_text(text, encoding="utf-8")
            ids.append(blind_sheet.reply_id(reply))
        votes = self.root / "votes.csv"
        pair = f"writing/note,{ids[0]},{ids[1]}"
        votes.write_text(f"rater,pair,a,b,choice\na,{pair},X\nb,{pair},\nc,{pair},none\n",
                         encoding="utf-8")
        self.assertEqual(self.invoke(blind_sheet.main, ["--tally", str(config), str(votes)]), 0)
        report = self.stdout.getvalue()
        self.assertIn("writing/note has choice 'X'", report)
        self.assertEqual(report.count("skipped:"), 1)
        self.assertIn("| all | 0 | 0 | 1 | 1 |", report)
