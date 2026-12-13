# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Drive a local reproduction through the same export, upload and storage used by a team."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import itertools
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from scorer import console_push, console_reports, console_store, web

FEE = Path(__file__).resolve().parents[1] / "examples/maintenance/fee.json"


def replay(path, code=0):
    with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
        result = web.code_main(["cases", "--replay", str(path), "--json"])
    if result != code:
        raise AssertionError((result, err.getvalue()))
    return json.loads(out.getvalue())


class ReplayImport(unittest.TestCase):
    def test_all_status_pairs_round_trip_without_source(self):
        pair = json.loads(FEE.read_text())
        options = {"match": pair["corrected"], "mismatch": pair["original"],
                   "unknown": "export const fee = (n: number) => other(n);"}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "local-private.json"
            for left, right in itertools.product(options, repeat=2):
                with self.subTest(left=left, right=right):
                    path.write_text(json.dumps(dict(pair, original=options[left], corrected=options[right])))
                    code = 2 if "unknown" in (left, right) else int((left, right) != ("mismatch", "match"))
                    report = replay(path, code)
                    self.assertEqual(report["status"], ("matched", "mismatch", "incomplete")[code])
                    self.assertEqual((report["original"]["result"], report["corrected"]["result"]), (left, right))
                    safe = console_reports.for_upload(report)
                    self.assertEqual(console_reports.summarize(safe), report)
                    self.assertIsNot(safe["original"], report["original"])
                    for key in ("original", "corrected"):
                        if report[key]["result"] == "mismatch":
                            self.assertEqual(safe[key]["findings"], [dict(rule="LOGIC001", case=1, line=2)])
                    for marker in ("local-private", "fee.ts", "return n", "function", "args", "expected"):
                        self.assertNotIn(marker, json.dumps(safe))

    def test_reject_contradictory_outcomes_and_private_extra_fields(self):
        report = replay(FEE)
        def reject(data):
            with self.assertRaisesRegex(ValueError, "Invalid or inconsistent"):
                console_reports.for_upload(data)

        for field in ("version", "scope", "replay_id", "original", "corrected", "status"):
            reject({k: v for k, v in report.items() if k != field})
        for change in (dict(version=True), dict(version=2), dict(scope="private"), dict(status="mismatch"),
                       dict(replay_id="123"), dict(replay_id="a"*32), dict(base="a"*40), dict(example={})):
            reject(dict(report, **change))
        for change in (dict(findings=[]), dict(findings=[{}, {}]), dict(result="unknown"),
                       dict(examples_checked=True), dict(examples_checked=0), dict(status="passed"),
                       dict(source="private"), dict(result="passed")):
            reject(dict(report, original=dict(report["original"], **change)))
        for change in (dict(rule="other"), dict(case=2), dict(case=True), dict(line=0),
                       dict(line=65537), dict(line=2.0), dict(problem="private")):
            data = deepcopy(report)
            data["original"]["findings"][0].update(change)
            reject(data)

    def test_upload_and_team_decisions_use_the_export_id(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "review.db"
            store = console_store.Store(db)
            key = store.create_team("Example")
            def request(action, **data):
                return store.request(key, action, data, normalize_report=console_reports.summarize)

            report = replay(FEE)
            filename = Path(folder) / "result.json"
            filename.write_text(json.dumps(report))
            args = SimpleNamespace(file=str(filename), repo="examples", label="Local pair")
            upload = json.loads(console_push._body(args))
            self.assertEqual(upload["report"], report)
            first = request("import", **upload)
            for pick in ("prefer_a", "prefer_b"):
                with self.assertRaisesRegex(ValueError, "two different proposals"):
                    request("decision", decision=pick, **first)
            request("decision", decision="accepted", **first)
            store = console_store.Store(db, create=False)
            self.assertEqual(request("import", **dict(upload, label="Retry")), first)
            changed = deepcopy(report)
            changed["original"]["findings"][0]["line"] = 3
            with self.assertRaisesRegex(ValueError, "already in use"):
                request("import", **dict(upload, report=changed))
            row, = request("state")["reviews"]
            self.assertEqual((row["report"], row["decision"]), (report, "accepted"))
            fresh = request("import", **dict(upload, report=replay(FEE)))
            self.assertNotEqual(first, fresh)
            self.assertEqual(len(request("state")["reviews"]), 2)
            self.assertNotIn(b"fee.ts", db.read_bytes())
