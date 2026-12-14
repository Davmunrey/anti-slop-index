# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The reviewer scores page computes every number from published outputs and labels."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bench_page  # noqa: E402
import build_site  # noqa: E402

from scorer import review_bench  # noqa: E402

DATA = json.loads((ROOT / "evals" / "leaderboard.json").read_text(encoding="utf-8"))


class BenchPage(unittest.TestCase):
    def test_numbers_come_from_the_bench_with_each_entrys_labels(self):
        sets = bench_page.rows()
        self.assertEqual([item["id"] for item in sets], [item["id"] for item in DATA["sets"]])
        for item in sets:
            truth = review_bench.load_truth(json.loads((ROOT / item["truth"]).read_text()))
            for entry in item["entries"]:
                _, findings = review_bench.load_findings(json.loads((ROOT / entry["findings"]).read_text()))
                labels = json.loads((ROOT / entry["labels"]).read_text())["labels"]
                expected = review_bench.score(truth, findings, labels=labels)
                self.assertEqual(entry["report"]["detected"], expected["detected"])
                self.assertEqual(entry["report"]["findings"], expected["findings"])
            detected = [e["report"]["detected"] for e in item["entries"]]
            self.assertEqual(detected, sorted(detected, reverse=True))

    def test_page_shows_each_entry_with_its_run_and_escapes_text(self):
        page = bench_page.build(build_site.BASE_CSS, build_site.MARK)
        for entry in DATA["entries"]:
            self.assertIn(entry["run"], page)
        data = json.loads(json.dumps(DATA))
        data["entries"][0]["reviewer"] = "<script>alert(1)</script>"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "leaderboard.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with patch.object(bench_page, "DATA", path):
                page = bench_page.build(build_site.BASE_CSS, build_site.MARK)
        self.assertNotIn("<script>alert", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)

    def test_built_site_page_is_current(self):
        built = (ROOT / "docs" / "bench" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(built, bench_page.build(build_site.BASE_CSS, build_site.MARK, build_site.CREDIT))

    def test_bad_entries_are_refused(self):
        entry = DATA["entries"][0]
        cases = [
            dict(entry, findings="/etc/passwd"),
            dict(entry, findings="../outside.json"),
            dict(entry, cost=""),
            dict(entry, run="http://example.com/run"),
        ]
        for bad in cases:
            data = {"sets": DATA["sets"][:1], "entries": [dict(bad, set=DATA["sets"][0]["id"])]}
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                bench_page.rows(data)
        with self.assertRaisesRegex(ValueError, "no entries"):
            bench_page.rows({"sets": DATA["sets"][:1], "entries": []})

    def test_missing_labels_fall_back_and_percent_handles_no_findings(self):
        entry = dict(DATA["entries"][0])
        entry.pop("labels")
        entry.pop("strict")
        truth = review_bench.load_truth(json.loads((ROOT / DATA["sets"][0]["truth"]).read_text()))
        scored = bench_page.score(entry, truth)
        self.assertGreaterEqual(scored["report"]["detected"], scored["strict"]["detected"])
        self.assertEqual(bench_page._percent(None), "n/a")
        self.assertEqual(bench_page._interval(None), "")
        with tempfile.TemporaryDirectory() as folder:
            self.assertRaises(ValueError, bench_page._path, str(Path(folder) / "x.json"))


if __name__ == "__main__":
    unittest.main()
