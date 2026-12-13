# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Follow a test basename from its patch through the import graph to a review."""
import hashlib
import unittest

from scorer import change_explain, impact, pr_comment, verify_history

ROOT = "src/fee.js"
DIFF = "@@ -1,2 +1 @@\n import fee from './fee.js';\n-assert(fee(1));"


def review(last, count):
    """Put the target behind ordinary importers without changing either preview limit."""
    tree, blobs = {}, {}
    for path in [ROOT, *(f"src/a{i}.js" for i in range(count - 1)), last]:
        data = b"export default n => n;" if path == ROOT else b"import fee from './fee.js';"
        oid = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
        tree[path] = dict(sha=oid, size=len(data), mode="100644")
        blobs[oid] = data
    old = {name: entry for name, entry in tree.items() if name != ROOT}
    graph = impact.analyze(old, tree, [ROOT], lambda keys: {key: blobs[key] for key in keys}, 0)
    item = dict(file=ROOT, status="passed", tool="oxlint", findings=[])
    return dict(sha="b" * 40, files=[item], removed=0, unscanned=0, impact=graph)


class TestPaths(unittest.TestCase):
    def test_removed_assertion_explained_for_both_js_and_ts_test_prefixes(self):
        for suffix in ("js", "jsx", "mjs", "cjs", "ts", "tsx", "mts", "cts"):
            for prefix in ("test-", "src/test-", "src/test_"):
                name = f"{prefix}fee.{suffix}"
                with self.subTest(name=name):
                    change = change_explain.explain(name, "modified", DIFF)
                    self.assertIn("fewer assertion lines", change["summary"])
                    self.assertIn("regression", change_explain.why(change))
                    self.assertEqual(verify_history._test_key(name), "fee")

    def test_prefix_alone_is_only_a_candidate_and_does_not_hide_code_edits(self):
        patch = "@@ -1 +1 @@\n-return n > 10;\n+return n >= 10;"
        for path in ("src/test-utils.ts", "src/test-data.js"):
            with self.subTest(path=path):
                self.assertIn("source file", change_explain.explain(path, "modified", None)["summary"])
                self.assertIn("includes equality", change_explain.explain(path, "modified", patch)["summary"])

    def test_do_not_extend_the_prefix_to_directories_non_code_or_python(self):
        for path, kind in (("src/contest-fee.js", "source file"), ("test-fixtures/fee.js", "source file"),
                           ("test-.js", "source file"), ("test-report.json", "configuration or data"),
                           ("test-plan.md", "documentation"), ("test-fee.py", "source file"),
                           ("test_fee.py", "test file")):
            with self.subTest(path=path):
                self.assertIn(kind, change_explain.explain(path, "modified", None)["summary"])
                delta = change_explain.explain(path, "modified", DIFF)["summary"]
                self.assertEqual("fewer assertion lines" in delta, kind == "test file")

    def test_fourth_importer_survives_the_comment_and_wide_graph_limits(self):
        for name, candidate in (("src/test-fee.js", True), ("src/test_fee.js", True), ("src/contest-fee.js", False)):
            for count in (4, 41):
                with self.subTest(name=name, count=count):
                    report = review(name, count)
                    graph = report["impact"]
                    self.assertEqual(graph["scanned"], count)
                    self.assertEqual(graph["omitted"], max(0, count - 40))
                    self.assertEqual(graph["limited"], count > 40)
                    body = pr_comment.render(report, 7, "example/shop")
                    self.assertFalse(pr_comment.needs_review(report))
                    self.assertEqual(body.count("→"), 3)
                    self.assertEqual("**Test candidate**" in body, candidate)
                    self.assertEqual(f"/{name}#L1" in body, candidate)
