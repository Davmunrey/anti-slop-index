# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the offline BugsJS reader, paired comparisons and alignment checks."""
import hashlib
import io
import json
import os
import runpy
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-express/check.py"
with patch.object(sys, "path", sys.path.copy()):
    EXPRESS = runpy.run_path(str(SCRIPT))

ROOT = Path("unused")
PREFIX = "// example\n" * 1024
FILES = ["read();\n", "check();\nread();\n", PREFIX + "private_name();\n", PREFIX + "a();\nb();\n"]


def digest(rows):
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


class Express(unittest.TestCase):
    def setUp(self):
        self.runner = EXPRESS["run"]
        self.env = self.runner.__globals__
        self.commits = [str(n) * 40 for n in range(1, 5)]
        self.blobs = {}
        for source in FILES:
            data = source.encode()
            oid = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
            self.blobs[oid] = source
        ids = list(self.blobs)
        manifest = [(1, *self.commits[:2], "lib/a.js", *ids[:2]), (2, *self.commits[2:], "lib/b.js", *ids[2:])]
        self.raw = {old: f":100644 100644 {a} {b} M\0{path}\0" for _, old, _, path, a, b in manifest}
        self.hunk = "@@ -1025 +1025,2 @@\n-private_name();\n+a();\n+b();\n"
        pins = {"TASKS": 2, "INVENTORY": digest(manifest),
                "PACKET": hashlib.sha256("".join(FILES).encode()).hexdigest(),
                "ALIGNMENT": digest([(1, "local", [], [1]), (2, "git", [1025], [1025, 1026])])}
        self.scan = Mock(side_effect=AssertionError)
        for context in (patch.dict(os.environ, {}, clear=True), patch.dict(self.env, pins),
                        patch.object(EXPRESS["slop_score"], "_git", self.read),
                        patch.dict(EXPRESS["REVIEW"], inspect=self.scan)):
            context.start()
            self.addCleanup(context.stop)

    def read(self, args, where):
        self.assertEqual(where, Path.cwd())
        self.assertIn("--no-lazy-fetch", args)
        self.assertIn("--no-replace-objects", args)
        self.assertIn("protocol.allow=never", args)
        root, command, *args = args[args.index("-C") + 1:]
        self.assertEqual(root, str(ROOT))
        if command == "rev-parse":
            self.assertEqual(args[-4:], ["refs/tags/Bug-1^{commit}", "refs/tags/Bug-1-fix^{commit}",
                                         "refs/tags/Bug-2^{commit}", "refs/tags/Bug-2-fix^{commit}"])
            return "\n".join(self.commits)
        if command == "cat-file":
            source = self.blobs[args[1]]
            return str(len(source.encode())) if args[0] == "-s" else source
        self.assertIn("--no-ext-diff", args)
        self.assertIn("--no-textconv", args)
        if command == "diff-tree":
            self.assertEqual(args[-2:], ["--", "*.js"])
            return self.raw[args[-4]]
        self.assertEqual(command, "diff")
        self.assertEqual(args[-3:], ["-U0", *list(self.blobs)[2:]])
        return self.hunk

    def test_insertion_and_large_file_use_the_same_paired_reviewer(self):
        clean = {"edit": [], "other": []}
        hit = {"edit": [["advice", "RULE", 1025]], "other": []}
        self.scan.side_effect = [clean, clean, hit, clean]
        report = self.runner(ROOT)
        expected = [set(), {1}, {1025}, {1025, 1026}]
        self.assertEqual([call.args for call in self.scan.call_args_list],
                         [("js", source, expected[i]) for i, source in enumerate(FILES)])
        self.assertEqual(report["languages"]["JavaScript"]["no_target"], 1)
        self.assertEqual(report["languages"]["JavaScript"]["candidate_advice_only"], 1)
        self.assertEqual(report["cases"]["JavaScript"][1]["fix_commit"], self.commits[-1])
        self.assertNotIn("private_name", json.dumps(report))

    def test_override_missing_tag_or_nonregular_change_stops_before_scan(self):
        with patch.dict(os.environ, GIT_DIR="untrusted"), self.assertRaises(ValueError):
            self.runner(ROOT)
        with patch.object(self, "commits", self.commits[:-1]), self.assertRaises(ValueError):
            self.runner(ROOT)
        self.raw[self.commits[2]] = self.raw[self.commits[2]].replace("100644", "120000", 1)
        with self.assertRaises(ValueError):
            self.runner(ROOT)
        self.scan.assert_not_called()

    def test_changed_commit_blob_packet_or_diff_stops_before_scan(self):
        for key in ("INVENTORY", "PACKET"):
            with patch.dict(self.env, {key: "0" * 64}), self.assertRaises(ValueError):
                self.runner(ROOT)
        with patch.dict(self.blobs, {next(iter(self.blobs)): "altered"}), self.assertRaises(ValueError):
            self.runner(ROOT)
        self.hunk = "@@ -4 +4,2 @@"
        with self.assertRaises(ValueError):
            self.runner(ROOT)
        self.scan.assert_not_called()

    def test_cli_rejects_missing_tools_invalid_input_and_partial_results(self):
        main = EXPRESS["main"]
        with patch.object(sys, "argv", ["check.py", str(ROOT)]), redirect_stderr(io.StringIO()), \
                redirect_stdout(io.StringIO()) as output, \
                patch.object(EXPRESS["REVIEW"]["verify"], "inspect_types") as parser:
            parser.return_value = None
            self.assertEqual(main(), 2)
            parser.return_value = ("tree", [])
            self.commits = []
            self.assertEqual(main(), 2)
            self.assertEqual(output.getvalue(), "")
            report = {"languages": {"JavaScript": {"checked": 1}}}
            with patch.dict(self.env, run=lambda _: report):
                self.assertEqual(main(), 2)
                self.assertEqual(json.loads(output.getvalue()), report)
                report["languages"]["JavaScript"]["checked"] = 2
                self.assertEqual(main(), 0)
