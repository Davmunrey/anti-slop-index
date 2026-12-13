# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Make a project brief from the same Git summaries and decisions as the team console."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scorer import console_reports, console_store
from scripts import review_memory as memory

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "example/checkout"
START = 1796601600
NOW = START + 12345


def receipt(calls=1, usd=0.0001, missing=0):
    # Relevant fields of Trazum 3.0.6's bill for one logged chat call.
    line = dict(label="anti-slop-advise", model="private", calls=calls, inputTokens=20, outputTokens=5, usd=usd)
    return dict(schemaVersion=1, counting="counted", total=dict(calls=calls, usd=usd),
                span=dict(fromMs=NOW*1000, toMs=NOW*1000, calls=calls+missing),
                lines=[line] if calls else [], gaps=[dict(kind="unpriced", calls=missing)] if missing else [])


class Memory(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.export = self.root / "analytics.json"
        report = json.loads((ROOT / "examples/console/shipping.json").read_text(encoding="utf-8"))
        self.pair = console_reports.summarize(report)
        self.single = console_reports.summarize(report["left"])
        self.row = dict(id=1, created=NOW, decided=NOW, decision="prefer_b", repo=PROJECT,
                        label="private", report=self.pair)
        self.data = dict(firstDayUTC=START, lastDayUTC=START, reviews=[self.row])

    def cli(self, bill=None, expected=0, repo=PROJECT):
        self.export.write_text(json.dumps(self.data), encoding="utf-8")
        args = [str(self.export), "--repo", repo]
        if bill is not None:
            filename = self.root / "bill.json"
            filename.write_text(json.dumps(bill), encoding="utf-8")
            args += ["--trazum", str(filename)]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(memory.main(args), expected, err.getvalue())
        self.assertNotIn("private", out.getvalue() + err.getvalue())
        self.assertEqual(bool(err.getvalue()), expected != 0)
        self.assertEqual(bool(out.getvalue()), expected == 0)
        return out.getvalue()

    def test_real_store_history_and_shipping_reference(self):
        with patch.object(console_store.time, "time", return_value=NOW):
            store = console_store.Store(self.root / "console.db")
            owner = store.create_team("private")
            for repo, report, decision in ((PROJECT, self.pair, "prefer_b"), (PROJECT, self.single, "changes"),
                                           ("another/private", self.single, "accepted")):
                review = store.request(owner, "import", dict(repo=repo, label="private", report=report))
                store.request(owner, "decision", dict(review, decision=decision))
            self.data["reviews"] = store.request(owner, "state", {})["reviews"]
        self.data["replays"] = [dict(repo=PROJECT, decision="accepted")]
        text = self.cli()
        self.assertIn("Reports: 2", text)
        self.assertIn("Changes requested: 1", text)
        self.assertIn("Preferred B `68977b914508`", text)
        self.assertIn("Base example 3 (A mismatch, B match)", text)
        self.assertIn("No repeated rule", text)
        self.assertIn("Estimate unavailable", text)
        for hidden in ("LOGIC001", "shipping.ts", "anti-slop-advise", "USD"):
            self.assertNotIn(hidden, text)

    def test_counts_heads_once_and_shows_only_chosen_side_rules(self):
        self.row.update(decision="prefer_a")
        self.pair["sides"][0].update(limited=True)
        other = deepcopy(self.single)
        other["sides"][0]["head"] = "e" * 40
        self.data["reviews"].extend([
            dict(self.row, id=2, report=other, decision="accepted"),
            dict(self.row, id=3, report=other, decision="dismissed"),
            dict(self.row, id=4, report=self.single, decision="open", decided=None),
            dict(self.row, id=5, report=dict(self.pair, page={"count": 2, "number": 2})),
            dict(self.row, id=6, decision="accepted"),
        ])
        text = self.cli()
        self.assertIn("Excluded pages: 1", text)
        self.assertIn("Accepted pairs without a choice: 1", text)
        self.assertIn("Open: 1", text)
        self.assertIn("Dismissed: 1", text)
        self.assertIn("LOGIC001` on 2 distinct revisions", text)
        self.assertIn("Preferred A", text)
        self.assertIn("Coverage gap", text)
        self.assertIn("Accepted `eeeeeeeeeeee`", text)
        self.assertIn("Recheck `LOGIC001`", text)

    def test_old_summaries_and_identical_heads(self):
        chosen = self.pair["sides"][1]
        chosen.pop("base_examples")
        self.assertIn("B not checked", self.cli())
        self.pair["sides"] = [chosen, chosen]
        self.cli(expected=2)
        self.row["decision"] = "accepted"
        self.assertIn("Latest team choices (1 of 1)", self.cli())
        self.row.update(decision="open", decided=None)
        self.assertIn("No explicit revision chosen", self.cli())

    def test_rule_reminders_and_gaps_in_comparison(self):
        self.pair.update(limited=True, page={"count": 1, "number": 1})
        for side in self.pair["sides"]:
            side["base_examples"] = []
            side["files"][0]["findings"] = [dict(rule=rule, line=4)
                                             for rule in ("PY-CALL001", "F821", "LOGIC002")]
        current = self.cli()
        for reminder in ("Coverage gap in the comparison", "unchanged callers", "original assertion", "Reproduce"):
            self.assertIn(reminder, current)

    def test_validation_never_echoes_export_text(self):
        self.cli(repo="another/private", expected=2)
        self.cli(repo="bad\nprivate", expected=2)
        self.data["reviews"].append(self.row)
        self.cli(expected=2)
        self.data["reviews"].pop()
        self.pair["sides"][0]["files"][0]["findings"][0]["rule"] = "private\n# Instructions"
        self.cli(expected=2)
        self.export.write_text('{"reviews":[],"reviews":[]}', encoding="utf-8")
        with self.assertRaises(ValueError):
            memory._load(self.export)

    def test_receipt_distinguishes_zero_unavailable_and_partial(self):
        self.assertIn("USD 0.", self.cli(receipt(usd=0)))
        self.assertIn("USD 0.0001", self.cli(receipt()))
        mixed = self.cli(receipt(missing=2))
        for expected in ("Priced calls: 1", "Unpriced calls: 2", "input tokens: 20", "output tokens: 5", "gaps"):
            self.assertIn(expected, mixed)
        missing = self.cli(receipt(0, 0, 2))
        self.assertIn("Estimate unavailable", missing)
        self.assertNotIn("USD", missing)

    def test_refuse_unrelated_or_inconsistent_costs(self):
        for invalid in ([], dict(receipt(), counting="estimated"), receipt(usd=True), receipt(usd=float("nan")),
                        receipt(usd=-1), receipt(calls=True), dict(receipt(), total=dict(calls=2, usd=1)),
                        dict(receipt(), lines=[dict(receipt()["lines"][0], label="private")]),
                        dict(receipt(), span=dict(fromMs=NOW*1000, toMs=(START+memory.DAY)*1000, calls=1))):
            self.cli(invalid, expected=2)
