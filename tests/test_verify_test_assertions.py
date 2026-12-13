# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Retain every S101 while explaining assertions in likely tests."""
import ast
import json
import unittest
from unittest.mock import Mock, patch

from scorer import pr_bot, pr_comment, pr_scan, verify
from test_pr_scan import blob, entry, snapshot


def assertion(line, column):
    return dict(rule="S101", name="assert", line=line, column=column)


def scan(path, source, findings):
    reader = Mock(side_effect=[snapshot(1), [entry(path, "added")], blob(source.encode()), snapshot(1)])
    with patch.object(verify, "check_python", return_value=findings):
        return pr_scan.scan(reader, 7)


class TestAssertionContext(unittest.TestCase):
    def test_async_case_in_a_test_file_still_blocks(self):
        source = "async def test_secret_cart(order):\n    if order:\n        assert order.total == 321789\n"
        issue = assertion(3, 9)
        with patch("ast.parse", wraps=ast.parse) as parse:
            report = scan("tests/test_cart.py", source, [issue])
        parse.assert_called_once()
        file, = report["files"]
        finding, = file["findings"]
        self.assertEqual(file["status"], "findings")
        self.assertTrue(pr_comment.needs_review(report))
        self.assertEqual({k: finding[k] for k in issue}, issue)
        self.assertEqual(finding["scope"], "changed")
        self.assertEqual(finding["reference"], "https://docs.astral.sh/ruff/rules/assert/")
        for output in (pr_comment.render(report, 7), "\n".join(pr_bot._summary_rows(report))):
            for part in ("S101", "suggest a test", "Optimized Python", "runner", "test_cart.py#L3"):
                self.assertIn(part, output)
        self.assertNotIn("secret_cart", json.dumps(report))
        self.assertNotIn("321789", json.dumps(report))

    def test_same_file_helpers_nested_functions_and_other_rules_keep_their_guidance(self):
        source = """assert True
class TestCheckout:
    def test_total(self):
        def helper():
            assert True
        class Nested:
            assert True
        assert True

    def setup(self):
        assert True

def helper():
    assert True
"""
        issues = [assertion(n, c) for n, c in [(1, 1), (5, 13), (7, 13), (8, 9), (11, 9), (14, 5)]]
        issues.append(dict(rule="F821", name="undefined-name", line=8, column=9))
        report = scan("cart_test.py", source, issues)
        findings = report["files"][0]["findings"]
        self.assertEqual(len(findings), len(issues))
        for index, issue in enumerate(issues):
            finding = findings[index]
            if issue == assertion(8, 9):
                self.assertIn("suggest a test", finding["problem"])
            else:
                self.assertEqual(finding, dict(verify.explain("ruff", issue), scope="changed"))

    def test_coordinates_are_one_based_characters_even_on_unicode_lines(self):
        source = "def test_café(): assert True\r\n"
        column = source.index("assert") + 1
        issues = [assertion(1, column), assertion(1, column + 1)]
        first, second = scan("café_test.py", source, issues)["files"][0]["findings"]
        self.assertIn("suggest a test", first["problem"])
        self.assertEqual(second, dict(verify.explain("ruff", issues[1]), scope="changed"))

    def test_fixtures_are_not_test_cases(self):
        for decorator in ("@fixture", "@pytest.fixture", "@pytest_asyncio.fixture(scope='module')"):
            with self.subTest(decorator=decorator):
                source = decorator + "\ndef test_data():\n    assert True\n"
                issue = assertion(3, 5)
                file, = scan("test_inputs.py", source, [issue])["files"]
                self.assertEqual(file["findings"], [dict(verify.explain("ruff", issue), scope="changed")])

    def test_ambiguous_context_keeps_original_warning(self):
        issue = assertion(2, 5)
        for path, text in (
            ("shop.py", "def test_discount():\n    assert True"),
            ("test_shop.py", "def process():\n    assert True"),
            ("test_shop.py", "class Service:\n    assert True"),
            ("test_shop.py", "def test_discount():\n    value = 'assert True'"),
            ("test_shop.py", "def test_discount():\n    assert ("),
            ("test_shop.py", "def test_discount():\n    assert True\n#" + "x" * 131072),
        ):
            with self.subTest(path=path, prefix=text[:40]):
                file, = scan(path, text, [issue])["files"]
                self.assertEqual(file["findings"], [dict(verify.explain("ruff", issue), scope="changed")])
