# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the Qodo conversion without a network or the dataset."""
import json
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

from scorer import review_bench

FOLDER = Path(__file__).resolve().parent.parent / "evals/results/2026-12-24-qodo"
CONVERT = runpy.run_path(str(FOLDER / "convert.py"))
with mock.patch.object(sys, "path", [str(FOLDER), *sys.path]):
    CHECK = runpy.run_path(str(FOLDER / "check.py"))
sys.modules.pop("convert", None)
convert, misfit = CONVERT["convert"], CHECK["misfit"]


def issue(path="a.py", start=3, end=4, rule="", code="total = price"):
    return {"title": "a title", "description": "a description", "problematic_code_snippet": code,
            "file_path": path, "start_line": start, "end_line": end, "rule_name": rule}


def line(*issues, url="https://github.com/example/shop/pull/7"):
    return json.dumps({"repo": "shop", "pr_url_to_review": url, "issues": issues, "num_of_issues": len(issues)})


class Convert(unittest.TestCase):
    def test_keeps_only_the_location(self):
        self.assertEqual(convert(line(issue()))[0], [
            {"id": "example/shop#7:1", "case": "example/shop#7", "file": "a.py", "lines": [3, 4]}])

    def test_splits_bugs_from_rules(self):
        text = line(issue(), issue(rule="Use yarn"))
        for kind, ending in (("bugs", "1"), ("rules", "2")):
            self.assertEqual([d["id"][-1] for d in convert(text, kind)[0]], [ending])

    def test_counts_labels_it_cannot_place(self):
        text = line(issue(path=""), issue(path="../x"), issue(start=None), issue(start=9), issue(end=5000), issue())
        defects, counts = convert(text, excluded={"example/shop#7:6": "moved"})
        self.assertEqual(defects, [])
        self.assertEqual(counts["skipped"],
                         {"moved": 1, "no file": 1, "no line range": 2, "range too long": 1, "unsafe path": 1})

    def test_refuses_an_unknown_shape(self):
        for text in (line(url="https://example.com/x"), line(issue()) + "\n" + line(issue()), '{"issues": []}'):
            with self.assertRaises(ValueError):
                convert(text)

    def test_refuses_another_dataset(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stderr(StringIO()) as shown:
            source, target = Path(folder, "in.jsonl"), Path(folder, "out.json")
            source.write_text(line(issue()), encoding="utf-8")
            self.assertEqual(CONVERT["main"]([str(source), str(target)]), 2)
            self.assertFalse(target.exists())
        self.assertIn("not the file", shown.getvalue())


class Misfit(unittest.TestCase):
    SOURCE = "\n".join(["# one", "# two", "total = price", "return total"] + ["# more"] * 20)

    def test_accepts_code_at_or_near_the_label(self):
        self.assertIsNone(misfit(self.SOURCE, issue()))
        self.assertIsNone(misfit(self.SOURCE, issue(start=6, end=6)))
        self.assertIsNone(misfit(self.SOURCE, issue(code="+  total  =  price")))

    def test_reports_each_reason(self):
        self.assertIn("not in the pull request", misfit(None, issue()))
        self.assertIn("past the end", misfit(self.SOURCE, issue(end=99)))
        self.assertIn("not at the labelled", misfit(self.SOURCE, issue(start=7, end=7)))


class Published(unittest.TestCase):
    def test_the_bench_scores_both_files(self):
        pins = json.loads((FOLDER / "pins.json").read_text(encoding="utf-8"))
        for name, total in (("truth.json", 508), ("truth-bugs.json", 273)):
            truth = json.loads((FOLDER / name).read_text(encoding="utf-8"))
            defects = review_bench.load_truth(truth)
            self.assertEqual(len(defects), total)
            self.assertEqual({d["case"] for d in defects}, set(pins["heads"]))
            self.assertFalse({d["id"] for d in defects} & set(pins["excluded"]))
            self.assertEqual(truth["source"]["sha256"], pins["sha256"])
            self.assertTrue(all(set(d) == {"id", "case", "file", "lines"} for d in truth["defects"]))
            with tempfile.TemporaryDirectory() as folder, redirect_stdout(StringIO()) as shown:
                findings = Path(folder, "found.json")
                findings.write_text(json.dumps({"tool": "exact", "findings": [
                    {"case": d["case"], "file": d["file"], "line": d["lines"][0], "end_line": d["lines"][-1]}
                    for d in defects]}), encoding="utf-8")
                self.assertEqual(review_bench.main([str(FOLDER / name), str(findings), "--json"]), 0)
            self.assertEqual(json.loads(shown.getvalue())["reports"][0]["detected"], total)


if __name__ == "__main__":
    unittest.main()
