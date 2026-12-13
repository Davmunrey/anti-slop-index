# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review in-memory Git objects. Tests need no Git install and never check out a tree."""
import hashlib
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from scorer import business, review_diff, slop_score, verify, verify_compare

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

    def test_changed_supplier_alone_breaks_an_unchanged_invoice_contract(self):
        contract = {"version": 1, "cases": [{"file": "invoice.py", "function": "invoice",
                                             "args": [5000], "expected": 5000}]}
        for commit, comparison in ((BASE, ">="), (HEAD, ">")):
            self.put(commit, business.MANIFEST, json.dumps(contract).encode())
            self.put(commit, "invoice.py", b"from shipping import free\ndef invoice(n): return n if free(n) else n + 399")
            self.put(commit, "shipping.py", f"def free(n):\n    return n {comparison} 5000".encode())
        report = self.cli(1)
        self.assertEqual(report["context"]["base_examples"], [{"case": 1, "result": "mismatch"}])
        supplier, = report["files"]
        self.assertEqual((supplier["file"], supplier["examples_checked"]), ("shipping.py", 1))
        issue, = supplier["findings"]
        self.assertEqual((issue["rule"], issue["line"], issue["caller"]["file"]), ("LOGIC001", 2, "invoice.py"))
        self.assertNotIn("5000", json.dumps(report))

    def test_history_for_single_and_paired_proposals(self):
        old = self.put(BASE, "cart.py", b"quantity = 1")
        new = self.put(HEAD, "cart.py", b"quantity = 0")
        self.put(HEAD, "new.py", b"shipping = 0")
        self.put(BASE, "gone.py", b"shipping = 0")
        self.put(BASE, "link.py", b"cart.py", "120000")
        self.put(HEAD, "link.py", b"cart.py")
        match = {"file": "cart.py", "commit": "7" * 40, "test": "test_cart.py"}
        record = {"examined": 4, "limited": True, "matches": [match]}
        args = ["--base", BASE, "--head", HEAD, "--history"]
        with patch.object(slop_score, "_git", side_effect=self.git), redirect_stdout(io.StringIO()) as output, \
                patch.object(verify_compare.verify_history, "review", return_value=record) as history:
            self.assertEqual(verify_compare.main(args), 0)
            history.assert_called_once_with(BASE, {"cart.py": (old, new)}, verify_compare._git)
            text = output.getvalue()
            self.assertIn("test_cart.py", text)
            self.assertIn("Partial history", text)
            output.seek(0)
            output.truncate()
            self.assertEqual(verify_compare.main(args + ["--against", HEAD, "--json"]), 0)
            result = json.loads(output.getvalue())
            for key in ("left", "right"):
                self.assertEqual(result[key]["history"], record)
            self.assertEqual(history.call_count, 2)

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
        report = self.cli(0)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["files"][0]["change"]["status"], "mode")
        self.assertIn("executable bit", report["files"][0]["change"]["summary"])
        self.assertEqual(self.read, [oid])

    def test_fenced_samples_are_reported_but_changed_python_still_requires_parsing(self):
        path = "evals/results/run/dataviz/plot.skill.2.py"
        block = b"```python\r\nprivate_name = 1\r\n```"
        for commit in (BASE, HEAD):
            self.put(commit, path, block)
        self.put(HEAD, "module.py", b"pass")
        report = self.cli(0)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["context"]["fenced_examples"], [path])
        self.assertIn(f'"{path}"  Parsed a fenced Python example', self.cli(0, plain=True))
        self.put(HEAD, "evals/results/run/dataviz/new.skill.2.py", block)
        report = self.cli(0)
        self.assertEqual(report["status"], "limited")
        self.assertTrue(report["files"][0]["calls_limited"])

    def test_change_explanations_have_line_numbers_but_no_source(self):
        self.put(BASE, "shipping.py", b"def free(private_name):\n    return private_name >= 50\n")
        self.put(HEAD, "shipping.py", b"def free(private_name):\n    return private_name > 50\n")
        self.put(HEAD, "data.json", b"{}")
        self.put(BASE, "obsolete.md", b"private_name")
        report = self.cli(0)
        changes = {item["file"]: item["change"] for item in report["files"]}
        self.assertEqual(changes["data.json"]["status"], "added")
        self.assertEqual(changes["obsolete.md"]["status"], "removed")
        change = changes["shipping.py"]
        self.assertEqual(change["status"], "modified")
        self.assertEqual((change["line"], change["added"], change["removed"], change["hunks"]), (2, 1, 1, 1))
        self.assertIn("excludes equality", change["summary"])
        self.assertIn("threshold", change["check"])
        text = self.cli(0, plain=True)
        self.assertIn("What changed at line 2 (+1/-1)", text)
        self.assertIn(change["summary"], text)
        self.assertIn(change["check"], text)
        self.assertEqual(text.count("Suggested check"), 3)

    def test_optional_details_never_displace_primary_reads(self):
        self.put(BASE, "a.json", b"[]")
        first = self.put(HEAD, "a.json", b"{}")
        second = self.put(HEAD, "b.json", b"42")
        with patch.object(verify_compare, "MAX_BYTES", 4):
            report = self.cli(0)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(self.read, [first, second])
        self.assertNotIn("added", report["files"][0]["change"])
        self.assertEqual(report["files"][1]["change"]["added"], 1)

    def test_multi_hunk_text_and_json_show_the_limit_without_source(self):
        for revision, op in ((BASE, "-"), (HEAD, "+")):
            lines = [f"value{n} = {n} {op} 1\n" if n % 10 == 0 else f"# private_name {n}\n" for n in range(330)]
            self.put(revision, "totals.py", "".join(lines).encode())
        change = self.cli(0)["files"][0]["change"]
        self.assertEqual((change["hunks"], len(change["sections"]), change["sections_omitted"]), (33, 32, 1))
        self.assertEqual(change["sections"][1]["line"], 11)
        text = self.cli(0, plain=True)
        self.assertIn("Hunk 2", text)
        self.assertIn("at line 11", text)
        self.assertIn("Showing 32 of 33 hunks", text)
        self.assertEqual(text.count("Suggested check"), 33)

    def test_generic_hunks_share_one_suggested_check(self):
        middle = b"\n".join(str(n).encode() for n in range(10))
        for revision, label in ((BASE, b"before"), (HEAD, b"after")):
            self.put(revision, "docs.md", b"\n".join((label, middle, label)))
        text = self.cli(0, plain=True)
        self.assertIn("Hunk 2", text)
        self.assertEqual(text.count("Suggested check"), 1)

    def test_unavailable_old_bytes_keep_a_path_description(self):
        self.put(BASE, "one.json", b"x" * (verify_compare.review_diff.MAX_BLOB + 1))
        binary = self.put(BASE, "two.json", b"\xff")
        self.put(BASE, "three.json", b"private_name", "120000")
        for path in ("one.json", "two.json", "three.json"):
            current = self.put(HEAD, path, b"{}")
        report = self.cli(0)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(self.read, [current, binary])
        for item in report["files"]:
            self.assertIn("configuration", item["change"]["summary"])
            self.assertNotIn("line", item["change"])
            self.assertNotIn("added", item["change"])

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

    def test_cached_blobs_still_charge_every_path_and_run_each_format_check(self):
        oid = self.put(HEAD, "a.json", b"42")
        self.put(HEAD, "b.png", b"42")
        self.put(HEAD, "c.json", b"42")
        with patch.object(verify_compare, "MAX_BYTES", 4):
            report = self.cli(2)
        first, second, third = report["files"]
        self.assertEqual([item["status"] for item in report["files"]], ["passed", "findings", "incomplete"])
        self.assertEqual((first["tool"], second["findings"][0]["rule"]), ("json", "asset-structure"))
        self.assertIn("read budget", third["next_step"])
        self.assertEqual(self.read, [oid])

    def test_failed_verification_is_never_cached(self):
        oid = self.put(HEAD, "a.json", b"42")
        self.put(HEAD, "b.json", b"42")
        self.blobs[oid] = "43"
        report = self.cli(2)
        self.assertEqual(report["incomplete_count"], 2)
        self.assertEqual(self.read, [oid, oid])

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


class Patch(unittest.TestCase):
    def test_context_and_line_endings(self):
        prefix = "".join(str(i) + "\r\n" for i in range(9))
        result = review_diff.unified_patch(prefix + "same", prefix + "same\n", "x.py")
        self.assertIn("@@ -7,4 +7,4 @@\n 6\r\n 7\r\n 8\r\n-same\n\\ No newline at end of file\n+same\n", result)
        self.assertNotIn("5\r\n", result)

    def test_reject_unsafe_empty_or_unbounded_patches(self):
        for line in ("\r", "\x00", "x", "a" * (review_diff.MAX_BLOB + 1),
                     "ñ" * (review_diff.MAX_BLOB // 2 + 1), "x\n" * 1025, "x\n" * 1024 + "x",
                     "x" * review_diff.MAX_PATCH):
            with self.assertRaises(ValueError):
                review_diff.unified_patch("x", line, "x.py")
        with self.assertRaises(ValueError):
            review_diff.unified_patch("a", "b", "a\n.py")
