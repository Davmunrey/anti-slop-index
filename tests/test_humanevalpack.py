# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the offline comparison without depending on external code or data."""
import hashlib
import io
import json
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-humanevalpack/check.py"
with patch.object(sys, "path", sys.path.copy()):
    EVAL = runpy.run_path(str(SCRIPT))
ROW = {"task_id": "Go/0", "bug_type": "operator misuse", "declaration": "func inc(n int) int {\n",
       "buggy_solution": "return n - 1\n}", "canonical_solution": "return n + 1\n}", "test": "unused", "import": ""}
CLEAR = {"edit": [], "other": []}


class HumanEvalPack(unittest.TestCase):
    def test_hash_count_and_position_must_match_before_review(self):
        reader = EVAL["read_pack"]
        with tempfile.TemporaryDirectory() as folder, patch.dict(reader.__globals__, TASKS=1):
            path = Path(folder) / "rows"
            for rows in ([ROW], [], [dict(ROW, task_id="Go/1")], [dict(ROW, test="")]):
                data = b"".join(json.dumps(row).encode() + b"\n" for row in rows)
                path.write_bytes(data)
                sha = hashlib.sha256(data).hexdigest()
                if rows == [ROW]:
                    self.assertEqual(reader(path, "Go", sha), rows)
                else:
                    with self.assertRaises(ValueError):
                        reader(path, "Go", sha)
            for bad in (path, Path(folder)):
                with self.assertRaises(ValueError):
                    reader(bad, "Go", "0" * 64)

    def test_reject_missing_and_oversized_samples_before_parsing(self):
        reader = EVAL["read_pack"]
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "missing.jsonl"
            with self.assertRaises(FileNotFoundError):
                reader(target, "Go", "0" * 64)
            data = b"x" * (EVAL["LIMIT"] + 1)
            target.write_bytes(data)
            with patch.object(Path, "open", side_effect=AssertionError), self.assertRaises(ValueError):
                reader(target, "Go", hashlib.sha256(data).hexdigest())

    def test_missing_lines_do_not_gain_the_neighbor_or_unchanged_context(self):
        edits = EVAL["edits"]
        self.assertEqual(edits("a\nc\n", "a\nb\nc\n"), (set(), {2}))
        self.assertEqual(edits("a\nb\nc\n", "a\nc\n"), ({2}, set()))
        self.assertEqual(edits("a\nb\nc\n", "a\nd\ne\nc\n"), ({2}, {2, 3}))
        with self.assertRaises(ValueError):
            edits("a\n" * 1025, "a")

    def test_paired_candidates_and_controls(self):
        summarize = EVAL["summarize"]
        hit = {"edit": [["findings", "ONE", 1]], "other": []}
        note = {"edit": [["advice", "TWO", 2]], "other": []}
        repeated = {"edit": [], "other": hit["edit"]}
        rows = [(hit, CLEAR), (note, CLEAR), (hit, hit), (hit, repeated), (CLEAR, note),
                (CLEAR, {"error": "unsupported"}), ({"error": "unavailable"}, CLEAR)]
        result = summarize([{"original": a, "reference": b, "no_target": not a.get("edit")} for a, b in rows])
        self.assertEqual(result, {"total": 7, "checked": 5, "unavailable": 1, "unsupported": 1, "no_target": 1,
                                  "original_edit": 4, "reference_edit": 2, "reference_anywhere": 3,
                                  "candidate_finding": 1, "candidate_advice_only": 1})

    def test_no_samples_in_output_and_no_shared_context_across_sides(self):
        runner = EVAL["run"]
        verify = EVAL["verify"]
        finding = {"rule": "ONE", "line": 3, "problem": "private"}
        report = {"file": "snippet.go", "status": "findings", "checks": ["tree"], "findings": [finding],
                  "advice": [{"rule": "TWO", "line": 1}]}
        packs = {"go": ("Go", "go", "unused")}
        with patch.dict(runner.__globals__, PACKS=packs, read_pack=lambda *_: [ROW]), \
                patch.object(verify, "check_input", side_effect=[report, dict(report, findings=[], advice=[])]) as scan:
            data = runner(Path("unused"))
        self.assertEqual(data["languages"]["Go"]["candidate_finding"], 1)
        self.assertEqual(data["by_bug_type"]["operator misuse"], data["languages"]["Go"])
        first, second = [call.args for call in scan.call_args_list]
        self.assertIsNot(first[2], second[2])
        self.assertEqual(first[2].select_added(range(1, 5)), {3})
        self.assertNotIn("private", json.dumps(data))
        self.assertNotIn("return n", json.dumps(data))

    def test_partial_checks_and_unavailable_tools_cannot_count_as_success(self):
        for suffix, error, report in (
            ("py", "unsupported", {"edge_checks_limited": True}),
            ("py", "unsupported", {}),
            ("js", "unsupported", {"findings": [{"rule": "invalid-syntax"}]}),
            ("java", "unsupported", {}),
            ("js", "unavailable", {"status": "incomplete"}),
        ):
            raw = {"file": "snippet." + suffix, "status": "passed", "findings": [], **report}
            with patch.object(EVAL["verify"], "check_input", return_value=raw):
                self.assertEqual(EVAL["inspect"](suffix, "", set()), {"error": error})

    def test_cli_fails_closed_and_can_print_an_incomplete_report(self):
        main = EVAL["main"]
        with patch.object(sys, "argv", ["check.py", "unused"]), redirect_stderr(io.StringIO()), \
                redirect_stdout(io.StringIO()) as output, patch.object(EVAL["verify"], "inspect_types") as parser:
            parser.return_value = None
            self.assertEqual(main(), 2)
            parser.return_value = ("tree", [])
            with tempfile.TemporaryDirectory() as empty:
                sys.argv[1] = empty
                self.assertEqual(main(), 2)
            self.assertEqual(output.getvalue(), "")
            report = {"languages": {"Python": {"unavailable": 1}}}
            with patch.dict(main.__globals__, run=lambda _: report):
                self.assertEqual(main(), 2)
                self.assertEqual(json.loads(output.getvalue()), report)
                report["languages"]["Python"]["unavailable"] = 0
                self.assertEqual(main(), 0)
