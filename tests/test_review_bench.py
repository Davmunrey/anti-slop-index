# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Score every reviewer with the same matching rules and honest intervals."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from scorer import review_bench, web

ROOT = Path(__file__).resolve().parent.parent
TRUTH = {"defects": [
    {"id": "a", "case": "pr-1", "file": "src/cart.ts", "lines": [10]},
    {"id": "b", "case": "pr-1", "file": "src/cart.ts", "lines": [14]},
    {"id": "c", "case": "pr-2", "file": "app/fees.py", "lines": [5, 40]},
    {"id": "d", "case": "pr-3", "file": "lib/date.js", "lines": [99]},
]}


def finding(case, file, line, end=None, message="", kind="finding"):
    row = {"case": case, "file": file, "line": line, "message": message, "kind": kind}
    if end is not None:
        row["end_line"] = end
    return row


class Scoring(unittest.TestCase):
    def setUp(self):
        self.defects = review_bench.load_truth(TRUTH)

    def run_tool(self, rows, labels=None, tolerance=3):
        tool, findings = review_bench.load_findings({"tool": "t", "findings": rows})
        return review_bench.score(self.defects, findings, labels, tolerance, tool)

    def test_recall_precision_and_tolerance(self):
        report = self.run_tool([finding("pr-1", "src/cart.ts", 12), finding("pr-2", "app/fees.py", 37),
                                finding("pr-2", "app/fees.py", 20)])
        self.assertEqual((report["detected"], report["defects"]), (2, 4))
        self.assertEqual(report["recall"], 0.5)
        self.assertEqual(report["precision"], round(2 / 3, 4))
        self.assertEqual(report["unlabelled"], 1)
        self.assertEqual(report["missed"], ["b", "d"])
        strict = self.run_tool([finding("pr-2", "app/fees.py", 37)], tolerance=0)
        self.assertEqual(strict["detected"], 0)
        span = self.run_tool([finding("pr-2", "app/fees.py", 30, 41)], tolerance=0)
        self.assertEqual(span["detected"], 1)

    def test_matching_is_maximal_and_independent_of_order(self):
        wide = finding("pr-1", "src/cart.ts", 11, 13)
        narrow = finding("pr-1", "src/cart.ts", 10, message="other")
        for rows in ([wide, narrow], [narrow, wide]):
            report = self.run_tool(rows, tolerance=1)
            self.assertEqual(report["detected"], 2)
            self.assertEqual(report["matched"], 2)
            self.assertEqual(report["duplicates"], 0)

    def test_duplicates_and_noise_lower_strict_precision(self):
        rows = [finding("pr-3", "lib/date.js", 99), finding("pr-3", "lib/date.js", 100, message="again")]
        report = self.run_tool(rows)
        self.assertEqual((report["detected"], report["duplicates"], report["precision"]), (1, 1, 0.5))
        self.assertEqual(report["f1"], round(2 * 0.25 * 0.5 / 0.75, 4))

    def test_labels_separate_new_bugs_from_false_alarms(self):
        rows = [finding("pr-1", "src/cart.ts", 10), finding("pr-1", "src/cart.ts", 80, message="x"),
                finding("pr-1", "src/cart.ts", 90, message="y"), finding("pr-1", "src/cart.ts", 95, message="z")]
        first = self.run_tool(rows)
        keys = [row["key"] for row in first["to_label"]]
        self.assertEqual(len(keys), 3)
        report = self.run_tool(rows, labels={keys[0]: "valid", keys[1]: "invalid"})
        self.assertEqual((report["labelled_valid"], report["labelled_invalid"], report["unlabelled"]), (1, 1, 1))
        self.assertEqual(report["precision"], 0.5)
        self.assertEqual(report["precision_adjudicated"], round(2 / 3, 4))

    def test_cases_files_and_scope_must_agree(self):
        report = self.run_tool([finding("pr-2", "src/cart.ts", 10), finding("other", "src/cart.ts", 10),
                                finding(None, "src/cart.ts", 14)])
        self.assertEqual(report["out_of_scope"], 1)
        self.assertEqual(report["findings"], 2)
        self.assertEqual(report["detected"], 1)

    def test_empty_output_scores_zero_without_dividing_by_zero(self):
        report = self.run_tool([])
        self.assertEqual((report["recall"], report["precision"], report["f1"]), (0.0, None, 0.0))
        self.assertIsNone(report["precision_ci"])
        self.assertEqual(report["recall_ci"][0], 0.0)

    def test_wilson_interval_contains_the_estimate(self):
        low, high = review_bench.wilson(2, 48)
        self.assertLess(low, 2 / 48)
        self.assertGreater(high, 2 / 48)
        self.assertLess(high, 0.15)
        self.assertEqual(review_bench.wilson(5, 5)[1], 1.0)

    def test_breakdowns_by_language_and_kind(self):
        report = self.run_tool([finding("pr-1", "src/cart.ts", 10, kind="bug"),
                                finding("pr-2", "app/fees.py", 70, kind="risk")])
        self.assertEqual(report["by_language"]["typescript"], {"defects": 2, "detected": 1, "findings": 1, "matched": 1})
        self.assertEqual(report["by_language"]["python"]["findings"], 1)
        self.assertEqual(report["by_kind"]["risk"], {"findings": 1, "matched": 0})


class Inputs(unittest.TestCase):
    def test_historical_manifests_in_this_repository_load(self):
        pairs = review_bench.load_truth(json.loads((ROOT / "evals/results/2026-12-13-projects/pairs.json").read_text()))
        self.assertEqual(len(pairs), 48)
        self.assertTrue(all("@" in d["case"] for d in pairs))
        dayjs = review_bench.load_truth(json.loads((ROOT / "evals/results/2026-12-13-projects/dayjs.json").read_text()))
        self.assertEqual(len(dayjs), 6)
        self.assertEqual({d["language"] for d in dayjs}, {"javascript"})

    def test_sarif_reports_are_scored_like_json(self):
        sarif = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "Semgrep"}},
                                               "properties": {"case": "pr-3"}, "results": [
            {"level": "error", "message": {"text": "offset"}, "locations": [{"physicalLocation": {
                "artifactLocation": {"uri": "./lib/date.js"}, "region": {"startLine": 98, "endLine": 99}}}]},
            {"message": {"text": "no location"}}]}]}
        tool, findings = review_bench.load_findings(sarif)
        self.assertEqual(tool, "Semgrep")
        self.assertEqual(len(findings), 1)
        report = review_bench.score(review_bench.load_truth(TRUTH), findings, tool=tool)
        self.assertEqual(report["detected"], 1)
        self.assertEqual(report["by_kind"], {"error": {"findings": 1, "matched": 1}})

    def test_reject_unsafe_or_malformed_input(self):
        bad_truth = (None, {}, {"defects": []}, {"defects": [{"id": "a", "file": "/etc/x.py", "lines": [1]}]},
                     {"defects": [{"id": "a", "file": "../x.py", "lines": [1]}]},
                     {"defects": [{"id": "a", "file": "x.py", "lines": [0]}]},
                     {"defects": [{"id": "a", "file": "x.py", "lines": [True]}]},
                     {"defects": [{"id": "a", "file": "x.py", "lines": [1]}, {"id": "a", "file": "y.py", "lines": [1]}]})
        for data in bad_truth:
            with self.subTest(truth=data), self.assertRaises(review_bench.BenchError):
                review_bench.load_truth(data)
        bad_findings = ([], {"findings": None}, {"findings": [{"file": "x.py", "line": 3, "end_line": 2}]},
                        {"findings": [{"file": "file:///abs/x.py", "line": 1}]},
                        {"findings": [{"file": "x.py", "line": "1"}]}, {"version": "2.0", "runs": []})
        for data in bad_findings:
            with self.subTest(findings=data), self.assertRaises(review_bench.BenchError):
                review_bench.load_findings(data)

    def test_reject_every_malformed_field(self):
        row = {"id": "a", "file": "x.py", "lines": [1]}
        for data in ({"defects": [dict(row, file=None)]}, {"defects": [dict(row, case=7)]},
                     {"defects": [dict(row, case="")]}, {"defects": [dict(row, file="")]},
                     {"defects": [dict(row, id="")]}, {"defects": [dict(row, lines=[])]},
                     {"defects": [dict(row, language=3)]}, {"defects": ["x"]}, {"defects": None},
                     [{"repo": "o/n", "path": "x.py", "lines": [1]}], {"rows": [{"repo": 1, "commit": "c"}]},
                     {"defects": [dict(row, file="bad\nname.py")]}):
            with self.subTest(truth=data), self.assertRaises(review_bench.BenchError):
                review_bench.load_truth(data)
        manifest = [{"repo": "o/n", "commit": "c" * 40, "path": p, "lines": [1]} for p in ("a.py", "b.py")]
        self.assertEqual(len(review_bench.load_truth({"rows": manifest})), 2)
        for data in ({"findings": ["x"]}, {"version": "2.1.0", "runs": ["x"]},
                     {"version": "2.1.0", "runs": [{"results": None}]}):
            with self.subTest(findings=data), self.assertRaises(review_bench.BenchError):
                review_bench.load_findings(data)
        tool, rows = review_bench.load_findings({"tool": " ", "findings": [
            {"file": "x.py", "line": 2, "message": 3, "kind": ""}]}, "fallback")
        self.assertEqual((tool, rows[0]["message"], rows[0]["kind"]), ("fallback", "", "finding"))
        sarif = {"version": "2.1.0", "runs": [{"tool": "x", "properties": [], "results": [
            {"locations": [{"physicalLocation": {"artifactLocation": {"uri": "file:///tmp/a.py"}}}]}]}]}
        with self.assertRaises(review_bench.BenchError):
            review_bench.load_findings(sarif)


class ReviewFindings(unittest.TestCase):
    """Regressions found by an independent review of the first version."""

    def test_sarif_nulls_and_missing_regions_are_handled(self):
        def sarif(physical):
            return {"version": "2.1.0", "runs": [{"results": [{"locations": [{"physicalLocation": physical}]}]}]}

        for physical in ({"artifactLocation": {"uri": "lib/date.js"}, "region": None},
                         {"artifactLocation": None, "region": None}, None):
            tool, rows = review_bench.load_findings(sarif(physical), "fallback")
            report = review_bench.score(review_bench.load_truth(TRUTH), rows, tool=tool)
            self.assertEqual((report["findings"], report["matched"], report["precision"]), (1, 0, 0.0))
            self.assertIsNone(report["to_label"][0]["line"])
        for physical in ({"artifactLocation": None, "region": {"startLine": 3}},
                         {"artifactLocation": {"uri": "/abs/x.py"}, "region": None}):
            with self.subTest(physical=physical), self.assertRaises(review_bench.BenchError):
                review_bench.load_findings(sarif(physical))

    def test_sarif_uris_are_percent_decoded(self):
        truth = review_bench.load_truth({"defects": [{"id": "a", "file": "src/my file.py", "lines": [4]}]})
        sarif = {"version": "2.1.0", "runs": [{"results": [{"locations": [{"physicalLocation": {
            "artifactLocation": {"uri": "src/my%20file.py"}, "region": {"startLine": 4}}}]}]}]}
        report = review_bench.score(truth, review_bench.load_findings(sarif)[1])
        self.assertEqual(report["detected"], 1)

    def test_control_characters_never_reach_the_table(self):
        tool, _ = review_bench.load_findings({"tool": "x\n| fake | 100% |\x1b[31m", "findings": []}, "safe")
        self.assertEqual(tool, "safe")

    def test_a_wrong_cause_at_the_right_line_detects_nothing(self):
        defects = review_bench.load_truth(TRUTH)
        rows = review_bench.load_findings({"findings": [finding("pr-3", "lib/date.js", 99, message="wrong cause"),
                                                        finding("pr-1", "src/cart.ts", 10, message="right")]})[1]
        first = review_bench.score(defects, rows)
        self.assertEqual([m["defect"] for m in first["matches"]], ["d", "a"])
        vetoed = review_bench.score(defects, rows, labels={first["matches"][0]["key"]: "invalid"})
        self.assertEqual((vetoed["detected"], vetoed["labelled_invalid"], vetoed["precision"]), (1, 1, 0.5))
        self.assertEqual(vetoed["missed"], ["b", "c", "d"])

    def test_duplicates_count_against_adjudicated_precision(self):
        defects = review_bench.load_truth(TRUTH)
        rows = [finding("pr-3", "lib/date.js", 99, message=str(n)) for n in range(10)]
        report = review_bench.score(defects, review_bench.load_findings({"findings": rows})[1])
        self.assertEqual((report["duplicates"], report["precision"], report["precision_adjudicated"]), (9, 0.1, 0.1))


class Command(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir / "truth.json").write_text(json.dumps(TRUTH))
        (self.dir / "good.json").write_text(json.dumps({"tool": "good", "findings": [
            finding("pr-1", "src/cart.ts", 10), finding("pr-3", "lib/date.js", 99)]}))
        (self.dir / "noisy.json").write_text(json.dumps({"findings": [
            finding("pr-1", "src/cart.ts", 10)] + [finding("pr-1", "src/cart.ts", 50 + n, message=str(n))
                                                   for n in range(5)]}))

    def cli(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = web.code_main(["bench", *[str(a) for a in args]])
        self.assertEqual(code, status, out.getvalue() + err.getvalue())
        return out.getvalue() + err.getvalue()

    def test_leaderboard_ranks_by_f1_and_names_tools(self):
        table = self.cli(self.dir / "truth.json", self.dir / "noisy.json", self.dir / "good.json", "--markdown")
        lines = table.splitlines()
        self.assertTrue(lines[2].startswith("| good | 2/4 (50.0%)"))
        self.assertTrue(lines[3].startswith("| noisy | 1/4 (25.0%)"))
        data = json.loads(self.cli(self.dir / "truth.json", self.dir / "good.json", "--json"))
        self.assertEqual(data["reports"][0]["precision"], 1.0)
        self.assertIn("recall 2/4", self.cli(self.dir / "truth.json", self.dir / "good.json"))
        self.assertIn("bench", web_help())

    def test_labels_file_changes_adjudicated_precision(self):
        noisy = json.loads(self.cli(self.dir / "truth.json", self.dir / "noisy.json", "--json"))["reports"][0]
        self.assertEqual((noisy["unlabelled"], noisy["precision_adjudicated"]), (5, 1.0))
        keys = [row["key"] for row in noisy["to_label"]]
        (self.dir / "labels.json").write_text(json.dumps({"labels": {k: "invalid" for k in keys}}))
        labelled = json.loads(self.cli(self.dir / "truth.json", self.dir / "noisy.json", "--json",
                                       "--labels", self.dir / "labels.json"))["reports"][0]
        self.assertEqual((labelled["labelled_invalid"], labelled["precision_adjudicated"]), (5, round(1 / 6, 4)))
        (self.dir / "labels.json").write_text(json.dumps({"labels": {keys[0]: "maybe"}}))
        self.cli(self.dir / "truth.json", self.dir / "noisy.json", "--labels", self.dir / "labels.json", status=2)
        self.cli(self.dir / "truth.json", self.dir / "missing.json", status=2)

    def test_invalid_files_exit_with_a_static_message(self):
        (self.dir / "broken.json").write_text("{")
        text = self.cli(self.dir / "truth.json", self.dir / "broken.json", status=2)
        self.assertIn("Supply a truth file", text)
        self.assertNotIn("{", text.split("Supply", 1)[1])
        self.assertIn("tolerance", self.cli(self.dir / "truth.json", self.dir / "good.json",
                                            "--tolerance", "51", status=2))


def web_help():
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(io.StringIO()):
        try:
            web.code_main(["--help"])
        except SystemExit:
            pass
    return out.getvalue()


if __name__ == "__main__":
    unittest.main()
