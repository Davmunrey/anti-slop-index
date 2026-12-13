# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the QuixBugs object reader and paired reporting on a tiny local fixture."""
import hashlib
import io
import json
import runpy
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-quixbugs/check.py"
with patch.object(sys, "path", sys.path.copy()):
    QUIX = runpy.run_path(str(SCRIPT))

ROOT = Path("unused")
FILES = {
    "java_programs/MIN.java": "class Min { int f(int a, int b) { return a > b ? a : b; } }\n",
    "correct_java_programs/MIN.java": "class Min { int f(int a, int b) { return a < b ? a : b; } }\n",
    "python_programs/min.py": "def private_function(a, b):\n    return a if a > b else b\n",
    "correct_python_programs/min.py": "def private_function(a, b):\n    return a if a < b else b\n",
}


class QuixBugs(unittest.TestCase):
    def setUp(self):
        manifest = []
        self.blobs = {}
        for path, source in sorted(FILES.items()):
            data = source.encode()
            oid = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
            manifest.append((path, oid, len(data)))
            self.blobs[oid] = source
        self.tree = "".join(f"100644 blob {oid} {size}\t{path}\0" for path, oid, size in manifest)
        self.tree += "100644 blob " + "6" * 40 + " 42\tpython_programs/min_test.py\0"
        self.runner = QUIX["run"]
        self.env = self.runner.__globals__
        data = "".join(FILES[path] for path in sorted(FILES)).encode()
        pins = {"TASKS": 1, "INVENTORY": hashlib.sha256(json.dumps(manifest).encode()).hexdigest(),
                "PACKET": hashlib.sha256(data).hexdigest()}
        for context in (patch.dict(self.env, pins), patch.object(QUIX["repo_graph"], "_git", self.read)):
            context.start()
            self.addCleanup(context.stop)

    def read(self, root, operation, oid):
        self.assertEqual(root, ROOT)
        if operation == "tree":
            self.assertEqual(oid, QUIX["REVISION"])
            return self.tree
        self.assertEqual(operation, "blob")
        return self.blobs[oid]

    def test_exact_paired_input_and_changed_lines_without_source_output(self):
        clean = {"edit": [], "other": []}
        hit = {"edit": [["findings", "ONE", 2]], "other": []}
        scan = Mock(side_effect=[hit, clean, clean, {"error": "unsupported"}])
        with patch.dict(QUIX["REVIEW"], inspect=scan):
            report = self.runner(ROOT)
        self.assertEqual(scan.call_args_list[0].args, ("py", FILES["python_programs/min.py"], {2}))
        self.assertEqual(scan.call_args_list[-1].args, ("java", FILES["correct_java_programs/MIN.java"], {1}))
        self.assertEqual(report["languages"]["Python"]["candidate_finding"], 1)
        self.assertEqual(report["languages"]["Java"]["unsupported"], 1)
        self.assertEqual(report["cases"]["Java"][0]["task_id"], "MIN")
        self.assertNotIn("private_function", json.dumps(report))

    def test_missing_extra_or_non_regular_sources_fail_before_scan(self):
        original = self.tree
        for tree in (original.replace("correct_java_programs/MIN.java", "renamed"),
                     original.replace("python_programs/min.py", "missing"),
                     original.replace("100644", "120000", 1),
                     original + "100644 blob " + "4" * 40 + " 5\tcorrect_java_programs/EXTRA.java\0"):
            self.tree = tree
            with self.assertRaises(ValueError):
                self.runner(ROOT)

    def test_bad_inventory_blob_or_packet_is_never_reviewed(self):
        with patch.dict(QUIX["REVIEW"], inspect=Mock(side_effect=AssertionError)):
            for name in ("INVENTORY", "PACKET"):
                with patch.dict(self.env, {name: "0" * 64}), self.assertRaises(ValueError):
                    self.runner(ROOT)
            self.blobs[next(iter(self.blobs))] = "changed"
            with self.assertRaises(ValueError):
                self.runner(ROOT)

    def test_exit_codes_for_parser_input_tools_and_complete_report(self):
        main = QUIX["main"]
        with patch.object(sys, "argv", ["check.py", str(ROOT)]), redirect_stderr(io.StringIO()), \
                redirect_stdout(io.StringIO()) as output, patch.object(QUIX["REVIEW"]["verify"], "inspect_types") as parser:
            parser.return_value = None
            self.assertEqual(main(), 2)
            parser.return_value = ("tree", [])
            self.tree = ""
            self.assertEqual(main(), 2)
            self.assertEqual(output.getvalue(), "")
            result = {"languages": {"Python": {"unavailable": 1}}}
            with patch.dict(self.env, run=lambda _: result):
                self.assertEqual(main(), 2)
                self.assertEqual(json.loads(output.getvalue()), result)
                result["languages"]["Python"]["unavailable"] = 0
                self.assertEqual(main(), 0)
