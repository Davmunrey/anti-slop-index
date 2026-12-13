# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Replay two proposals against one immutable base without a checkout."""
import hashlib
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from scorer import verify_compare

BASE, LEFT, RIGHT = "1" * 40, "2" * 40, "3" * 40


class ComparePair(unittest.TestCase):
    def setUp(self):
        self.refs = {"base": BASE, "a": LEFT, "b": RIGHT, "alias": LEFT}
        self.trees = {oid: {} for oid in self.refs.values()}
        self.blobs = {}
        self.reads = []
        self.resolved = []

    def put(self, oid, path, text="{}", mode="100644"):
        data = text.encode()
        sha = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
        self.trees[oid][path] = {"path": path, "sha": sha, "type": "blob", "mode": mode, "size": len(data)}
        self.blobs[sha] = text

    def resolve(self, ref):
        if ref in self.trees:
            return ref
        if ref not in self.refs:
            raise ValueError("private_name")
        self.resolved.append(ref)
        return self.refs[ref]

    def git(self, *args):
        self.assertEqual(args[:-1], ("cat-file", "blob"))
        self.reads.append(args[-1])
        return self.blobs[args[-1]]

    def cli(self, expected, *, head="a", against="b", plain=False, tree=None):
        args = ["--base", "base", "--head", head, "--against", against]
        with patch.object(verify_compare, "_commit", side_effect=self.resolve), \
                patch.object(verify_compare, "_tree", side_effect=tree or self.trees.__getitem__), \
                patch.object(verify_compare, "_git", side_effect=self.git), redirect_stdout(io.StringIO()) as output:
            code = verify_compare.main(args if plain else args + ["--json"])
        text = output.getvalue()
        self.assertEqual(code, expected, text)
        self.assertNotIn("private_name", text)
        return text if plain else json.loads(text)

    def test_compare_results_by_bytes_mode_and_deletion(self):
        self.put(BASE, "gone.json")
        self.put(BASE, "removed-on-left.json")
        self.put(RIGHT, "removed-on-left.json", "[]")
        for oid in (LEFT, RIGHT):
            self.put(oid, "same.json")
            self.put(oid, "new\nfile.json", "1" if oid == LEFT else "2")
            self.put(oid, "mode.json", mode="100755" if oid == LEFT else "100644")
        self.put(LEFT, "a.json")
        self.put(RIGHT, "b.json")
        result = self.cli(0)
        self.assertEqual(result["paths"], {
            "shared_different": ["mode.json", "new\nfile.json", "removed-on-left.json"],
            "shared_same": ["gone.json", "same.json"], "left_only": ["a.json"],
            "right_only": ["b.json"], "unknown": []})
        self.assertEqual((result["status"], result["limited"], result["base"]), ("limited", True, BASE))
        self.assertEqual((result["left"]["base"], result["right"]["base"]), (BASE, BASE))
        # Each review owns its own verified bytes, shared only across paths on that side.
        expected = [oid for side in (LEFT, RIGHT) for oid in {row["sha"] for row in self.trees[side].values()}]
        self.assertCountEqual(self.reads, expected)
        text = self.cli(0, plain=True)
        self.assertNotIn("new\nfile", text)
        self.assertLess(text.index('"new\\nfile.json"'), text.index("Local comparison"))
        self.assertIn("Left only · 1", text)
        self.assertIn("Right only · 1", text)
        self.assertEqual(text.count("Local comparison"), 2)

    def test_all_refs_are_frozen_before_the_first_review(self):
        self.put(RIGHT, "bad.json", "private_name")

        def move_right(oid):
            self.assertEqual(self.resolved, ["base", "a", "b"])
            self.refs["b"] = LEFT
            return self.trees[oid]

        result = self.cli(1, tree=move_right)
        self.assertEqual((result["status"], result["left"]["status"]), ("findings", "unchanged"))
        self.assertEqual(result["right"]["head"], RIGHT)
        self.assertEqual(result["right"]["files"][0]["findings"][0]["rule"], "json-invalid-syntax")
        self.assertFalse(result["identical_heads"])

    def test_identical_heads_run_once_even_with_aliases(self):
        self.put(LEFT, "a.json")
        result = self.cli(0, against="a")
        self.assertEqual(self.resolved, ["base", "a"])
        self.assertTrue(result["identical_heads"])
        self.assertEqual(result["left"], result["right"])
        self.assertEqual(result["paths"]["shared_same"], ["a.json"])
        self.assertEqual(result["status"], "passed")
        text = self.cli(0, against="alias", plain=True)
        self.assertIn("Identical heads", text)
        self.assertEqual(text.count("Local comparison"), 1)
        self.assertEqual(len(self.reads), 2)
        self.assertEqual(self.cli(0, head="base", against="base")["status"], "unchanged")

    def test_truncation_cannot_hide_overlap_or_a_finding(self):
        self.put(LEFT, "z.json", "private_name")
        self.put(RIGHT, "a.json")
        self.put(RIGHT, "z.json")
        with patch.object(verify_compare, "MAX_FILES", 1):
            result = self.cli(2)
            self.assertEqual(result["paths"]["unknown"], ["z.json"])
            self.assertEqual(result["paths"]["left_only"], [])
            self.assertEqual(result["paths"]["right_only"], ["a.json"])
            self.assertEqual(result["right"]["unscanned"], 1)
            self.assertEqual(result["left"]["finding_count"], 1)
            self.assertIn("Unknown · 1", self.cli(2, plain=True))

    def test_tree_failures_preserve_other_findings_and_never_leak_git_errors(self):
        self.put(LEFT, "price.json", "private_name")
        self.put(RIGHT, "price.json")
        attempts = []

        def missing(oid):
            if oid == RIGHT:
                attempts.append(oid)
                if len(attempts) >= 2:
                    raise OSError("private_name")
            return self.trees[oid]

        result = self.cli(2, tree=missing)
        self.assertEqual(result["paths"]["unknown"], ["price.json"])
        self.assertEqual(result["left"]["finding_count"], 1)
        self.assertEqual(result["right"]["status"], "passed")
        text = self.cli(2, tree=missing, plain=True)
        self.assertIn("json-invalid-syntax", text)
        self.assertIn("Cannot read", text)
        self.assertEqual(self.cli(2, against="bad")["status"], "incomplete")
        self.assertIn("Cannot resolve", self.cli(2, against="bad", plain=True))

    @patch("scorer.verify.check_python", return_value=[])
    def test_compare_explicit_base_predictions_across_proposals(self, check_python):
        cases = [
            {"file": "order.py", "function": "fee", "args": [n], "expected": n - 1}
            for n in (17411, 27411)
        ]
        for oid in (BASE, LEFT, RIGHT):
            self.put(oid, "anti-slop.contracts.json", json.dumps({"version": 1, "cases": cases}))
        self.put(LEFT, "order.py", "def fee(n):\n    return n + 1\n")
        self.put(RIGHT, "order.py", "def fee(n):\n    return n - 1\n")
        text = self.cli(1, plain=True)
        self.assertIn("Base example 2 · Left mismatch · Right match · static prediction", text)
        self.assertNotIn("17411", text)
        self.assertEqual(check_python.call_count, 2)
        self.put(RIGHT, "order.py", "def fee(n):\n    return str(n)\n")
        self.assertIn("Left mismatch · Right unknown", self.cli(2, plain=True))
        self.assertIn("Left mismatch · Right not checked", self.cli(1, against="base", plain=True))
