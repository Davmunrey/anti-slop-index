# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Real Python syntax, two-file imports, CLI output and the GitHub comment."""
import base64
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from scorer import pr_bot, pr_comment, pr_scan, verify, verify_calls

DEFINITION = "# Amounts in cents.\ndef total(price, *, discount):\n    return price - discount\n"
CALLER = "from pricing import total\n\namount = total(1000, 150)\n"
SHA = "a" * 40


def inspect(sources):
    calls = verify_calls.PythonCalls()
    reports = []
    for path, source in sources.items():
        calls.add(path, source.encode())
        reports.append(dict(file=path, status="passed", findings=[]))
    calls.finish(reports)
    return reports[0]


class PythonCallTests(unittest.TestCase):
    def test_explicit_imports_resolve_regardless_of_review_order(self):
        for caller, definition, statement in (
                ("run.py", "pricing.py", "from pricing import total as cost\ncost(1)"),
                ("run.py", "src/pricing.py", "import pricing\npricing.total(1)"),
                ("run.py", "src/pkg/pricing.py", "import pkg.pricing as p\np.total(1)"),
                ("pkg/run.py", "pkg/pricing.py", "from . import pricing as p\np.total(1)"),
                ("pkg/sub/run.py", "pkg/pricing.py", "from ..pricing import total\ntotal(1)"),
                ("pkg/run.py", "pkg/__init__.py", "from . import total\ntotal(1)")):
            with self.subTest(statement=statement):
                report = inspect({caller: statement, definition: DEFINITION})
                self.assertEqual(report["calls_checked"], 1)
                issue, = report["findings"]
                self.assertEqual((issue["rule"], issue["line"]), ("PY-CALL002", 2))
                self.assertEqual(issue["definition"], {"file": definition, "line": 2})
                self.assertNotIn("scope", issue)

    def test_only_explicit_unambiguous_calls_are_counted(self):
        source = """async def add(a, *, b=1): return a + b
add(1)
add(1, b=2)
add(*items)
add(**kwargs)
add(1, bad=3)
"""
        result = inspect({"local.py": source})
        self.assertEqual(result["calls_checked"], 3)
        self.assertEqual(result["findings"][0]["rule"], "PY-CALL005")
        for code in ("def total(*args): pass\ndef total(): pass\ntotal(1)",
                     "@wrap\ndef total(): pass\ntotal(1)",
                     "from pricing import total\ntotal = other\ntotal()",
                     "from pricing import total\ndef fn(total): total()",
                     "from pricing import total\nfrom unknown import *\ntotal()",
                     "from pricing import total\ntry: pass\nexcept Exception as total: total()",
                     "import pricing\npricing.total = replacement\npricing.total()",
                     "from pricing import total\ntotal.method()",
                     "import pricing\npricing()",
                     "from ....pricing import total\ntotal()",
                     "from pricing import total\nmatch x:\n case total: total()",
                     "def broken(:"):
            with self.subTest(code=code):
                report = inspect({"run.py": code, "pricing.py": DEFINITION})
                self.assertNotIn("calls_checked", report)
                self.assertEqual(report["status"], "passed")

    def test_no_guessing_from_a_shared_subdirectory_or_ambiguous_modules(self):
        sources = {"pkg/run.py": "import logging\nlogging.info('ok')", "pkg/logging.py": "def info(x,y): pass"}
        self.assertNotIn("calls_checked", inspect(sources))
        for duplicate in ("src/pricing.py", "pricing/__init__.py"):
            self.assertNotIn("calls_checked", inspect({"run.py": CALLER, "pricing.py": DEFINITION,
                                                        duplicate: "def total(): pass"}))

    def test_unicode_columns_and_line_endings(self):
        result = inspect({"run.py": "from pricing import total\r\nñ = total(1)\r", "pricing.py": DEFINITION})
        self.assertEqual(result["findings"][0]["column"], 5)

    def test_budgets_leave_the_independent_file_check_intact(self):
        calls = verify_calls.PythonCalls()
        with patch.object(verify_calls, "MAX_MODULE", 5):
            calls.add("long.py", b"pass\n\n")
        calls.remaining = 5
        calls.add("stub.pyi", b"pass")
        calls.add("ok.py", b"pass")
        calls.add("other.py", b"pass")
        self.assertEqual(list(calls.files), ["ok.py"])
        self.assertEqual(calls.remaining, 1)
        with patch.object(verify, "check_python", side_effect=FileNotFoundError()):
            result = verify.check_input("input.py", b"x", calls)
        self.assertEqual(result["status"], "incomplete")
        self.assertNotIn("input.py", calls.files)

    @patch.object(verify, "check_python", return_value=[])
    def test_cli_prints_both_locations_and_clears_the_finding_after_the_fix(self, check):
        with tempfile.TemporaryDirectory() as folder:
            run, pricing = Path(folder) / "run.py", Path(folder) / "pricing.py"
            run.write_text(CALLER)
            pricing.write_text(DEFINITION)
            args = ["--python-root", folder, str(run), str(pricing)]
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(verify.main(args), 1)
            self.assertIn('run.py":3:10  PY-CALL001', out.getvalue())
            self.assertIn('pricing.py":2', out.getvalue())
            self.assertNotIn("1000", out.getvalue())
            run.write_text(CALLER.replace("150", "discount=150"))
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(verify.main(["--json", *args]), 0)
            report = json.loads(out.getvalue())
            self.assertEqual(report["files"][0]["calls_checked"], 1)
            self.assertEqual(report["finding_count"], 0)

    @patch.object(verify, "check_python", return_value=[])
    def test_pr_links_to_both_ends_of_a_broken_call_and_preserves_diff_scope(self, check):
        info = dict(state="open", changed_files=2, head=dict(sha=SHA))
        for change, expected in [
                ({"status": "added"}, "changed"),
                ({"status": "modified"}, "unknown"),
                (dict(status="modified", additions=1, deletions=0, patch="@@ -2,0 +3 @@\n+added"), "changed"),
                (dict(status="modified", additions=1, deletions=0, patch="@@ -0,0 +1 @@\n+added"), "context")]:
            entries = [dict(filename="run.py", sha="b" * 40, **change),
                       dict(filename="pricing.py", sha="c" * 40, status="modified")]
            blobs = [dict(encoding="base64", content=base64.b64encode(text.encode()).decode())
                     for text in (CALLER, DEFINITION)]
            report = pr_scan.scan(Mock(side_effect=[info, entries, *blobs, info]), 42)
            self.assertTrue(pr_comment.needs_review(report))
            issue, = report["files"][0]["findings"]
            self.assertEqual(issue["scope"], expected)
            with patch.dict(os.environ, GITHUB_REPOSITORY="other/repo"):
                summary = "\n".join(pr_bot._summary_rows(report))
            for body in (pr_comment.render(report, 42, "other/repo"), summary):
                self.assertIn(f"other/repo/blob/{SHA}/run.py#L3", body)
                self.assertIn(f"other/repo/blob/{SHA}/pricing.py#L2", body)
                self.assertIn("PY-CALL001", body)
                self.assertNotIn("1000", body)

    @patch.object(verify, "check_python", return_value=[])
    def test_recovered_raw_file_is_included_and_existing_findings_survive(self, check):
        budget = pr_bot.ReadBudget()
        response = Mock()
        response.getheader.return_value = str(len(CALLER))
        response.read.return_value = CALLER.encode()
        caller = pr_bot._review_raw("run.py", response, budget.calls)
        caller.update(status="findings", findings=[dict(rule="existing")])
        other = verify.check_input("pricing.py", DEFINITION.encode(), budget.calls)
        budget.calls.finish([other, caller])
        self.assertEqual([x["rule"] for x in caller["findings"]], ["existing", "PY-CALL001"])
