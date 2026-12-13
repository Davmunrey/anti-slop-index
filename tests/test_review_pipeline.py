# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the same local, read-only and comment paths used in a real review."""
import base64
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from scorer import pr_bot, pr_comment, pr_scan, verify
from test_pr_context import BASE, HEAD, BAD, CALLER, OLD, PATH, POLICY, TEST, Repository, run


def event():
    return dict(state="open", changed_files=1, base=dict(sha=BASE), head=dict(sha=HEAD))


def changed(path, data, **extra):
    item = dict(filename=path, status="modified", sha="d" * 40)
    item.update(extra)
    return [[item], dict(encoding="base64", content=base64.b64encode(data).decode())]


def review(files):
    return dict(sha=HEAD, unscanned=0, files=files, removed=0)


class ReviewPipeline(unittest.TestCase):
    def test_from_pr_change_to_line_link_and_unchanged_test(self):
        old = {PATH: OLD, "src/store/checkout.py": CALLER, "tests/test_store.py": TEST,
               "anti-slop.contracts.json": POLICY}
        repo = Repository(old, {**old, PATH: BAD})
        patch_text = "@@ -2 +2 @@\n-    return price - discount\n+    return price + discount"
        read = Mock(side_effect=[event(), *changed(PATH, BAD, additions=1, deletions=1, patch=patch_text),
                                 *repo.trees.values(), event()])
        with patch.object(verify, "check_python", return_value=[]):
            report = pr_scan.scan(read, 17, read_many=repo.many, with_context=True)
        self.assertEqual(report["base"], BASE)
        self.assertEqual(report["context"]["assertions"], 1)
        findings = report["files"][0]["findings"]
        self.assertEqual([item["rule"] for item in findings], ["LOGIC001", "LOGIC002"])
        self.assertEqual([item["scope"] for item in findings], ["changed", "changed"])
        self.assertTrue(pr_comment.needs_review(report))
        for output in (pr_comment.render(report, 17), "\n".join(pr_bot._summary_rows(report))):
            for part in ("LOGIC002", "LOGIC001", "1 assertion", "1 example", "2 of 2 unchanged",
                         "tests/test_store.py#L4", PATH + "#L2", "1 business example"):
                self.assertIn(part, output)
            self.assertNotIn("price + discount", output)
            self.assertNotIn("1000", output)

    def test_base_changes_in_flight_or_before_posting(self):
        stale = dict(event(), base=dict(sha="e" * 40))
        with self.assertRaisesRegex(ValueError, "base"):
            pr_scan.scan(Mock(return_value=dict(event(), base={})), 11, with_context=True)
        reader = Mock(side_effect=[event(), *changed("a.md", b"sample"), stale])
        with self.assertRaisesRegex(ValueError, "changed"):
            pr_scan.scan(reader, 11, with_context=True)
        with patch.object(pr_bot, "request", side_effect=[[], stale]) as api:
            with self.assertRaisesRegex(ValueError, "stale"):
                pr_bot.publish(11, HEAD, pr_comment.MARKER, base=BASE)
            self.assertEqual(api.call_count, 2)

    def test_missing_tree_is_visible_and_blocks_review(self):
        get = Mock(side_effect=[event(), *changed("a.ts", b"export const qty = 4;", status="added"),
                                OSError("private"), event()])
        with patch.object(verify, "check_js", return_value=[]):
            report = pr_scan.scan(get, 12, with_context=True)
        self.assertTrue(pr_comment.needs_review(report))
        comment = pr_comment.render(report, 12)
        self.assertIn("Repository checks incomplete", comment)
        self.assertNotIn("private", comment)
        self.assertIn("Automated check blocked", comment)

    def test_late_scopes_preserve_uncertainty(self):
        for changes, expected in (({"status": "added"}, "changed"), ({"status": "modified"}, "unknown"),
                                  (dict(status="modified", additions=1, deletions=0,
                                        patch="@@ -0,0 +1 @@\n+new"), "context")):
            item = {"line": 2, "scope": "unknown"}
            pr_scan._scope_context([dict(file="app.py", findings=[item])], {"app.py": changes})
            self.assertEqual(item["scope"], expected)

    @patch.dict(os.environ, GITHUB_REPOSITORY="team/project", PR_NUMBER="22", GITHUB_EVENT_NAME="issue_comment")
    def test_scan_output_binds_the_publisher_to_both_revisions(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "output"
            report = dict(review([]), base=BASE)
            with patch.dict(os.environ, GITHUB_OUTPUT=str(out)), patch.object(pr_bot, "scan", return_value=report):
                pr_bot.main("scan")
            payload = out.read_text().split("=", 1)[1]
            with patch.dict(os.environ, REVIEW=payload), patch.object(pr_bot, "publish") as publish:
                with self.assertRaises(SystemExit):
                    pr_bot.main("publish")
            self.assertEqual(publish.call_args.kwargs, {"base": BASE})

    def test_duplicate_links_and_limited_counts_do_not_block(self):
        inputs = verify.ReviewInputs()
        block = "".join(f"const line{n} = choices.select(warehouse, {n});\n" for n in range(12))
        with patch.object(verify, "check_js", return_value=[]):
            reports = [verify.check_input(name, block.encode(), inputs) for name in ("left.js", "right.js")]
        inputs.finish(reports)
        self.assertEqual(reports[1]["advice"][0]["rule"], "DUP001")
        reports[1]["advice"] *= 5
        reports[1].update(duplicates_limited=True, checks=["extra"])
        report = dict(review(reports), context=dict(removed_examples=1, limited=True))
        self.assertFalse(pr_comment.needs_review(report))
        with redirect_stdout(io.StringIO()) as out:
            verify.display(reports[1])
        self.assertIn("Original at", out.getvalue())
        self.assertIn("Duplicate check limited", out.getvalue())
        self.assertIn("Also checked", out.getvalue())
        comment = pr_comment.render(report, 5)
        self.assertEqual(comment.count("DUP001"), 4)
        self.assertIn("all 5 suggestions", comment)
        summary = "\n".join(pr_bot._summary_rows(report))
        self.assertEqual(summary.count("DUP001"), 5)
        for text in (comment, summary):
            for part in ("other block", "left.js#L1", "right.js#L1", "non-blocking", "duplicate check limited",
                         "Context was sampled", "drops 1 input"):
                self.assertIn(part, text)
            self.assertNotIn("warehouse", text)

    def test_type_and_secret_findings_survive_missing_linter(self):
        value = "".join(f"a{i}Z" for i in range(8))
        data = ('def count() -> int:\n    return "blue"\napi_key="' + value + '"\n').encode()
        with patch.object(verify, "check_python", side_effect=FileNotFoundError()):
            report = verify.review_bytes("shop.py", data)
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual([i["rule"] for i in report["findings"]], ["TYPE001", "SECRET003"])
        self.assertNotIn(value, json.dumps(report))
        self.assertNotIn("blue", json.dumps(report))
        ruff = dict(rule="S105", name="hardcoded-password-string", line=3, column=9)
        with patch.object(verify, "check_python", return_value=[ruff]):
            report = verify.review_bytes("shop.py", data)
        self.assertEqual([i["rule"] for i in report["findings"]], ["S105", "TYPE001"])

    def test_quality_and_external_locations_in_cli(self):
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "query.sql"
            target.write_text("SELECT * FROM sample WHERE owner = NULL;\n")
            path = Path(root) / "input.sarif"
            path.write_text("{}")
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(verify.main(["--sarif", str(path), str(target)]), 2)
            self.assertIn("Export fresh reports", out.getvalue())
            self.assertIn("QUALITY006", out.getvalue())
            self.assertIn("Non-blocking suggestions", out.getvalue())
            self.assertIn("Limited checks", out.getvalue())
            with patch.object(verify.verify_sarif, "apply", return_value=1) as importer:
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(verify.main(["--sarif", "a", "--sarif", "b", str(target)]), 0)
                self.assertIn("External SARIF locations matched · 1", out.getvalue())
                self.assertEqual(importer.call_args.args[0], ["a", "b"])

    def test_strong_evidence_changes_the_check_result_and_links_the_exact_line(self):
        value = "".join(f"a{i}Z" for i in range(8))
        for filename, source, rule in (
            ("sample.env", "API_KEY=" + value, "SECRET003"),
            ("Shop.java", "switch (x) { case 1: a(); case 1: b(); }", "QUALITY001"),
            ("cost.py", 'def cost() -> int: return "text"', "TYPE001"),
        ):
            with self.subTest(filename=filename), patch.object(verify, "check_python", return_value=[]):
                result = verify.review_bytes(filename, source.encode())
                self.assertEqual(result["status"], "findings")
                report = review([result])
                self.assertTrue(pr_comment.needs_review(report))
                body = pr_comment.render(report, 11)
                self.assertIn(rule, body)
                self.assertIn(filename + "#L1", body)
                self.assertNotIn(value, body)

    def test_selected_calls_are_bounded_and_declared(self):
        calls = verify.ReviewInputs(local_root=".")
        calls.ts_remaining = 0
        with patch.dict(os.environ, ANTI_SLOP_AST="1"), patch.object(verify, "check_js", return_value=[]):
            item = verify.check_input("cart.ts", b"export const total = 90;", calls)
            self.assertTrue(item["calls_limited"])
            with redirect_stdout(io.StringIO()) as output:
                verify.display(item)
            self.assertIn("Call checks limited", output.getvalue())
            self.assertIn("call checks limited", pr_comment.render(review([item]), 2))

    @patch.object(verify, "check_python", return_value=[])
    def test_a_python_parse_limit_is_visible_even_if_lint_passes(self, lint):
        calls = verify.ReviewInputs()
        calls.remaining = 1
        item = verify.check_input("cart.py", b"pass", calls)
        self.assertTrue(item["calls_limited"])
        body = pr_comment.render(review([item]), 3)
        self.assertIn("Call checks limited", body)
        self.assertIn("Manual review required", body)
        self.assertNotIn("found no issues", body)
        self.assertNotIn("Context was sampled", body)


if os.environ.get("ANTI_SLOP_AST") == "1":
    class TypeScriptPipeline(unittest.TestCase):
        old = b"export const total = (price: number, amount: number): number => price - amount;"
        new = b"export const total = (price: number): number => price;"
        caller = b'import {total} from "./price";\nexport const order = total(500, 60);'

        @patch.object(verify, "check_js", return_value=[])
        def test_changed_signature_links_unchanged_caller_on_the_pr(self, lint):
            repo = Repository({"price.ts": self.old, "order.ts": self.caller},
                              {"price.ts": self.new, "order.ts": self.caller})
            delta = "@@ -1 +1 @@\n-" + self.old.decode() + "\n+" + self.new.decode()
            reader = Mock(side_effect=[event(), *changed("price.ts", self.new, patch=delta, additions=1, deletions=1),
                                       *repo.trees.values(), event()])
            report = pr_scan.scan(reader, 14, read_many=repo.many, with_context=True)
            self.assertEqual(report["context"]["typescript"], dict(read=1, eligible=1, calls=1, limited=False))
            self.assertEqual(report["files"][0]["findings"][0]["scope"], "changed")
            self.assertTrue(pr_comment.needs_review(report))
            for text in (pr_comment.render(report, 14), "\n".join(pr_bot._summary_rows(report))):
                for piece in ("TS-CALL001", "price.ts#L1", "order.ts#L2", "1 of 1 unchanged TypeScript"):
                    self.assertIn(piece, text)
                self.assertNotIn("500", text)

        @patch("scorer.pr_context.MAX_NEIGHBORS", 1)
        @patch.object(verify, "check_js", return_value=[])
        def test_omitted_ambiguous_path_cannot_enable_a_match(self, lint):
            for target in ("price.ts", "price/index.ts"):
                base = {"order.ts": self.caller, target: self.old}
                rival = "price/index.ts" if target == "price.ts" else "price.ts"
                base[rival] = b" " * (128 * 1024 + 1)
                repo = Repository(base, {**base, target: self.new})
                reader = Mock(side_effect=[event(), *changed(target, self.new), *repo.trees.values(), event()])
                report = pr_scan.scan(reader, 12, read_many=repo.many, with_context=True)
                self.assertEqual(report["context"]["typescript"]["calls"], 0)
                self.assertIn("Context was sampled", pr_comment.render(report, 12))

        @patch.object(verify, "check_js", return_value=[])
        def test_local_check_shows_the_import_site_and_the_definition(self, lint):
            with tempfile.TemporaryDirectory() as root:
                price, order = Path(root) / "price.ts", Path(root) / "order.ts"
                price.write_bytes(self.new)
                order.write_bytes(self.caller)
                with redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(verify.main([str(price), str(order)]), 1)
                for text in ("TS-CALL001", "TypeScript calls checked", 'price.ts":1', 'order.ts":2'):
                    self.assertIn(text, output.getvalue())
                price.write_bytes(self.old)
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(verify.main([str(price), str(order)]), 0)

        @patch("scorer.pr_context.MAX_NEIGHBORS", 1)
        @patch.object(verify, "check_js", return_value=[])
        def test_direct_import_wins_over_alphabetically_earlier_sibling(self, lint):
            caller = self.caller.replace(b"./price", b"../lib/price")
            base = {"lib/price.ts": self.new, "cart/a.ts": self.old}
            repo = Repository(base, {**base, "cart/order.ts": caller})
            reader = Mock(side_effect=[event(), *changed("cart/order.ts", caller, status="added"),
                                       *repo.trees.values(), event()])
            report = pr_scan.scan(reader, 14, read_many=repo.many, with_context=True)
            self.assertEqual(repo.read, [self.new])
            self.assertEqual(report["context"]["typescript"], dict(read=1, eligible=2, calls=1, limited=True))
            self.assertEqual(report["files"][0]["findings"][0]["definition"]["file"], "lib/price.ts")

        def test_partial_typescript_context_never_gets_a_clean_summary(self):
            item = dict(file="a.ts", status="passed", tool="oxlint", findings=[])
            context = dict(typescript=dict(read=1, eligible=2, calls=0, limited=True))
            body = pr_comment.render(dict(review([item]), context=context), 3)
            self.assertIn("Context was sampled", body)
            self.assertIn("Manual review required", body)
            self.assertNotIn("found no issues", body)


class EditedTestReview(unittest.TestCase):
    def test_no_unchanged_neighbors_with_a_preserved_assertion_and_refactor_control(self):
        test_path = "test_pricing.py"
        check = b"from store.pricing import total\n\ndef test_bill():\n    assert total(1000, 100) == 900\n"
        revised = b"# Prices in cents.\n" + check
        for data, expected in ((BAD, ["LOGIC002"]), (OLD.replace(b"- discount", b"+ (-discount)"), [])):
            with self.subTest(data=data):
                repo = Repository({PATH: OLD, test_path: check}, {PATH: data, test_path: revised})
                initial = dict(event(), changed_files=2)
                implementation, content = changed(PATH, data)
                tests, updated = changed(test_path, revised)
                read = Mock(side_effect=[initial, implementation + tests, content, updated, *repo.trees.values(), initial])
                with patch.object(verify, "check_python", return_value=[]):
                    report = pr_scan.scan(read, 17, read_many=repo.many, with_context=True)
                context = report["context"]
                self.assertEqual((context["eligible"], context["assertions"], context["limited"]), (0, 1, False))
                findings = report["files"][0]["findings"]
                self.assertEqual([item["rule"] for item in findings], expected)
                if expected:
                    comment = pr_comment.render(report, 17)
                    self.assertIn("test_pricing.py#L5", comment)
                    self.assertIn(PATH + "#L2", comment)
                    self.assertNotIn("1000", comment)

    def test_only_read_prior_versions_for_a_possible_pair_and_respect_the_cap(self):
        test_path = "test_pricing.py"
        base = {PATH: OLD, test_path: TEST}
        for path, data in ((PATH, BAD), (test_path, TEST + b"\n")):
            repo = Repository({path: base[path]}, {path: data})
            result, _ = run({path: base[path]}, {path: data}, path, repo=repo)
            self.assertEqual((repo.read, result["assertions"], result["limited"]), ([], 0, False))
        head = {PATH: BAD, test_path: TEST + b"\n"}
        with patch("scorer.pr_context.MAX_PRIOR", 1):
            result, _ = run(base, head, PATH, test_path)
        self.assertEqual((result["assertions"], result["limited"]), (0, True))
