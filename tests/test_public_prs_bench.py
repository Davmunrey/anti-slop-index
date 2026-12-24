# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "evals/results/2026-12-24-public-prs"
spec = importlib.util.spec_from_file_location("public_prs_run", FOLDER / "run.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)

PATCH = "@@ -1,2 +1,2 @@\n def total(items):\n-    return sum(items)\n+    return sum(items) / 0\n"


def github(row, head=None):
    def get(path):
        if "/files" in path:
            return [{"filename": "a.py", "status": "modified", "patch": PATCH}]
        return {"head": {"sha": head or row["head"]}, "changed_files": 1}
    return get


def answer(*_args, **_kwargs):
    return json.dumps({"findings": [{"id": 1, "line": 2, "severity": "bug", "evidence": "return sum(items) / 0",
                                     "claim": "Every call divides by zero.", "test": "Call total([1])."}]})


class PublicPullRequests(unittest.TestCase):
    def test_the_list_is_frozen_and_complete(self):
        rows = run.cases()
        self.assertEqual(50, len(rows))
        self.assertEqual(50, len({row["case"] for row in rows}))
        workflow = (ROOT / ".github/workflows/public-prs-bench.yml").read_text(encoding="utf-8")
        numbers = workflow.split("case: [", 1)[1].split("]", 1)[0].replace("\n", " ")
        self.assertEqual(list(range(1, 51)), [int(n) for n in numbers.split(",")])

    def test_a_review_keeps_the_grounded_finding_and_marks_it_open(self):
        row = run.cases()[0]
        report = run.review(row, github(row), "qwen3:14b", request=answer)
        self.assertIsNone(report["error"])
        self.assertEqual([("a.py", 2, 3, True)],
                         [(f["file"], f["line"], f["votes"], f["open"]) for f in report["findings"]])
        exported = run.candidates([report])
        self.assertEqual("Every call divides by zero.", exported[run.name(row["case"])]["anti-slop"][0]["text"])

    def test_a_moved_pull_request_is_refused(self):
        row = run.cases()[0]
        with self.assertRaisesRegex(ValueError, "moved"):
            run.review(row, github(row, "0" * 40), "qwen3:14b", request=answer)

    def test_a_partial_run_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for n, row in enumerate(run.cases()):
                paths.append(Path(folder) / f"{n}.json")
                paths[-1].write_text(json.dumps({"case": row["case"], "error": None, "findings": []}))
            self.assertEqual([row["case"] for row in run.cases()], [r["case"] for r in run.merge(paths)])
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                run.merge(paths[1:])
            with self.assertRaisesRegex(ValueError, "twice"):
                run.merge(paths + paths[:1])


if __name__ == "__main__":
    unittest.main()
