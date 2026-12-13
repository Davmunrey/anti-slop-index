# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Answer questions from a team's exported decisions without treating them as finding labels."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scorer import console_reports, console_store
from scripts import review_questions as questions

ROOT = Path(__file__).resolve().parents[1]
REPO = "example/checkout"
DAY = 1796601600
NOW = DAY + 120


class ReviewQuestions(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "analytics.json"
        sample = json.loads((ROOT / "examples/console/shipping.json").read_text(encoding="utf-8"))
        self.single = console_reports.summarize(sample["left"])
        self.pair = console_reports.summarize(sample)
        self.rows = []
        self.data = dict(firstDayUTC=DAY, lastDayUTC=DAY, reviews=self.rows, team="private")

    def add(self, decision, head=None, report=None, when=NOW):
        report = deepcopy(self.single if report is None else report)
        if head:
            report["sides"][0]["head"] = head * 40
        row = dict(id=len(self.rows)+1, label="private", repo=REPO, created=when, report=report,
                   decision=decision, decided=None if decision == "open" else when+1)
        self.rows.append(row)
        return row

    def cli(self, *args, expected=0, save=True):
        if save:
            self.path.write_text(json.dumps(self.data), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = questions.main([str(self.path), "--repo", REPO, *args])
        self.assertEqual(code, expected, err.getvalue())
        self.assertEqual(bool(err.getvalue()), expected != 0)
        self.assertEqual(bool(out.getvalue()), expected == 0)
        for hidden in ("private", "shipping.ts", "anti-slop.contracts.json"):
            self.assertNotIn(hidden, out.getvalue() + err.getvalue())
        return out.getvalue()

    def test_decisions_from_real_store_update_answers_on_reexport(self):
        with patch.object(console_store.time, "time", return_value=NOW):
            store = console_store.Store(self.path.parent / "team.db")
            owner = store.create_team("private")
            item = store.request(owner, "import", dict(repo=REPO, label="private", report=self.pair))
            store.request(owner, "decision", dict(item, decision="prefer_b"))
            self.data["reviews"] = store.request(owner, "state", {})["reviews"]
            before = deepcopy(self.data)
            text = self.cli("--rule", "LOGIC001")
            self.assertIn("alternative · review 1 · d8aafa025456", text)
            self.assertIn("Insufficient history", text)
            self.assertNotIn("68977b914508", text)
            self.assertEqual(before, self.data)
            store.request(owner, "decision", dict(item, decision="prefer_a"))
            self.data["reviews"] = store.request(owner, "state", {})["reviews"]
            self.assertIn("preferred · review 1 · d8aafa025456", self.cli("--rule", "LOGIC001"))
            store.request(owner, "decision", dict(item, decision="open"))
            self.data["reviews"] = store.request(owner, "state", {})["reviews"]
            self.assertIn("LOGIC001 on 0 distinct revisions", self.cli("--rule", "LOGIC001"))

    def test_target_filters_later_and_same_commit_decisions(self):
        self.add("changes", "a")
        self.add("changes", "b")
        self.add("accepted", "c")
        self.add("dismissed", "d", when=NOW+9)
        self.add("dismissed", "e")["repo"] = "private/project"
        current = self.add("open", "c", when=NOW+10)
        current["report"]["limited"] = True
        self.add("accepted", "f", when=NOW+20)
        result = json.loads(self.cli("--review", "6", "--json"))
        self.assertTrue(result["partial"])
        self.assertEqual(result["excluded"], dict(pages=0, open=1, not_earlier=2))
        item, = result["results"]
        self.assertEqual(item["outcomes"]["changes"], 2)
        self.assertEqual(item["revisions"], 2)
        self.assertIn("Check this rule early", item["guidance"])
        self.assertEqual(item["evidence"], [dict(decision="changes", review=2, head="b"*12)])
        self.assertIn("coverage gaps", self.cli("--review", "6"))

    def test_conflicting_decisions_and_repeated_rules_count_one_head(self):
        self.add("accepted", "a")
        self.add("dismissed", "a")
        self.add("changes", "b")
        self.add("changes", "b")
        self.add("accepted", "c")
        self.add("changes", "b", when=NOW-1)
        self.data["reviews"].reverse()
        result = json.loads(self.cli("--json"))
        item, = result["results"]
        self.assertEqual(item["rule"], "LOGIC001")
        self.assertEqual(item["revisions"], 3)
        self.assertEqual(item["outcomes"], dict(accepted=1, preferred=0, alternative=0,
                                                changes=1, dismissed=0, mixed=1))
        self.assertIn("Decisions vary", item["guidance"])
        self.assertEqual([e["review"] for e in item["evidence"]], [5, 4, 1, 2])

    def test_incomplete_ambiguous_and_paginated_reports_are_separate(self):
        self.add("accepted", report=self.pair)
        self.add("dismissed", report=self.pair)
        self.add("changes", "a")["report"]["page"] = dict(number=1, count=2)
        self.add("changes", "b")["report"]["sides"][0]["status"] = "incomplete"
        self.add("accepted", "c")["report"]["limited"] = True
        self.add("accepted", "d")["report"]["sides"][0]["unscanned"] = 2
        self.data["replays"] = [dict(repo=REPO, decision="accepted")]
        result = json.loads(self.cli("--json"))
        self.assertEqual(result["excluded"], dict(pages=1, ambiguous=2, incomplete=3))
        self.assertEqual(result["results"], [])
        self.assertIn("No rules matched", self.cli())
        self.cli("--review", "3", expected=2)

    def test_distinct_rules_and_bounded_rankings(self):
        report = deepcopy(self.single)
        side = report["sides"][0]
        side.pop("base_examples")
        side["files"][0]["findings"] = [dict(rule=f"F{i}", line=i) for i in range(1, 13)] * 2
        for head in ("a", "b"):
            self.add("dismissed", head, report)
        result = json.loads(self.cli("--json"))
        self.assertEqual(result["rule_count"], 12)
        self.assertEqual(len(result["results"]), 10)
        self.assertTrue(all(item["outcomes"]["dismissed"] == 2 for item in result["results"]))
        self.assertIn("same outcome recurred", self.cli("--rule", "F9"))
        self.assertIn("Insufficient history", self.cli("--rule", "F99"))

    def test_refuse_bad_records_without_echoing_input(self):
        row = self.add("accepted")
        self.cli("--rule", "private\n# Inject", expected=2)
        self.cli("--review", "0", expected=2)
        row["decided"] = NOW-1
        self.cli(expected=2)
        row["decision"] = "prefer_a"
        self.cli(expected=2)
        row["decision"] = "open"
        row["report"]["sides"][0]["files"][0]["findings"][0]["rule"] = "private\n"
        self.cli(expected=2)
        self.path.write_text('{"reviews":[],"reviews":[]}', encoding="utf-8")
        self.cli(expected=2, save=False)
        self.path.unlink()
        self.path.mkdir()
        self.cli(expected=2, save=False)
