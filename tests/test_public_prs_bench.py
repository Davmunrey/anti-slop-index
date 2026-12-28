# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
            silent = json.loads(paths[0].read_text())
            paths[0].write_text(json.dumps(dict(silent, error="The model did not answer.")))
            self.assertEqual("The model did not answer.", run.merge(paths)[0]["error"])
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                run.merge(paths[1:])
            with self.assertRaisesRegex(ValueError, "twice"):
                run.merge(paths + paths[:1])

    def test_a_head_that_moves_during_the_review_is_refused(self):
        row = run.cases()[0]
        with mock.patch.object(run.pr_model, "scan", return_value={"sha": "0" * 40}), \
                self.assertRaisesRegex(ValueError, "moved"):
            run.review(row, github(row), "qwen3:14b")

    def test_an_edited_list_with_a_bad_row_is_refused(self):
        good = run.cases()[0]
        for bad in ({"case": "no-owner#1", "head": good["head"]}, {"case": good["case"], "head": "main"}):
            with tempfile.TemporaryDirectory() as folder:
                (Path(folder) / "cases.json").write_text(json.dumps({"pull_requests": [bad]}))
                with mock.patch.object(run, "HERE", Path(folder)), self.assertRaisesRegex(ValueError, "invalid row"):
                    run.cases()

    def test_the_reader_sends_the_token_only_when_there_is_one_and_limits_the_reply(self):
        calls = []

        def opener(call, timeout):
            calls.append((call.full_url, call.get_header("Authorization")))
            return io.BytesIO(b'{"ok": 1}')

        self.assertEqual({"ok": 1}, run.reader("a/b", "secret", opener)("pulls/1"))
        run.reader("a/b", "", opener)("pulls/1")
        url = "https://api.github.com/repos/a/b/pulls/1"
        self.assertEqual([(url, "Bearer secret"), (url, None)], calls)
        with mock.patch.object(run, "MAX_REPLY", 3), self.assertRaisesRegex(ValueError, "larger"):
            run.reader("a/b", "", opener)("pulls/1")

    def test_the_commands_review_merge_and_export(self):
        rows = run.cases()
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as printed:
            one, joined, out = (str(Path(folder) / name) for name in ("1.json", "all.json", "candidates.json"))
            with mock.patch.object(run, "reader", return_value=github(rows[0])), \
                    mock.patch.object(run.pr_model.ai_transport, "request", side_effect=answer):
                self.assertEqual(0, run.main(["review", "1", one]))
            self.assertIn("1 findings, 1 hunks sent, 0 left out, 0 of 3 requests failed", printed.getvalue())
            report = json.loads(Path(one).read_text())
            folded = dict(report["findings"][0], open=False)
            others = []
            for n, row in enumerate(rows[1:], 2):
                others.append(str(Path(folder) / f"{n}.json"))
                Path(others[-1]).write_text(json.dumps({"case": row["case"], "error": None, "findings": [folded]}))
            run.main(["merge", joined, one, *others])
            run.main(["candidates", joined, out])
            self.assertEqual(50, sum(len(v["anti-slop"]) for v in json.loads(Path(out).read_text()).values()))
            run.main(["candidates", joined, out, "--open"])
            self.assertEqual(1, sum(len(v["anti-slop"]) for v in json.loads(Path(out).read_text()).values()))

    def test_a_position_outside_the_list_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            run.main(["review", "51", "unused.json"])


if __name__ == "__main__":
    unittest.main()
