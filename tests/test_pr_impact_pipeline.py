# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Follow unchanged importers through the same snapshot reader as a GitHub review."""
import json
import unittest
from unittest.mock import Mock, patch

from test_pr_context import BAD, BASE, CALLER, HEAD, OLD, PATH, POLICY, TEST, Repository
from test_pr_scan import blob, entry, snapshot

from scorer import impact, pr_context, pr_scan, verify, verify_compare
from scorer.business import MANIFEST


class PullRequestImpact(unittest.TestCase):
    def review(self, base, head, *, links=(), corrupt=(), withheld=(), context=True):
        repo = Repository(base, head)
        before, after = [{item["path"]: item for item in tree["tree"]} for tree in repo.trees.values()]
        for tree in (before, after):
            for path in links:
                if path in tree:
                    tree[path]["mode"] = "120000"
        for path in corrupt:
            # The response has the right size and a valid import, but a different Git identity.
            oid = after[path]["sha"]
            repo.blobs[oid] = repo.blobs[oid].replace(b"other", b"price")
        changes = []
        for path in sorted(before.keys() | after.keys()):
            if before.get(path) == after.get(path):
                continue
            status = "removed" if path not in after else "added" if path not in before else "modified"
            changes.append(entry(path, status, (after.get(path) or before[path])["sha"]))
        event = {**snapshot(len(changes), HEAD), "base": {"sha": BASE}}

        def get(route):
            if route == "pulls/7":
                return event
            if route == "pulls/7/files?per_page=100":
                return [item for item in changes if item["filename"] not in withheld]
            if route.startswith("git/blobs/"):
                sha = route.split("/")[-1]
                return {**blob(repo.blobs[sha]), "sha": sha}
            return repo.get(route)

        self.api = Mock(side_effect=get)
        self.batch = Mock(wraps=repo.many)
        self.fetched = repo.read
        with patch.object(verify, "check_python", return_value=[]), patch.object(verify, "check_js", return_value=[]):
            return pr_scan.scan(self.api, 7, read_many=self.batch, with_context=context)

    def test_python_impact_preserves_contract_and_assertion_evidence(self):
        old = {PATH: OLD, "src/store/checkout.py": CALLER, "tests/test_store.py": TEST, MANIFEST: POLICY}
        report = self.review(old, {**old, PATH: BAD})
        self.assertNotIn("impact", report["context"])
        self.assertEqual(report["context"]["assertions"], 1)
        self.assertEqual([x["rule"] for x in report["files"][0]["findings"]], ["LOGIC001", "LOGIC002"])
        graph = report["impact"]
        first = [{"file": PATH}, {"file": "src/store/checkout.py", "line": 1}]
        self.assertEqual(graph["traces"], [first, first + [{"file": "tests/test_store.py", "line": 1}]])
        self.assertEqual((graph["roots"], graph["scanned"], graph["eligible"]), ([PATH], 2, 2))
        self.assertFalse(graph["limited"])
        self.assertNotIn("price + discount", json.dumps(report))
        for data in (CALLER, TEST):
            self.assertEqual(self.fetched.count(data), 1)

    def test_typescript_reexport_js_cycle_and_shortest_test_route(self):
        source = "store/fee.ts"
        old = {"store/index.ts": b"// public\r\nexport {fee} from './fee.js';",
               "screen.js": b"import './store/index.ts';\nimport './summary.js';",
               "summary.js": b"import './screen.js';",
               "tests/sale.spec.tsx": b"import '../screen.js';\nimport '../store/index.ts';",
               "unrelated.py": b"pass"}
        graph = self.review(old, {**old, source: b"export const fee = 399;"})["impact"]
        first = [{"file": source}, {"file": "store/index.ts", "line": 2}]
        screen = first + [{"file": "screen.js", "line": 1}]
        test = first + [{"file": "tests/sale.spec.tsx", "line": 2}]
        self.assertEqual(graph["traces"], [first, screen, test, screen + [{"file": "summary.js", "line": 1}]])
        self.assertEqual((graph["scanned"], graph["eligible"], graph["omitted"]), (4, 4, 0))
        self.assertFalse(graph["limited"])

    def test_removed_commonjs_target_still_reaches_a_test(self):
        live = {"cart.cjs": b"'use strict';\nconst fee = require('./price.cjs').fee;",
                "cart.test.cjs": b"require('./cart.cjs');"}
        removed = b"module.exports = { fee: 99 };"
        report = self.review({**live, "price.cjs": removed}, live)
        self.assertEqual(report["removed"], 1)
        self.assertNotIn(removed, self.fetched)
        first = [{"file": "price.cjs"}, {"file": "cart.cjs", "line": 2}]
        self.assertEqual(report["impact"]["traces"], [first, first + [{"file": "cart.test.cjs", "line": 1}]])

    def test_skip_links_and_unverified_blobs_keep_known_edges_and_count_gaps(self):
        link = b"import './price.js'; // not a real module"
        old = {"link.js": link, "wrong.js": b"import './other.js';", "lazy.js": b"import(name);",
               "valid.js": b"import './price.js';"}
        new = {**old, "price.js": b"export const price = 3;"}
        graph = self.review(old, new, links=["link.js"], corrupt=["wrong.js"])["impact"]
        self.assertNotIn(link, self.fetched)
        self.assertEqual(graph["traces"], [[{"file": "price.js"}, {"file": "valid.js", "line": 1}]])
        self.assertEqual((graph["eligible"], graph["scanned"], graph["unresolved"]), (3, 2, 1))
        self.assertTrue(graph["limited"])

    def test_short_file_list_does_not_count_another_change_as_an_unchanged_caller(self):
        old = {"price.js": b"export const price = 1;", "z.js": b"import './price.js';"}
        new = {**old, "price.js": b"export const price = 2;", "z.js": b"import './price.js';\n"}
        report = self.review(old, new, withheld=["z.js"])
        self.assertEqual(report["unscanned"], 1)
        graph = report["impact"]
        self.assertEqual((graph["roots"], graph["eligible"], graph["traces"]), (["price.js"], 0, []))
        self.assertTrue(graph["limited"])

    def test_no_graph_fetches_for_text_or_a_scan_without_context(self):
        for path, context in (("notes.md", True), ("price.js", False), ("price.py", False)):
            with self.subTest(path=path):
                report = self.review({}, {path: b"pass"}, context=context)
                self.assertNotIn("impact", report)
                self.assertEqual(self.api.call_count, 4)
                self.batch.assert_not_called()

    def test_explicit_rename_keeps_the_deleted_target_and_its_importers(self):
        consumer = {"cart.js": b"import './old.js';"}
        code = b"export const price = 3;"
        repo = Repository({**consumer, "old.js": code}, {**consumer, "price.js": code})
        event = {**snapshot(1, HEAD), "base": {"sha": BASE}}
        item = {**entry("price.js", "renamed"), "previous_filename": "old.js"}
        get = Mock(side_effect=[event, [item], blob(code), *repo.trees.values(), event])
        with patch.object(verify, "check_js", return_value=[]):
            graph = pr_scan.scan(get, 7, read_many=repo.many, with_context=True)["impact"]
        self.assertEqual(graph["roots"], ["old.js", "price.js"])
        self.assertEqual(graph["traces"], [[{"file": "old.js"}, {"file": "cart.js", "line": 1}]])
        self.assertIsNone(impact.review({}, {}, {"absent.ts"}, None, 0))

    def test_read_budget_is_shared_and_gaps_are_visible(self):
        prior = {f"x{i}.js": f"import './lib.js'; // {i}".encode() for i in range(220)}
        with patch.object(pr_context, "MAX_NEIGHBORS", 120):
            graph = self.review(prior, {**prior, "lib.js": b"export const fee = 0;"})["impact"]
        self.assertEqual((graph["scanned"], graph["eligible"]), (120, 220))
        self.assertEqual(len(self.fetched), 120)
        self.assertLessEqual(max(len(call.args[0]) for call in self.batch.call_args_list), 20)
        self.assertTrue(graph["limited"])

    def test_archived_examples_are_parsed_separately_and_invalid_ones_leave_gaps(self):
        sample = "evals/results/run/dataviz/sample.baseline.1.py"
        for code, count in ((b"import pricing", 1), (b"def bad(", 0)):
            base = {sample: b"```python\n" + code + b"\n```"}
            graph = self.review(base, {**base, "pricing.py": b"price = 7"})["impact"]
            self.assertEqual((graph["scanned"], graph["traces"]), (count, []))
            self.assertEqual(graph["limited"], not count)

    def test_many_direct_imports_cannot_hide_transitive_tests_or_reread_identical_blobs(self):
        old = {f"view{i:02}.js": b"import './fee.js';" for i in range(110)}
        old.update({f"tests/use{i}.js": b"import '../view98.js';" for i in range(6)})
        graph = self.review(old, {**old, "fee.js": b"export const fee = 7;"})["impact"]
        self.assertEqual(len(self.fetched), 2)
        self.assertEqual((graph["scanned"], len(graph["traces"]), graph["omitted"]), (116, 40, 76))
        for i in range(3):
            self.assertIn([{"file": "fee.js"}, {"file": "view98.js", "line": 1},
                           {"file": f"tests/use{i}.js", "line": 1}], graph["traces"])

    def test_non_regular_root_is_not_a_module(self):
        report = self.review({}, {"linked.js": b"target"}, links=["linked.js"])
        self.assertNotIn("impact", report)

    def test_local_and_github_reviews_agree_on_the_same_mixed_change(self):
        # A local user and a GitHub reviewer must see the same evidence on
        # complete inputs, even when the changed modules use different languages.
        old = {PATH: OLD, "src/store/checkout.py": CALLER, "tests/test_store.py": TEST, MANIFEST: POLICY,
               "shipping.ts": b"export const price = 3;",
               "cart.ts": b"export {price} from './shipping.js';",
               "cart.spec.tsx": b"import {price} from './cart';",
               "legacy.cjs": b"module.exports = {};",
               "app.js": b"require('./legacy.cjs');"}
        new = {**old, PATH: BAD, "shipping.ts": b"export const price = 7;",
               "report.sql": b"SELECT * FROM orders WHERE referral = NULL;",
               "Shop.java": b"switch (x) { case 1: a(); case 1: b(); }"}
        del new["legacy.cjs"]
        remote = self.review(old, new)
        repo = Repository(old, new)
        trees = {rev: {entry["path"]: entry for entry in repo.get(f"git/trees/{rev}?recursive=1")["tree"]}
                 for rev in (BASE, HEAD)}

        def read(command, kind, oid):
            self.assertEqual((command, kind), ("cat-file", "blob"))
            return repo.blobs[oid].decode()

        with patch.object(verify_compare, "_commit", side_effect=lambda oid: oid), \
                patch.object(verify_compare, "_tree", side_effect=trees.__getitem__), \
                patch.object(verify_compare, "_git", side_effect=read), \
                patch.object(verify, "check_python", return_value=[]), patch.object(verify, "check_js", return_value=[]):
            local = verify_compare.compare(BASE, HEAD, impact=True)
        for key in ("context", "impact", "removed", "unscanned"):
            self.assertEqual(remote[key], local[key], key)
        self.assertEqual(len(local["impact"]["traces"]), 5)

        def evidence(report):
            return {(file["file"], group, issue["rule"], issue["line"]) for file in report["files"]
                    for group in ("findings", "advice") for issue in file.get(group, ())}

        self.assertEqual(evidence(remote), evidence(local))
        self.assertTrue({"LOGIC001", "LOGIC002", "QUALITY001", "QUALITY006"} <= {x[2] for x in evidence(remote)})

    def test_graph_charges_aliases_for_bytes_but_shares_the_fetch(self):
        alias = b"import './fee.js';"
        old = {"m/cart.js": alias, "n/cart.js": alias, "z.test.js": b"import './m/cart.js';",
               "n/fee.js": b"export const price = 3;"}
        new = {**old, "m/fee.js": b"export const price = 2;"}
        with patch.object(pr_context, "MAX_NEIGHBORS", 3):
            graph = self.review(old, new)["impact"]
        self.assertEqual(len(self.fetched), 3)
        self.assertEqual((graph["scanned"], graph["limited"]), (4, False))
        self.assertEqual([route[-1]["file"] for route in graph["traces"]], ["m/cart.js", "z.test.js"])
        with patch.object(pr_context, "NEIGHBOR_BYTES", len(alias)):
            graph = self.review(old, new)["impact"]
        self.assertEqual((graph["scanned"], graph["limited"]), (1, True))

    def test_identical_empty_files_cannot_exhaust_work(self):
        old = {f"x{i}.js": b"" for i in range(500)}
        with patch.object(pr_context, "MAX_NEIGHBORS", 3):
            graph = self.review(old, {**old, "a.js": b"export const a = 1;"})["impact"]
        self.assertEqual(len(self.fetched), 1)
        self.assertEqual((graph["scanned"], graph["limited"]), (6, True))

    def test_call_inputs_pay_once_even_when_the_graph_adds_a_different_language(self):
        old = {"a.py": b"import fee", "b.py": b"import fee", "cart.js": b"import './fee.js';"}
        new = {**old, "fee.py": b"fee = 1", "fee.js": b"export const price = 2;"}
        with patch.object(pr_context, "MAX_NEIGHBORS", 2):
            graph = self.review(old, new)["impact"]
        self.assertEqual((graph["scanned"], len(self.fetched), len(graph["traces"])), (3, 2, 3))

    def test_static_search_path_tracks_order_and_cross_folder_imports(self):
        prelude = b"import sys\nfrom pathlib import Path\n"
        source = (prelude + b"import early\nROOT = Path(__file__).resolve().parents[1]\n"
                  b"sys.path.insert(0, str(ROOT / 'lib'))\nfrom fee import total\n")
        old = {"tests/test_order.py": source, "tools/check.py": prelude +
               b"sys.path.append(Path(__file__).parent.parent / 'lib')\nimport fee\n"}
        new = {**old, "lib/early.py": b"first = 1", "lib/fee.py": b"total = 5"}
        graph = self.review(old, new)["impact"]
        self.assertFalse(graph["limited"])
        self.assertEqual([path[-1] for path in graph["traces"]],
                         [{"file": "tests/test_order.py", "line": 6}, {"file": "tools/check.py", "line": 4}])

    def test_search_roots_do_not_execute_code_or_guess_through_ambiguity(self):
        prelude = "import sys\nfrom pathlib import Path\nROOT = Path(__file__).resolve().parents[1]\n"
        paths = {"lib/fee.py", "fee.py"}
        end = "sys.path.append(ROOT / 'lib')\nimport fee"
        def inspect(code, inventory):
            return [(line, item) for line, item in impact._python("tests/x.py", prelude + code, inventory)
                    if item != ""]
        self.assertEqual(inspect(end, paths), [(5, None)])
        for unknown in ("ROOT / '../lib'", "ROOT / '..'", "ROOT / x", "load()", "Path(__file__).parents[3]"):
            self.assertEqual(inspect(f"sys.path.append({unknown})\nimport fee", {"lib/fee.py"}), [(4, None)])
        for shadow in ("sys = other", "Path = other", "ROOT += other", "import other as ROOT"):
            self.assertEqual(inspect(shadow + "\n" + end, {"lib/fee.py"}), [(5, None)])
        self.assertEqual(inspect("sys.path.append(ROOT)\nrun()\nregistry.append(ROOT)\n", set()), [])
        self.assertEqual(inspect("sys.path.append()\n", set()), [(4, None)])
        self.assertEqual(inspect("sys.path.append(ROOT / '" + "a" * 4100 + "')", set()), [(4, None)])
        added = "".join(f"sys.path.append(ROOT / 'd{n}')\n" for n in range(9))
        self.assertEqual(inspect(added, set()), [(12, None)])
