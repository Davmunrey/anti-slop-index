# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review one aligned page from one or two local proposals."""
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import test_compare_pair as fixture
from test_compare_pair import BASE, LEFT, RIGHT

from scorer import console_reports, verify, verify_compare


class ComparePages(unittest.TestCase):
    def setUp(self):
        self.repo = fixture.ComparePair()
        self.repo.setUp()

    def cli(self, page, code=2, *, base=BASE, head=LEFT, against=None, plain=False):
        args = ["--base", base, "--head", head]
        if against is not None:
            args.extend(["--against", against])
        if page is not None:
            args.extend(["--page", str(page)])
        with patch.object(verify_compare, "_commit", side_effect=self.repo.resolve), \
                patch.object(verify_compare, "_tree", side_effect=self.repo.trees.__getitem__), \
                patch.object(verify_compare, "_git", side_effect=self.repo.git), redirect_stdout(io.StringIO()) as output:
            result = verify_compare.main(args if plain else args + ["--json"])
        text = output.getvalue()
        self.assertEqual(result, code, text[:400])
        if plain:
            return text
        report = json.loads(text)
        if "error" not in report:
            summary = console_reports.summarize(report)
            self.assertEqual(summary, console_reports.summarize(console_reports.for_upload(report)))
            if page is None:
                self.assertNotIn("page", summary)
            else:
                self.assertEqual(summary["page"], report["page"])
                self.assertIsNot(summary["page"], report["page"])
        return report

    def test_tail_reveals_error_without_claiming_completeness(self):
        for i in range(512):
            self.repo.put(LEFT, f"item{i:03}.json")
        self.repo.put(LEFT, "tail.json", "{")
        original = self.cli(None)
        self.assertNotIn("page", original)
        self.assertEqual(original["finding_count"], 0)
        self.repo.reads.clear()
        tail = self.cli(2)
        self.assertEqual(tail["page"], {"number": 2, "count": 2, "size": 1, "total": 513})
        self.assertEqual((tail["status"], tail["unscanned"], tail["finding_count"]), ("incomplete", 512, 1))
        self.assertEqual(tail["files"][0]["findings"][0]["rule"], "json-invalid-syntax")
        self.assertEqual(len(self.repo.reads), 1)
        self.assertIn("Page 2 of 2", self.cli(2, plain=True))

    @patch.object(verify_compare, "MAX_FILES", 2)
    def test_aligned_union_without_duplicates_or_guessed_absences(self):
        for name in ("gone.json", "mixed.json"):
            self.repo.put(BASE, name)
        self.repo.put(LEFT, "a.json")
        self.repo.put(RIGHT, "b.json")
        self.repo.put(RIGHT, "mixed.json", "1")
        self.repo.put(LEFT, "z.json", "{")
        self.repo.put(RIGHT, "z.json", "[]")
        first, second, last = (self.cli(i, against=RIGHT) for i in (1, 2, 3))
        self.assertEqual(first["paths"]["unknown"], ["a.json", "b.json"])
        self.assertEqual(second["paths"]["shared_different"], ["mixed.json", "z.json"])
        self.assertEqual((second["left"]["finding_count"], second["right"]["finding_count"]), (1, 0))
        self.assertEqual(last["paths"]["shared_same"], ["gone.json"])
        self.assertEqual(last["page"], {"number": 3, "count": 3, "size": 1, "total": 5})
        for side, unique in (("left", "a.json"), ("right", "b.json")):
            seen = [item["file"] for p in (first, second, last) for item in p[side]["files"]]
            self.assertEqual(seen, [unique, "mixed.json", "z.json", "gone.json"])
            self.assertEqual([p[side]["unscanned"] for p in (first, second, last)], [3, 2, 3])
        self.assertIn("Partial review", self.cli(3, against=RIGHT, plain=True))

    @patch.object(verify_compare, "MAX_FILES", 1)
    def test_no_paths_on_one_side_and_same_head(self):
        self.repo.put(LEFT, "a.json")
        self.repo.put(RIGHT, "b.json")
        last = self.cli(2, against=RIGHT)
        self.assertEqual((last["left"]["files"], last["left"]["unscanned"]), ([], 1))
        self.assertEqual((last["left"]["status"], last["right"]["status"]), ("incomplete", "passed"))
        self.assertEqual(last["paths"]["unknown"], ["b.json"])
        self.assertTrue(self.cli(1, 0, against=LEFT)["identical_heads"])
        self.assertIn("Page 1 of 1", self.cli(1, 0, head=BASE, plain=True))
        self.assertEqual(self.cli(1, 0, head=BASE)["page"]["total"], 0)

    @patch.object(verify_compare, "MAX_FILES", 2)
    def test_console_rejects_pages_that_disagree_with_both_revisions(self):
        for name in ("a.json", "b.json", "c.json"):
            self.repo.put(LEFT, name)
        self.repo.put(RIGHT, "c.json")
        tail = self.cli(2, against=RIGHT)
        self.assertEqual(tail["page"], dict(number=2, count=2, size=1, total=3))

        def reject(report):
            with self.assertRaisesRegex(ValueError, "Invalid or inconsistent"):
                console_reports.for_upload(report)

        for change in (dict(number=0), dict(number=3), dict(count=1), dict(size=2), dict(total=4, size=2),
                       dict(extra="private"), dict(size=True), dict(count=2.0), dict(total=300001)):
            reject(dict(tail, page=dict(tail["page"], **change)))
        for page in (None, [], {}, {"number": 2}):
            reject(dict(tail, page=page))
        for skipped in (1, 3):
            reject(dict(tail, left=dict(tail["left"], unscanned=skipped)))
        for key in ("left", "right"):
            reject(dict(tail, **{key: dict(tail[key], page=tail["page"])}))
        reject(dict(tail["right"], page=tail["page"]))  # This side alone has no skipped paths.
        same = self.cli(2, against=LEFT)
        side = dict(same["left"], unscanned=1)
        reject(dict(same, left=side, right=side))  # Count omitted paths on an identical revision once.

    @patch.object(verify_compare, "MAX_FILES", 2)
    @patch.object(verify, "check_python", return_value=[])
    def test_related_sources_precede_data(self, check):
        self.repo.put(LEFT, "charge.py", "from price import total\namount = total(50, 2)\n")
        self.repo.put(LEFT, "item.json")
        self.repo.put(LEFT, "price.py", "def total(n, *, d): return n - d\n")
        first = self.cli(1)
        self.assertEqual([f["file"] for f in first["files"]], ["charge.py", "price.py"])
        self.assertEqual([issue["rule"] for f in first["files"] for issue in f["findings"]], ["PY-CALL001"])

    def test_reject_stale_or_invalid_requests(self):
        for page in ("", "0", "-1", "1.5", "2", "9" * 100):
            self.assertIn("error", self.cli(page))
        for field in ("base", "head", "against"):
            self.assertIn("error", self.cli(1, **{field: "alias"}))
        alias = "4" * 40
        self.repo.refs[alias] = LEFT
        self.assertIn("40-character", self.cli(1, head=alias, plain=True))
        self.assertFalse(self.repo.reads)

    def test_selection_cannot_be_reused_on_another_head(self):
        plan = verify_compare._Page(BASE, (LEFT,), {}, ())
        with self.assertRaises(ValueError):
            verify_compare.compare(BASE, RIGHT, selection=plan)
