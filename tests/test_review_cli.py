# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review commands, scoring policy and line annotations."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scorer import slop_score


class ReviewCommands(unittest.TestCase):
    def cli(self, *args, text="", expected=0, **kwargs):
        out, err = io.StringIO(), io.StringIO()
        with patch("sys.stdin", io.StringIO(text)), redirect_stdout(out), redirect_stderr(err):
            try:
                status = slop_score.main(list(args), **kwargs)
            except SystemExit as exc:
                status = exc.code
        self.assertEqual(status, expected, err.getvalue())
        if expected == 2:
            self.assertEqual(out.getvalue(), "")
            return err.getvalue()
        return out.getvalue()

    def test_list_rules_allows_a_reader_to_stop_early(self):
        class Head(io.StringIO):
            def write(self, text):
                if self.tell() > 200:
                    raise BrokenPipeError
                return super().write(text)

        with redirect_stdout(Head()) as out:
            self.assertEqual(slop_score.main(["--list-rules"]), 0)
        self.assertGreater(out.tell(), 200)

    def test_virtual_path_selects_same_rules_as_a_file(self):
        text = "import { Line } from 'recharts'\n"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "plot.tsx")
            path.write_text(text, encoding="utf-8")
            disk = self.cli(str(path), "--json")
        stdin = self.cli("-", "--stdin-filename", str(path), "--json", text=text)
        self.assertEqual(stdin, disk)
        self.assertEqual([r["domain"] for r in json.loads(stdin)],
                         ["code", "design", "shipping", "dataviz"])

    def test_default_and_explicit_stdin_domain(self):
        result, = json.loads(self.cli("-", "--json", text="Hello"))
        self.assertEqual((result["file"], result["domain"]), ("<stdin>", "writing"))
        result, = json.loads(self.cli("-", "--json", "--stdin-filename", "draft.any",
                                      "--domain", "writing-es", text="El cambio no es solo técnico, es cultural."))
        self.assertEqual(result["findings"][0]["id"], "E001")

    def test_explanation_includes_both_sides_of_the_rule_and_sources(self):
        detail = json.loads(self.cli("--explain", "e001", "--json"))
        self.assertEqual(detail["domain"], "writing-es")
        self.assertEqual(detail["allowance"], 1)
        self.assertEqual(detail["weight"], 3)
        output = self.cli("--explain", "E001")
        for key in ("why", "title", "id"):
            self.assertIn(detail[key], output)
        for key in ("should_match", "should_not_match", "sources"):
            self.assertIn(detail[key][0], output)
        self.assertIn("Notice (not scored)", self.cli("--explain", "W022"))

    def test_json_catalogue_has_one_explanation_per_rule_id(self):
        rules = json.loads(self.cli("--list-rules", "--json"))
        index = {rule["id"]: rule for rule in rules}
        self.assertEqual(len(index), len(rules))
        self.assertEqual(index["E001"], json.loads(self.cli("--explain", "E001", "--json")))
        self.assertFalse(index["W022"]["scored"])

    def test_ignoring_a_rule_changes_the_gate_only_for_that_invocation(self):
        text = "Dear [Recipient Name],\nI hope this helps."
        args = ["-", "--max-score", "0", "--json"]
        skipped, = json.loads(self.cli(*args, "--ignore-rule", "w004", "--ignore-rule", "W022",
                                       text=text))
        self.assertEqual(skipped["score"], 0)
        self.assertEqual(skipped["findings"] + skipped["notices"], [])
        regular, = json.loads(self.cli(*args, text=text, expected=1))
        self.assertEqual(regular["findings"][0]["id"], "W004")
        self.assertEqual(regular["notices"][0]["id"], "W022")

    def test_mistyped_rules_and_ambiguous_input_are_errors(self):
        for args in [
            ["--explain", "W999"], ["--ignore-rule", "typo", "-"],
            ["--stdin-filename", "a.md", "other.md"], ["-", "-"],
            ["--stdin-filename", "unknown.xyz", "-"], ["--sarif", "-"],
            ["--sarif", "--json", "a.md"], ["--sarif", "--explain", "W001"],
            ["--max-score", "nan", "-"], ["--max-score", "inf", "-"], ["--top", "-1", "-"],
        ]:
            with self.subTest(args=args):
                self.assertIn("error:", self.cli(*args, expected=2))

    def test_compiles_each_domain_once_across_files(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("a.md", "b.md", "c.md"):
                Path(folder, name).write_text("The flight left at noon.", encoding="utf-8")
            with patch.object(slop_score, "load_rules", wraps=slop_score.load_rules) as load:
                self.assertEqual(len(json.loads(self.cli(folder, "--json"))), 3)
                load.assert_called_once_with("writing")

    def test_sarif_includes_all_matching_ranges_not_just_three_examples(self):
        text = "app.use(cors());\n" * 4 + "cors(); cors();\n"
        name = "café #2/app.js"
        args = ["-", "--stdin-filename", name, "--top", "0", "--max-score", "0"]
        doc = json.loads(self.cli(*args, "--sarif", text=text, expected=1))
        self.assertEqual(doc["version"], "2.1.0")
        run, = doc["runs"]
        self.assertEqual([r["id"] for r in run["tool"]["driver"]["rules"]], ["P001"])
        self.assertEqual(len(run["results"]), 5)
        for number, result in enumerate(run["results"], 1):
            self.assertEqual(result["ruleId"], "P001")
            self.assertEqual(result["level"], "warning")
            loc = result["locations"][0]["physicalLocation"]
            self.assertEqual(loc["artifactLocation"]["uri"], "caf%C3%A9%20%232/app.js")
            self.assertEqual(loc["region"], {"startLine": number, "endLine": number})
        self.assertEqual(run["results"][-1]["properties"]["matches"], 2)
        clean = json.loads(self.cli(*args, "--sarif", "--ignore-rule", "P001", text=text))
        self.assertEqual(clean["runs"][0]["results"], [])
        self.assertEqual(clean["runs"][0]["properties"]["ignoredRules"], ["P001"])

    def test_sarif_keeps_multiline_hits_that_touch_the_change(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "app.js")
            path.write_text("cors()\ncors(\n)\ncors()\n", encoding="utf-8")
            with patch.object(slop_score, "changed_lines", return_value={path.resolve(): {3}}):
                doc = json.loads(self.cli(str(path), "--sarif", "--changed-since", "main"))
        finding, = doc["runs"][0]["results"]
        loc = finding["locations"][0]["physicalLocation"]
        self.assertEqual(loc["region"], {"startLine": 2, "endLine": 3})
        self.assertEqual(loc["artifactLocation"]["uri"], path.as_uri())

    def test_sarif_notes_for_notices_and_hits_below_the_allowance(self):
        text = "Dear [Recipient Name],\nIt's not just a tool, it's a partner.\n" + "word " * 1000
        doc = json.loads(self.cli("-", "--stdin-filename", "letter.md", "--sarif",
                                  "--max-score", "0", text=text))
        alerts = {item["ruleId"]: item["level"] for item in doc["runs"][0]["results"]}
        self.assertEqual(alerts, {"W001": "note", "W022": "note"})

    def test_action_can_export_sarif_without_copying_matched_text(self):
        sample = "sk-" + "0a1" * 10
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder, "action.sarif")
            output = self.cli("-", "--stdin-filename", "app.js", "--json", "--max-score", "0",
                              text=sample, sarif_path=report, expected=1)
            sarif = report.read_text(encoding="utf-8")
        self.assertIn("P003", output)
        self.assertNotIn(sample, output)
        self.assertIn("[redacted]", output)
        self.assertNotIn(sample, sarif)
        self.assertEqual(json.loads(sarif)["runs"][0]["results"][0]["ruleId"], "P003")


if __name__ == "__main__":
    unittest.main()
