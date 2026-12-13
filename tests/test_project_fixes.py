# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the frozen historical labels and the two different counting criteria."""
import hashlib
import io
import json
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-projects/check.py"
with patch.object(sys, "path", sys.path.copy()):
    PROJECTS = runpy.run_path(str(SCRIPT))

OLD = "// context\n" * 1400 + "private_name();\nother();\n"
NEW = "// context\n" * 1400 + "fixed();\nchanged();\n"


def oid(text):
    data = text.encode()
    return hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


class ProjectFixes(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.run_report = PROJECTS["run"]
        self.env = self.run_report.__globals__
        self.row = {"repo": "eslint/eslint", "commit": "a" * 40, "parent": "b" * 40,
                    "before": oid(OLD), "after": oid(NEW), "path": "lib/sample.ts",
                    "lines": [1401], "cause": "private note", "test": "tests/sample.ts"}
        self.parent = self.row["parent"]
        self.test_path = self.row["test"]
        self.mode = "100644"
        self.patch = "@@ -1401,2 +1401,2 @@"
        self.blobs = {oid(OLD): OLD, oid(NEW): NEW}
        self.scan = Mock(side_effect=AssertionError)
        for context in (patch.dict(self.env, HERE=self.folder, git=self.git),
                        patch.object(PROJECTS["repo_graph"], "_git", self.read),
                        patch.dict(PROJECTS["REVIEW"], inspect=self.scan)):
            context.start()
            self.addCleanup(context.stop)
        self.freeze([self.row])

    def freeze(self, rows):
        raw = json.dumps(rows, indent=2).encode()
        self.env["DIGEST"] = hashlib.sha256(raw).hexdigest()
        (self.folder / "pairs.json").write_bytes(raw.replace(b"\n", b"\r\n"))

    def git(self, root, *args):
        self.assertEqual(root, self.folder / "large-eslint.git")
        if args[0] == "rev-parse":
            self.assertEqual(args[-1], self.row["commit"] + "^1")
            return self.parent
        if "ls-tree" in args:
            self.assertIn("--literal-pathspecs", args)
            source = OLD if args[-3] == self.row["parent"] else NEW
            return f"{self.mode} blob {oid(source)} {len(source)}\tlib/sample.ts\0"
        self.assertIn("--no-ext-diff", args)
        self.assertIn("--no-textconv", args)
        if "diff-tree" in args:
            return self.test_path + "\0"
        self.assertEqual(args[-3:], ("-U0", oid(OLD), oid(NEW)))
        return self.patch

    def read(self, root, operation, sha):
        self.assertEqual(operation, "blob")
        return self.blobs[sha]

    def test_large_file_uses_labels_on_original_and_all_changes_on_fix(self):
        self.scan.side_effect = [{"edit": [["advice", "RULE", 1401]], "other": []},
                                 {"edit": [["findings", "OTHER", 1402]], "other": []}]
        report = self.run_report(self.folder)
        self.assertEqual([x.args for x in self.scan.call_args_list], [("ts", OLD, {1401}), ("ts", NEW, {1401, 1402})])
        self.assertNotIn("private", json.dumps(report))
        counts = report["projects"]["eslint/eslint"]
        self.assertEqual(counts, report["totals"])
        self.assertEqual((counts["target_only"], counts["reference_edit"], counts["candidate_advice_only"]), (1, 1, 0))

    def test_rule_persists_elsewhere_and_missing_analysis_cannot_earn_credit(self):
        self.row["test"] = None
        self.freeze([self.row])
        hit = {"edit": [["findings", "RULE", 1401]], "other": []}
        self.scan.side_effect = [hit, {"edit": [], "other": hit["edit"]}, hit, {"error": "unsupported"}]
        for expected in [0, 1]:
            counts = self.run_report(self.folder)["totals"]
            self.assertEqual((counts["target_only"], counts["candidate_finding"], counts["unsupported"]),
                             (0, 0, expected))

    def test_reject_modified_manifest_duplicate_commits_and_invalid_targets(self):
        with patch.dict(self.env, DIGEST="0" * 64), self.assertRaises(ValueError):
            self.run_report(self.folder)
        for rows in ([self.row, self.row], [dict(self.row, path="../lib/sample.ts")],
                     [dict(self.row, lines=[True])], [dict(self.row, before="main")]):
            self.freeze(rows)
            with self.assertRaises(ValueError):
                self.run_report(self.folder)
        self.scan.assert_not_called()

    def test_input_errors_stay_in_the_denominator_without_being_scored(self):
        for key, value in [("parent", "c" * 40), ("test_path", ""), ("mode", "120000"),
                           ("patch", "@@ -1 +1 @@"), ("patch", "@@ -1401 +9,99999 @@"),
                           ("blobs", {oid(OLD): OLD.upper()})]:
            with self.subTest(key=key), patch.object(self, key, value):
                counts = self.run_report(self.folder)["totals"]
                self.assertEqual((counts["total"], counts["checked"], counts["unavailable"]), (1, 0, 1))
        self.scan.assert_not_called()

    def test_reversals_exercise_both_directions_without_counting_a_detection(self):
        module = PROJECTS["verify_history"]
        match = {"commit": self.row["commit"], "test": self.row["test"]}
        answers = [{"matches": [match], "limited": True}, {"matches": [], "limited": False}]
        with patch.object(module, "review", side_effect=answers) as compare, \
                patch.object(sys, "argv", ["check.py", str(self.folder), "--reversals"]), \
                redirect_stdout(io.StringIO()) as out:
            self.assertEqual(PROJECTS["main"](), 0)
        self.assertEqual([x.args[1] for x in compare.call_args_list],
                         [{"lib/sample.ts": (oid(NEW), oid(OLD))}, {"lib/sample.ts": (oid(OLD), oid(NEW))}])
        self.assertEqual(json.loads(out.getvalue())["totals"],
                         {"suggestion": 1, "exact": 1, "control": 0, "limited": 1})
        self.scan.assert_not_called()

    def test_exit_codes_and_redacted_diagnostics(self):
        main = PROJECTS["main"]
        with patch.object(sys, "argv", ["check.py", str(self.folder)]), redirect_stderr(io.StringIO()) as err, \
                redirect_stdout(io.StringIO()) as out, \
                patch.object(PROJECTS["REVIEW"]["verify"], "inspect_types") as parser:
            parser.return_value = None
            self.assertEqual(main(), 2)
            parser.return_value = ("tree", [])
            with patch.dict(self.env, DIGEST="wrong"):
                self.assertEqual(main(), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertNotIn(str(self.folder), err.getvalue())
            with patch.object(self, "test_path", "absent"):
                self.assertEqual(main(), 2)
                self.assertEqual(json.loads(out.getvalue())["totals"]["unavailable"], 1)
            self.scan.side_effect = [{"edit": [], "other": []}] * 2
            self.assertEqual(main(), 0)
