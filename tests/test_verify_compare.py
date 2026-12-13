# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review in-memory Git objects. Tests need no Git install and never check out a tree."""
import hashlib
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from scorer import business, slop_score, verify, verify_compare

BASE, HEAD = "1" * 40, "2" * 40


class Compare(unittest.TestCase):
    def setUp(self):
        self.trees = {BASE: "", HEAD: ""}
        self.blobs = {}
        self.read = []
        for obj, method, result in [(verify, "check_python", []), (verify, "check_js", [])]:
            tool = patch.object(obj, method, return_value=result)
            tool.start()
            self.addCleanup(tool.stop)

    def put(self, commit, name, data, mode="100644"):
        oid = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
        self.trees[commit] += f"{mode} blob {oid} {len(data):7}\t{name}\0"
        self.blobs[oid] = data.decode("utf-8", "surrogateescape")
        return oid

    def git(self, args, where):
        self.assertEqual(args[:4], ["--no-lazy-fetch", "--no-replace-objects", "-c", "core.warnAmbiguousRefs=true"])
        command, *params = args[4:]
        key = params[-1]
        if command == "rev-parse":
            self.assertIn("--end-of-options", params)
            if "--symbolic-full-name" in params:
                if key == "missing":
                    raise slop_score.GitError("private_name")
                return "" if key == "ambiguous" else "refs/heads/" + key
            if key.startswith("refs/heads/invalid"):
                return "bad"
            return BASE if key.startswith(BASE) or "~1" in key else HEAD
        if command == "ls-tree":
            self.assertEqual(params[:-1], ["--full-tree", "-rzl"])
            return self.trees[key]
        self.assertEqual((command, params[:-1]), ("cat-file", ["blob"]))
        self.assertRegex(key, "^[0-9a-f]{40}$")
        self.read.append(key)
        return self.blobs[key]

    def cli(self, expected, base="HEAD~1", head="HEAD", plain=False):
        args = ["--base=" + base, "--head=" + head]
        if not plain:
            args.append("--json")
        with patch.object(slop_score, "_git", side_effect=self.git), redirect_stdout(io.StringIO()) as output:
            code = verify_compare.main(args)
        text = output.getvalue()
        self.assertEqual(code, expected, text)
        self.assertNotIn("private_name", text)
        return text if plain else json.loads(text)

    def test_ref_resolution_and_empty_comparison(self):
        report = self.cli(0, BASE, HEAD)
        self.assertEqual((report["base"], report["head"], report["status"]), (BASE, HEAD, "unchanged"))
        for ref in ("--help", "missing", "ambiguous", "invalid", "HEAD:price.py", "HEAD@{yesterday}"):
            self.assertEqual(self.cli(2, ref)["status"], "incomplete")
        self.assertIn("Git", self.cli(2, "missing", plain=True))

    def test_same_revision_uses_one_snapshot(self):
        self.put(HEAD, "value.json", b"{}")
        with patch.object(verify_compare, "_commit", wraps=verify_compare._commit) as resolve, \
                patch.object(verify_compare, "_tree", wraps=verify_compare._tree) as tree:
            self.assertEqual(self.cli(0, "HEAD", "HEAD")["status"], "unchanged")
            resolve.assert_called_once_with("HEAD")
            tree.assert_called_once_with(HEAD)
            tree.reset_mock()
            self.assertEqual(self.cli(0, HEAD, "HEAD")["status"], "unchanged")
            tree.assert_called_once_with(HEAD)
        self.assertEqual(self.read, [])

    def test_metadata_must_be_complete_and_consistent(self):
        original = self.put(HEAD, "price.py", b"private_name")
        row = self.trees[HEAD]
        for invalid in [row[:-1], row * 2, row.replace(original, "bad"), row.replace("price.py", "../x"),
                        row.replace("100644", "100655"), row.replace("price.py", "\udcff")]:
            self.trees[HEAD] = invalid
            self.assertEqual(self.cli(2)["status"], "incomplete")
        self.trees[HEAD] = row
        with patch.object(verify_compare, "MAX_TREE", 0):
            self.cli(2)
        self.assertEqual(self.read, [])

    def test_only_changed_regular_files_are_read(self):
        for commit in (BASE, HEAD):
            self.put(commit, "untouched.md", b"private_name")
        self.put(BASE, "obsolete.md", b"old")
        oid = self.put(HEAD, "new\nfile.md", b"new")
        report = self.cli(0)
        self.assertEqual((report["status"], report["removed"]), ("limited", 1))
        self.assertEqual(self.read, [oid])
        text = self.cli(0, plain=True)
        self.assertIn("removed", text)
        self.assertIn("Limited checks", text)
        self.assertNotIn("new\nfile", text)

    def test_executable_bit_change_and_no_filters(self):
        self.put(BASE, "value.json", b"{}")
        oid = self.put(HEAD, "value.json", b"{}", "100755")
        self.assertEqual(self.cli(0)["status"], "passed")
        self.assertEqual(self.read, [oid])

    def test_links_binary_data_and_unverified_blobs_never_pass(self):
        self.put(HEAD, "alias", b"private_name", "120000")
        self.trees[HEAD] += f"160000 commit {BASE} -\tproject\0"
        oid = self.put(HEAD, "data", b"\xff\x00")
        broken = self.put(HEAD, "price.py", b"abcdefghij01")
        self.blobs[broken] = "private_name"
        self.assertEqual(self.cli(2)["incomplete_count"], 4)
        self.assertEqual(self.read, [oid, broken])

    def test_read_and_file_limits_are_explicit(self):
        self.put(HEAD, "one.json", b"[]")
        self.put(HEAD, "two.json", b"{}")
        with patch.object(verify_compare, "MAX_FILES", 1):
            self.assertEqual(self.cli(2)["unscanned"], 1)
        with patch.object(verify_compare, "MAX_BYTES", 2):
            self.assertEqual(self.cli(2)["incomplete_count"], 1)
        self.assertEqual(len(self.read), 2)

    def test_live_paths_before_deletions_when_the_inventory_is_full(self):
        self.put(BASE, "a.json", b"{}")
        oid = self.put(HEAD, "z.json", b"{")
        with patch.object(verify_compare, "MAX_FILES", 1):
            report = self.cli(2)
        self.assertEqual((report["status"], report["unscanned"]), ("incomplete", 1))
        self.assertEqual(report["files"][0]["file"], "z.json")
        self.assertEqual(report["finding_count"], 1)
        self.assertEqual(self.read, [oid])

    def test_renamed_target_keeps_the_base_example_visible(self):
        case = {"file": "price.py", "function": "total", "args": [50], "expected": 50}
        policy = json.dumps({"version": 1, "cases": [case]}).encode()
        for commit, name in [(BASE, "price.py"), (HEAD, "total.py")]:
            self.put(commit, business.MANIFEST, policy)
            self.put(commit, name, b"def total(n): return n")
        report = self.cli(2)
        self.assertIn("renamed or deleted", report["context"]["error"])
        self.assertEqual(report["removed"], 1)
        self.assertEqual({item["file"]: item["status"] for item in report["files"]},
                         {"price.py": "removed", "total.py": "passed"})

    def test_context_reuses_verified_data_without_skipping_the_caller(self):
        for commit in (BASE, HEAD):
            self.put(commit, "charge.py", b"from price import total\namount = total(50, 2)")
        self.put(BASE, "price.py", b"def total(n, d): return n - d")
        self.put(HEAD, "price.py", b"def total(n, *, d): return n - d")
        with patch.object(verify_compare, "MAX_BYTES", sum(map(len, self.blobs.values()))):
            report = self.cli(1)
        self.assertCountEqual(self.read, self.blobs.keys())
        self.assertFalse(report["limited"])
        self.assertEqual(report["files"][0]["findings"][0]["caller"]["file"], "charge.py")

    def test_context_cache_does_not_expand_the_primary_scan_budget(self):
        oid = self.put(HEAD, "left.json", b"{}")
        self.put(HEAD, "right.json", b"{}")
        with patch.object(verify_compare, "MAX_BYTES", 2):
            self.assertEqual(self.cli(2)["incomplete_count"], 1)
        self.assertEqual(self.read, [oid])

    def test_report_lists_unparsed_neighbors_without_copying_source(self):
        for commit in (BASE, HEAD):
            self.put(commit, "archived.py", b"def private_name(")
        self.put(HEAD, "cart.py", b"def cost(): return 42")
        output = self.cli(0, plain=True)
        self.assertIn('"archived.py"  Python context could not be parsed', output)

    def test_only_context_sized_blobs_are_retained(self):
        data = b" " * (verify_compare.pr_tree.MAX_BLOB_BYTES + 1)
        oid = self.put(HEAD, "large.txt", data)
        with patch.object(slop_score, "_git", side_effect=self.git):
            objects = verify_compare._Objects({HEAD: verify_compare._tree(HEAD)})
            self.assertEqual(objects.blob(oid), data)
            self.assertNotIn(oid, objects.context)

    def test_unchanged_caller_reports_a_signature_regression(self):
        for commit in (BASE, HEAD):
            self.put(commit, "charge.py", b"from price import total\namount = total(50, 2)")
        self.put(BASE, "price.py", b"def total(n, d): return n - d")
        self.put(HEAD, "price.py", b"def total(n, *, d): return n - d")
        report = self.cli(1)
        issue, = report["files"][0]["findings"]
        self.assertEqual((issue["rule"], issue["caller"]["file"]), ("PY-CALL001", "charge.py"))
        self.assertIn("Python context", self.cli(1, plain=True))
        self.blobs[self.put(HEAD, "other.py", b"old")] = "private_name"
        self.assertEqual(self.cli(2)["incomplete_count"], 1)

    def test_proposed_expectation_cannot_hide_a_base_failure(self):
        for commit, result, op in [(BASE, 42, "-"), (HEAD, 58, "+")]:
            case = {"file": "price.py", "function": "total", "args": [50, 8], "expected": result}
            self.put(commit, business.MANIFEST, json.dumps({"version": 1, "cases": [case]}).encode())
            self.put(commit, "price.py", f"def total(n, d): return n {op} d".encode())
        report = self.cli(1)
        self.assertEqual(report["context"]["examples"], 2)
        self.assertEqual(report["finding_count"], 1)
        self.assertIn("Base example 1", self.cli(1, plain=True))

    def test_corrupt_policy_is_never_silent(self):
        oid = self.put(BASE, business.MANIFEST, b"{}")
        self.blobs[oid] = "private_name"
        self.put(HEAD, "price.py", b"def total(n): return n")
        self.assertIn("base examples", self.cli(2, plain=True))

    def test_typescript_context_summary(self):
        report = self.cli(0)
        report["context"]["typescript"] = {"read": 2, "eligible": 3, "calls": 1, "limited": True}
        with redirect_stdout(io.StringIO()) as output:
            verify_compare._display(report)
        self.assertIn("TypeScript context", output.getvalue())
        self.assertIn("2/3", output.getvalue())
