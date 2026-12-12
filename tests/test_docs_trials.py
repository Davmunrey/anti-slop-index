# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the comparison tables from the anonymous documentation reviews."""
import json
from pathlib import Path
import unittest

TRIALS = Path(__file__).resolve().parents[1] / "evals" / "results" / "2026-12-12-docs-review"


class DocsTrials(unittest.TestCase):
    def test_outcomes_match_the_graded_replies(self):
        for trial, count, expected in [(1, 4, [48, 47]), (2, 6, [66, 72])]:
            data = json.loads((TRIALS / f"trial-{trial}.json").read_text(encoding="utf-8"))
            rows = json.loads((TRIALS / f"outcomes-{trial}.json").read_text(encoding="utf-8"))
            keys = {(p["id"], n) for p in data["prompts"] for n in range(1, 4)}
            self.assertEqual(len(keys), 3 * count)
            self.assertEqual(len(rows), len(keys))
            self.assertEqual({(r["case"], r["run"]) for r in rows}, keys)
            self.assertEqual(len(data["replies"]), 2 * len(keys))
            self.assertEqual({r["blind_id"] for r in data["replies"]}, set(range(1, 6 * count + 1)))
            replies = {(r["case"], r["run"], r["arm"]): r for r in data["replies"]}
            for arm, total in zip(("baseline", "candidate"), expected):
                for row in rows:
                    reply = replies[row["case"], row["run"], arm]
                    self.assertEqual(reply["word_count"], len(reply["text"].split()))
                    self.assertEqual(row[arm]["checks"], reply["checks"])
                    self.assertEqual(len(reply["checks"]), 4)
                    if not all(reply["checks"].values()):
                        self.assertTrue(reply["review"].strip())
                self.assertEqual(sum(sum(row[arm]["checks"].values()) for row in rows), total)
