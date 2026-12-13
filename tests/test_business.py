# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check example selection, private diagnostics and CLI behavior without running target code."""
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scorer import business, repair, verify


def example(**changes):
    return {"file": "price.py", "function": "total", "args": [1000], "expected": 850} | changes


def manifest(*cases):
    return json.dumps({"version": 1, "cases": cases}).encode()


class Contracts(unittest.TestCase):
    def test_strict_envelope_and_numeric_domain(self):
        for data in (b"", b"\xff", b"[]", b"[" * 2000, b'{"version":1,"cases":[]}',
                     b'{"version":1,"version":1,"cases":[{}]}',
                     manifest(example()).replace(b'"version": 1', b'"version": true'),
                     manifest(example()).replace(b'"version": 1', b'"version": 1, "extra": 1'),
                     manifest(example()).replace(b'"expected": 850', b'"expected": 1, "expected": 850'),
                     manifest(*[example(args=[i]) for i in range(65)]), manifest(None),
                     manifest(example(note="private_name"))):
            with self.subTest(data=data[:40]), self.assertRaisesRegex(ValueError, "Use version 1"):
                business.parse(data)
        with self.assertRaisesRegex(ValueError, "64 KiB"):
            business.parse(b" " * (business.LIMIT + 1))
        invalid = {
            "file": [None, "price.rb", "path//price.py", "./file.py", "../price.py", "/price.py",
                     "C:/file.py", "path\\price.py", "\n.py", "\x7f.py", "\ud800.py", "a" * 510 + ".py"],
            "function": [None, "", "a.b", "a" * 97],
            "args": [None, {}, [10**9 + 1], [1.5], [None], [0] * 33],
            "kwargs": [None, [], {"x-": 1}, {"x": "1"}, {"x": float("inf")}],
            "expected": [None, 0.1, {}, 10**15 + 1, [False], [10**15 + 1], [0] * 1025],
        }
        for field, values in invalid.items():
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    business.parse(manifest(example(**{field: value})))
        for opt in ({"kwargs": {}}, {"expected": []}):
            with self.assertRaises(ValueError):
                business.parse(manifest(example(file="price.ts", **opt)))

    def test_groups_by_path_and_retains_original_case_numbers(self):
        cases = [example(args=[1]), example(file="src/price.ts"), example(args=[True])]
        groups = business.parse(b"\xef\xbb\xbf" + manifest(*cases))
        self.assertEqual(groups["price.py"], [(1, cases[0]), (3, cases[2])])
        self.assertEqual(groups["src/price.ts"], [(2, cases[1])])
        self.assertEqual(len(business.parse(manifest(*[example(args=[i]) for i in range(64)]))["price.py"]), 64)

    def test_ambiguous_or_duplicate_examples_are_rejected(self):
        for a, b in [(example(), example(kwargs={})), (example(), example(expected=0)),
                     (example(kwargs={"x": 1, "y": 2}), example(kwargs={"y": 2, "x": 1}))]:
            with self.assertRaisesRegex(ValueError, "one expected result"):
                business.parse(manifest(a, b))

    def test_result_types_and_item_comparison(self):
        for value, expected, difference in [(12.0, 12, None), (2, 1, "returns too much"),
                                            (-1, 0, "returns too little"), (True, True, None),
                                            (False, True, "returns the opposite Boolean result"),
                                            (1, True, "returns the wrong result type"),
                                            (True, 1, "returns the wrong result type"),
                                            ([2], [2], None), ([2], [1], "returns different items"),
                                            ([1], [], "returns the wrong number of items")]:
            self.assertEqual(business._difference(value, expected), difference)

    def test_changed_manifest_links_to_the_unchanged_target(self):
        report = {"file": business.MANIFEST, "status": "passed", "findings": []}
        business.apply(report, b"def total(n):\n    return n", [(4, example())], origin="Proposed", target="price.py")
        finding, = report["findings"]
        self.assertEqual((finding["line"], finding["column"]), (1, 1))
        self.assertEqual(finding["definition"], {"file": "price.py", "line": 2, "column": 12})
        self.assertIn("Proposed example 4", finding["problem"])

    def test_incomplete_preserves_existing_reasons_and_other_findings(self):
        report = {"status": "incomplete", "findings": [], "reason": "Previous issue"}
        business.apply(report, b"\xff", [(1, example())])
        business.apply(report, b"def total(n): return n", [(2, example())])
        self.assertEqual(report["reason"], "Previous issue")
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["examples_checked"], 1)
        self.assertEqual(report["findings"][0]["case"], 2)

    def test_javascript_declines_typescript_only_syntax(self):
        source = b"const total = (n: number): number => n - 150"
        for path, status in [("price.js", "incomplete"), ("price.ts", "passed")]:
            report = {"status": "passed", "findings": []}
            business.apply(report, source, [(1, example(file=path))])
            self.assertEqual(report["status"], status)


class ContractCLI(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        self.path = Path(business.MANIFEST)
        self.path.write_bytes(manifest(example()))
        Path("price.py").write_bytes(b"def total(n): return n - 150\n")

    def cli(self, expected, *args):
        with patch.object(verify, "check_python", return_value=[]), patch.object(verify, "check_js", return_value=[]), \
                redirect_stdout(io.StringIO()) as output:
            code = verify.main(["--contracts", str(self.path), *args])
        text = output.getvalue()
        self.assertEqual(code, expected, text)
        for hidden in ("private_name", "995361", "996361"):
            self.assertNotIn(hidden, text)
        return text

    def test_explicit_targets_allow_extra_files_and_reject_duplicate_aliases(self):
        self.path.write_bytes(manifest(example(), example(file="offer.ts")))
        # Two aliases previously counted twice, concealing the missing second target.
        for paths in (["price.py", "./price.py"], ["price.py", "./price.py", "offer.ts"], ["price.py"]):
            with self.assertRaisesRegex(ValueError, "once"):
                business.read_local(self.path, paths)
        selected = business.read_local(self.path, ["./price.py", "notes.md", "offer.ts"])
        self.assertIsNone(selected["notes.md"])
        self.assertEqual(selected["./price.py"], [(1, example())])
        self.assertEqual(selected["offer.ts"][0][0], 2)
        result = json.loads(self.cli(2, "--json", "price.py", "./price.py"))
        self.assertEqual(result["files"][0]["tool"], "contracts")
        self.assertNotIn("offer.ts", json.dumps(result))

    def test_missing_non_regular_and_invalid_manifests_are_incomplete(self):
        self.path.unlink()
        self.assertIn("regular", self.cli(2, "price.py"))
        self.path.mkdir()
        self.assertIn("regular", self.cli(2, "price.py"))
        self.path.rmdir()
        self.path.write_bytes(b"private_name")
        self.assertIn("Use version 1", self.cli(2, "price.py"))

    def test_mixed_python_typescript_javascript(self):
        self.path.write_bytes(manifest(
            example(args=[995361], kwargs={"discount": 1000}, expected=994361),
            example(file="time.ts", function="seconds", args=[2], expected=120),
            example(file="limit.js", function="admit", args=[2, 2], expected=True)))
        Path("price.py").write_bytes(b"def total(n, *, discount):\n    return n + discount\n")
        Path("time.ts").write_bytes(b"export const seconds = (n: number) => n / 60;")
        Path("limit.js").write_bytes(b"export const admit = (n, m) => n >= m;")
        paths = ["price.py", "time.ts", "limit.js"]
        report = json.loads(self.cli(1, "--json", *paths))
        self.assertEqual(report["finding_count"], 2)
        self.assertEqual([r["examples_checked"] for r in report["files"]], [1, 1, 1])
        first, second = [r["findings"][0] for r in report["files"][:2]]
        self.assertEqual((first["line"], first["column"], first["case"]), (2, 12, 1))
        self.assertEqual((second["rule"], second["case"]), ("LOGIC001", 2))
        self.assertIn("too much", first["problem"])
        self.assertIn("too little", second["problem"])
        Path("price.py").write_bytes(b"def total(n, *, discount): return n - discount")
        Path("time.ts").write_bytes(b"export const seconds = (n: number) => n * 60;")
        self.assertEqual(self.cli(0, *paths).count("Business examples checked"), 3)

    def test_shipping_fee_regression_at_exact_threshold(self):
        for path, params in [("fee.js", "(total, threshold)"),
                             ("fee.ts", "(total: number, threshold: number): number")]:
            with self.subTest(path=path):
                cases = [example(file=path, function="fee", args=[total, 5000], expected=fee)
                         for total, fee in [(4999, 399), (5000, 0), (5001, 0)]]
                self.path.write_bytes(manifest(*cases))
                source = f"export const fee = {params} =>\n  total > threshold ? 0 : 399;"
                Path(path).write_text(source, encoding="utf-8")
                result, = json.loads(self.cli(1, "--json", path))["files"]
                self.assertEqual(result["examples_checked"], 3)
                finding, = result["findings"]
                self.assertEqual((finding["rule"], finding["case"]), ("LOGIC001", 2))
                self.assertEqual((finding["line"], finding["column"]), (2, 3))
                self.assertIn("too much", finding["problem"])
                Path(path).write_text(source.replace("> threshold", ">= threshold"), encoding="utf-8")
                fixed, = json.loads(self.cli(0, "--json", path))["files"]
                self.assertEqual((fixed["examples_checked"], fixed["findings"]), (3, []))

    def test_invoice_calls_a_shipping_helper_at_the_exact_threshold(self):
        fixture = Path(__file__).resolve().parents[1] / "examples/maintenance/invoice.json"
        pair = json.loads(fixture.read_text(encoding="utf-8"))
        # The affected customer pays 399 extra. Both adjacent totals still agree.
        self.path.write_bytes(manifest(*(dict(pair["example"], args=[total], expected=expected)
                                         for total, expected in [(4999, 5398), (5000, 5000), (5001, 5001)])))
        path = Path(pair["example"]["file"])
        path.write_bytes(pair["original"].encode())
        result, = json.loads(self.cli(1, "--json", path.name))["files"]
        self.assertEqual(result["examples_checked"], 3)
        finding, = result["findings"]
        self.assertEqual((finding["rule"], finding["case"], finding["line"]), ("LOGIC001", 2, 5))
        self.assertIn("too much", finding["problem"])
        proposal, delta = repair.propose(path.name, self.path)
        self.assertEqual((proposal["failed"], proposal["line"], proposal["rechecked"]), ([2], 2, 3))
        self.assertIn("+    return total >= threshold", delta)
        self.assertEqual(path.read_bytes(), pair["original"].encode())
        path.write_bytes(pair["corrected"].encode())
        fixed, = json.loads(self.cli(0, "--json", path.name))["files"]
        self.assertEqual((fixed["examples_checked"], fixed["findings"]), (3, []))

    def test_dynamic_expression_declines_without_importing_the_module(self):
        self.path.write_bytes(manifest(example(), example(function="known")))
        Path("price.py").write_bytes(b"def total(n): return private_name(n)\ndef known(n): return n\n")
        report = json.loads(self.cli(2, "--json", "price.py"))
        result, = report["files"]
        self.assertEqual((result["status"], result["examples_checked"]), ("incomplete", 1))
        self.assertIn("example 1", result["reason"])
        self.assertEqual(result["findings"][0]["case"], 2)
