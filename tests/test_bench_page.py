# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The reviewer scores page computes every number from published outputs and labels."""
import json
import re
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
                self.assertEqual(entry["report"]["precision"], expected["precision"])
                strict = json.loads((ROOT / entry["strict"]).read_text())["labels"]
                harsh = review_bench.score(truth, findings, labels=strict)
                self.assertEqual(entry["strict_report"]["detected"], harsh["detected"])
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

    def _with_data(self, data):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "leaderboard.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return patch.object(bench_page, "DATA", path)

    def test_landing_headline_is_the_marked_holdout_entry_whatever_else_is_added(self):
        page = build_site.build()
        expected = bench_page.headline()
        self.assertEqual(expected["set"], "holdout")
        self.assertIn(f'named the right cause for {expected["report"]["detected"]} ', page)
        data = json.loads(json.dumps(DATA))
        rival = next(e for e in data["entries"] if e.get("headline"))
        better = dict(rival, reviewer="Another reviewer", labels="", strict="")
        better.pop("headline")
        data["entries"].append(better)
        data["sets"].reverse()
        with self._with_data(data):
            self.assertEqual(bench_page.headline()["report"]["detected"], expected["report"]["detected"])
            self.assertEqual(build_site.build(), page)
        for broken in ([dict(e, headline=True) for e in data["entries"]],
                       [{k: v for k, v in e.items() if k != "headline"} for e in data["entries"]],
                       [dict(e, headline=e["set"] == "dev") for e in data["entries"]]):
            with self._with_data(dict(data, entries=broken)), self.assertRaisesRegex(ValueError, "headline"):
                bench_page.headline()

    def test_landing_shows_the_introduced_set_next_to_the_headline(self):
        page = build_site.build()
        top, new = bench_page.headline(), bench_page.introduced()
        self.assertEqual(new["set"], "introduced")
        self.assertEqual(new["reviewer"], top["reviewer"])
        self.assertIn(f'brought a bug in, a task that looks harder, it named the right cause for {new["report"]["detected"]} ',
                      page)
        data = json.loads(json.dumps(DATA))
        without = [e for e in data["entries"] if not (e["set"] == "introduced" and e["reviewer"] == top["reviewer"])]
        twice = data["entries"] + [e for e in data["entries"]
                                   if e["set"] == "introduced" and e["reviewer"] == top["reviewer"]]
        for entries in (without, twice):
            with self._with_data(dict(data, entries=entries)), self.assertRaisesRegex(ValueError, "introduced"):
                bench_page.introduced()

    def test_page_lists_only_our_reviews_and_invites_no_other_scores(self):
        for entry in DATA["entries"]:
            with self.subTest(reviewer=entry["reviewer"]):
                self.assertTrue(entry["reviewer"].startswith("Anti-Slop "))
        page = bench_page.build(build_site.BASE_CSS, build_site.MARK)
        self.assertIn("lists only our own reviews", page)
        self.assertNotIn("Add your reviewer", page)
        self.assertNotIn("/discussions", page.split('<section class="bench paper"')[1].split("</section>")[0])
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("lists only our own reviews", readme)
        self.assertNotIn("Add your reviewer", readme)

    def test_page_says_that_unlabelled_scores_do_not_compare_with_right_cause(self):
        page = bench_page.build(build_site.BASE_CSS, build_site.MARK)
        self.assertIn("Without <code>--labels</code>", page)
        self.assertNotIn("prints the same table", page)

    def test_tables_scroll_inside_their_region_and_rows_name_their_run(self):
        page = bench_page.build(build_site.BASE_CSS, build_site.MARK)
        self.assertEqual(page.count('<div class="table" role="region" tabindex="0"'), len(DATA["sets"]))
        self.assertIn(".bench .table{overflow-x:auto", page)
        self.assertIn(">Run 49216294228</a>", page)
        self.assertIn("<th>Run</th>", page)
        self.assertIn("<small>One of 177 requests", page)

    def test_each_row_names_its_reviewer_on_its_own(self):
        # Rows are sorted by score, so a name such as "Same review" could end up under another model.
        for entry in DATA["entries"]:
            with self.subTest(reviewer=entry["reviewer"]):
                self.assertFalse(entry["reviewer"].lower().startswith(("same", "the same", "this")))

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
        cases += [dict(entry, run=None), dict(entry, note=3)]
        for bad in cases:
            data = {"sets": DATA["sets"][:1], "entries": [dict(bad, set=DATA["sets"][0]["id"])]}
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                bench_page.rows(data)
        for name in (None, "", 3):
            with self.subTest(name=name), self.assertRaises(ValueError):
                bench_page._path(name)
        outside = dict(DATA["sets"][0], about="../../../../evil")
        with self.assertRaises(ValueError):
            bench_page.rows({"sets": [outside], "entries": [entry]})
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            labels = Path(folder) / "labels.json"
            labels.write_text(json.dumps({"labels": {"k": "maybe"}}), encoding="utf-8")
            name = str(labels.relative_to(ROOT))
            with self.assertRaisesRegex(ValueError, f"^{re.escape(repr(name))}: "):
                bench_page.rows({"sets": DATA["sets"][:1], "entries": [dict(entry, labels=name)]})
        with self.assertRaisesRegex(ValueError, "no entries"):
            bench_page.rows({"sets": DATA["sets"][:1], "entries": []})

    def test_errors_name_the_missing_file_and_the_unknown_set(self):
        first = DATA["sets"][0]
        entry = dict(DATA["entries"][0], set=first["id"])
        for key in ("findings", "labels", "strict"):
            missing = f"evals/results/missing-{key}.json"
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, f"^{re.escape(repr(missing))}: "):
                bench_page.rows({"sets": [first], "entries": [dict(entry, **{key: missing})]})
        # Valid JSON with the wrong shape is named too, for findings and for the truth file.
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            wrong = Path(folder) / "wrong.json"
            wrong.write_text(json.dumps({"unexpected": True}), encoding="utf-8")
            name = str(wrong.relative_to(ROOT))
            for options in ({"entries": [dict(entry, findings=name)], "sets": [first]},
                            {"entries": [entry], "sets": [dict(first, truth=name)]}):
                with self.subTest(options=options), self.assertRaisesRegex(ValueError, f"^{re.escape(repr(name))}: "):
                    bench_page.rows(options)
        typo = dict(entry, set="holdut")
        with self.assertRaisesRegex(ValueError, "does not exist: 'holdut'"):
            bench_page.rows({"sets": [first], "entries": [entry, typo]})
        # A set id that only matches as text must not drop the entry without a word.
        for loose in ({"set": 1}, {"set": None}, {}):
            entry_without = {k: v for k, v in entry.items() if k != "set"}
            with self.subTest(loose=loose), self.assertRaisesRegex(ValueError, "does not exist"):
                bench_page.rows({"sets": [dict(first, id=str(loose.get("set")))],
                                 "entries": [dict(entry_without, set=str(loose.get("set"))),
                                             dict(entry_without, **loose)]})
        for ids in ([first, dict(first)], [dict(first, id=1)], [dict(first, id="")]):
            with self.subTest(ids=[item.get("id") for item in ids]), self.assertRaisesRegex(ValueError, "own id"):
                bench_page.rows({"sets": ids, "entries": [entry]})

    def test_missing_labels_fall_back_and_percent_handles_no_findings(self):
        entry = dict(DATA["entries"][0])
        entry.pop("labels")
        entry.pop("strict")
        truth = review_bench.load_truth(json.loads((ROOT / DATA["sets"][0]["truth"]).read_text()))
        scored = bench_page.score(entry, truth)
        self.assertGreaterEqual(scored["report"]["detected"], scored["strict_report"]["detected"])
        self.assertEqual(bench_page._percent(None), "n/a")
        self.assertEqual(bench_page._interval(None), "")
        with tempfile.TemporaryDirectory() as folder:
            self.assertRaises(ValueError, bench_page._path, str(Path(folder) / "x.json"))


if __name__ == "__main__":
    unittest.main()
