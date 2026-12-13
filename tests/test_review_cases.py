# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep the offline catalog aligned with our published fixtures and expected checks."""
import ast
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scorer import review_cases, web

ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "evals" / "results"


def fixtures(name, *keys):
    path = EVALS / ("2026-12-13-" + name) / "check.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {stmt.targets[0].id: ast.literal_eval(stmt.value)
            for stmt in tree.body if isinstance(stmt, ast.Assign) and stmt.targets[0].id in keys}


class ReviewCases(unittest.TestCase):
    def cli(self, *args, status=0):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(web.code_main(["cases", *args]), status)
        self.assertEqual(bool(err.getvalue()), bool(status))
        return out.getvalue() + err.getvalue()

    def rows(self, *args):
        data = json.loads(self.cli("--json", *args))
        self.assertEqual(data["count"], len(data["cases"]))
        return data["cases"]

    def test_inventory_and_reproduction_paths(self):
        rows = self.rows()
        self.assertEqual(len(rows), len({c["id"] for c in rows}))
        self.assertEqual(len({c["language"] for c in rows}), 9)
        self.assertTrue((ROOT / ".github/ISSUE_TEMPLATE/bug.yml").is_file())
        for case in rows:
            self.assertRegex(case["id"], "^[a-z0-9-]+$")
            self.assertTrue((ROOT / case["runner"]).is_file())
            self.assertIn(case["runner"], case["reproduce"])
            self.assertTrue(case["command"].endswith(" " + case["file"]))
            self.assertEqual(case["outcome"] == "detected", bool(case["rule"]))
            self.assertEqual(case["outcome"] == "control", case["corrected"] is None)
            if case["rule"]:
                self.assertIn(case["line"], range(1, len(case["source"].splitlines()) + 1))

    def test_lint_and_default_misses_match_the_recorded_pairs(self):
        pairs = fixtures("code-review", "PAIRS")["PAIRS"]
        samples = {row["title"]: row for row in self.rows("--outcome", "missed")}
        samples.update({row["title"]: row for row in self.rows() if "code-review" in row["runner"]})
        for title, ext, source, corrected in pairs:
            if ext == "jsx":
                continue  # This catalog focuses on non-security examples.
            row = samples[title]
            self.assertEqual((row["source"], row["corrected"], row["file"]), (source, corrected, "sample." + ext))
        self.assertEqual(self.rows("--rule", "f821")[0]["id"], "undefined-name")

    def test_business_pairs_share_inputs_and_results(self):
        examples = fixtures("business-examples", "EXAMPLES")["EXAMPLES"]
        controls = json.loads((EVALS / "2026-12-13-business-examples/controls.json").read_text())
        rows = self.rows("--outcome", "missed")
        self.assertEqual(len(rows), len(examples) + len(controls))
        self.assertEqual(len(rows), len(self.rows("--rule", "LOGIC001")))
        for case in rows:
            self.assertIsNone(case["contracts"])
            self.assertNotIn("--contracts", case["command"])
            other, = self.rows("--id", case["related"])
            self.assertEqual(other["related"], case["id"])
            self.assertIn("--contracts examples.json", other["command"])
            self.assertEqual(other["contracts"], {"version": 1, "cases": [case["example"]]})
            self.assertEqual(other["rule"], "LOGIC001")
            for key in ("file", "source", "corrected", "example"):
                self.assertEqual(case[key], other[key])
            if case["title"] in examples:
                self.assertEqual(tuple(case["example"][k] for k in ("function", "args", "expected")),
                                 examples[case["title"]])
            else:
                self.assertIn({**case["example"], "label": case["title"], "original": case["source"],
                               "corrected": case["corrected"]}, controls)

    def test_return_types_and_controls_match_the_originals(self):
        types = fixtures("multilingual", "DIRECT", "INDIRECT", "HELPER", "FACTORY", "CLEAN", "AMBIGUOUS")
        types["FACTORY"] = {"cpp": (2, types["FACTORY"])}
        expected = {group.lower() + "-" + lang: data for group, values in types.items()
                    for lang, data in values.items()}
        for case in self.rows("--rule", "TYPE001") + self.rows("--outcome", "control"):
            original = expected.pop(case["id"])
            if case["rule"]:
                self.assertEqual((case["line"], case["source"]), original)
                self.assertEqual(case["corrected"], original[1].replace('"99"', "99"))
            else:
                self.assertEqual(case["source"], original)
            self.assertTrue(case["command"].startswith("ANTI_SLOP_AST=1 "))
        self.assertFalse(expected)

    def test_display_filters_and_help(self):
        self.assertIn("--keyword", self.cli("--help"))
        self.assertIn("No checks ran", self.cli())
        self.assertIn("0 matching", self.cli("--keyword", "nonesuch"))
        self.assertEqual(self.rows("--language", "C++"), self.rows("--language", "cpp"))
        row, = self.rows("--language", "PY", "--keyword", "SubTotal", "--outcome", "Missed")
        self.assertEqual(row["id"], "discount")
        self.assertIn("Known miss", self.cli("--id", "discount"))
        self.assertIn("LOGIC001 on line 2", self.cli("--id", "discount-example"))
        self.assertIn("Clean control", self.cli("--id", "ambiguous-ts"))
        self.assertIn("Clean control", self.cli("--id", "clean-cs"))
        self.assertIn("TYPE001 on line 6", self.cli("--id", "helper-py"))
        self.assertEqual(self.rows("--rule", "eslint(no-debugger)")[0]["id"], "breakpoint")

    def test_offline_draft(self):
        with patch("subprocess.Popen", side_effect=AssertionError), patch("socket.socket", side_effect=AssertionError):
            text = self.cli("--id", "seats-example", "--report")
            data = json.loads(self.cli("--id", "seats-example", "--report", "--json"))
        self.assertEqual(data["report"] + "\n", text)
        for part in ("bug.yml", "can_book(24, 7, 31)", "What happened", "Remove private data",
                     "What you expected", "Environment", "Nothing was sent", "examples.json"):
            self.assertIn(part, text)

    def test_check_pairs_uses_only_the_bundled_contracts(self):
        catalog = self.rows("--rule", "LOGIC001")
        with patch("subprocess.Popen", side_effect=AssertionError), patch("socket.socket", side_effect=AssertionError), \
                patch("builtins.open", side_effect=AssertionError), patch("io.open", side_effect=AssertionError):
            data = json.loads(self.cli("--check", "--json"))
            summary = self.cli("--check")
        self.assertEqual(data["scope"], "business-contracts")
        self.assertEqual((data["count"], data["matched"], data["status"]), (12, 12, "matched"))
        self.assertIn("12/12 pairs matched", summary)
        self.assertIn("No linters or sample code ran", summary)
        for case in data["cases"]:
            check = case.pop("check")
            self.assertEqual(check["status"], "matched")
            self.assertEqual(check["original"]["examples_checked"], 1)
            finding, = check["original"]["findings"]
            self.assertEqual((finding["rule"], finding["line"]), ("LOGIC001", case["line"]))
            self.assertEqual(check["corrected"], {"status": "passed", "examples_checked": 1, "findings": []})
        self.assertEqual(data["cases"], catalog)

    def test_check_filters_output_and_draft(self):
        self.assertEqual(len(self.rows("--check", "--language", "js")), 3)
        args = ["--check", "--id", "discount-example"]
        result = self.cli(*args)
        draft = json.loads(self.cli(*args, "--report", "--json"))["report"]
        for part in ("Business contracts only", "Original LOGIC001 on line 2", "Correction no findings",
                     "subtotal(1000, 150)", "price + discount", "price - discount"):
            self.assertIn(part, result)
            self.assertIn(part, draft)
        self.assertIn("slop-code cases --check --id discount-example", draft)
        self.assertIn("Nothing was sent", draft)
        for filters in (["--id", "discount"], ["--rule", "F821"], ["--outcome", "missed"],
                        ["--language", "rust"], ["--report"], ["--keyword", "private"]):
            error = self.cli("--check", *filters, status=2)
            self.assertIn("discount-example", error)
            self.assertNotIn("private", error)

    def test_check_detects_misses_false_alarms_wrong_locations_and_incomplete_pairs(self):
        case, = self.rows("--id", "discount-example")
        other, = self.rows("--id", "seats-example")
        missed = dict(case, source=case["corrected"])
        for rows, code, status in (
                ([missed], 1, "mismatch"),
                ([dict(case, corrected=case["source"])], 1, "mismatch"),
                ([dict(case, line=1)], 1, "mismatch"),
                ([dict(case, contracts={"version": 1, "cases": []})], 2, "incomplete"),
                ([dict(case, source="")], 2, "incomplete"),
                ([missed, dict(other, corrected="")], 2, "incomplete")):
            with self.subTest(rows=rows), patch.object(review_cases, "_catalog", return_value=rows), \
                    redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
                self.assertEqual(web.code_main(["cases", "--check", "--json"]), code)
                self.assertEqual(err.getvalue(), "")
                data = json.loads(out.getvalue())
                self.assertEqual((data["status"], data["matched"]), (status, 0))
                self.assertEqual(data["cases"][-1]["check"]["status"], status)
                with redirect_stdout(io.StringIO()) as summary:
                    self.assertEqual(web.code_main(["cases", "--check"]), code)
                self.assertIn(status, summary.getvalue())

    def test_browsing_the_catalog_never_evaluates_a_contract(self):
        with patch.object(review_cases.business, "apply", side_effect=AssertionError):
            self.assertNotIn("check", self.rows("--id", "discount-example")[0])
            self.assertIn("No checks ran", self.cli())

    def test_unknown_options_and_private_input_are_never_echoed(self):
        for args in (["--report"], ["--id", "private"], ["--outcome", "private"], ["--language", "private"],
                     ["--id", "discount", "--language", "js"], ["--keyword", "private\x1b[31m"],
                     ["--keyword", "private" * 50], ["--keyword", "  "], ["--private"], ["--rule"]):
            result = self.cli(*args, status=2)
            self.assertNotIn("private", result)
            self.assertNotIn("\x1b", result)
        self.assertEqual(self.rows("--keyword", ".*"), [])
        self.assertNotIn("private", self.cli("--keyword", "private.py", "--json"))
