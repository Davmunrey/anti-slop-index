# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the review of Qodo's pull requests without a network or a model."""
import json
import runpy
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from unittest import mock

from scorer import review_bench

ROOT = Path(__file__).resolve().parent.parent
RUN = runpy.run_path(str(ROOT / "evals/results/2026-12-24-qodo/review.py"))
PATCH = "@@ -1,2 +1,2 @@\n def total(items):\n-    return sum(items)\n+    return sum(items) / 0\n"


def github(row, head=None, files=None):
    def get(path):
        if "/files" in path:
            return files or [{"filename": "a.py", "status": "modified", "patch": PATCH}]
        return {"head": {"sha": head or row["head"]}, "changed_files": 1}
    return get


def answer(*_args, **_kwargs):
    return json.dumps({"findings": [{"id": 1, "line": 2, "severity": "bug", "evidence": "return sum(items) / 0",
                                     "claim": "Every call divides by zero.", "test": "Call total([1])."}]})


def failure(*_args, **_kwargs):
    raise ValueError("The server failed.")


class Review(unittest.TestCase):
    def setUp(self):
        self.row = RUN["cases"]()[0]

    def test_the_workflow_covers_every_pinned_pull_request(self):
        rows = RUN["cases"]()
        self.assertEqual(len({row["case"] for row in rows}), 100)
        workflow = (ROOT / ".github/workflows/qodo-bench.yml").read_text(encoding="utf-8")
        numbers = workflow.split("case: [", 1)[1].split("]", 1)[0]
        self.assertEqual([int(n) for n in numbers.split(",")], list(range(1, 101)))

    def test_a_review_records_what_it_found_and_what_it_read(self):
        report = RUN["review"](self.row, github(self.row), "qwen3:14b", request=answer)
        self.assertEqual([(f["file"], f["line"], f["votes"], f["open"]) for f in report["findings"]],
                         [("a.py", 2, 3, True)])
        self.assertEqual(report["sent"], {"a.py": [2]})

    def test_a_moved_pull_request_is_refused_before_the_model_runs(self):
        with self.assertRaisesRegex(ValueError, "moved"):
            RUN["review"](self.row, github(self.row, "0" * 40), "qwen3:14b", request=self.fail)
        with self.assertRaisesRegex(ValueError, "moved"):
            RUN["ready"](lambda repo: github(self.row))
        heads = {(row["repo"], row["number"]): row["head"] for row in RUN["cases"]()}
        self.assertEqual(RUN["ready"](lambda repo: lambda path: {
            "head": {"sha": heads[repo, int(path.split("/")[1])]}}), 100)

    def test_no_usable_answer_is_a_failed_job_until_the_last_attempt(self):
        with self.assertRaisesRegex(ValueError, "no result"):
            RUN["review"](self.row, github(self.row), "qwen3:14b", request=failure)
        report = RUN["review"](self.row, github(self.row), "qwen3:14b", request=failure, last=True)
        self.assertEqual((report["findings"], bool(report["error"])), ([], True))

    def test_hunks_left_out_by_the_time_budget_are_not_counted_as_sent(self):
        large = [{"filename": name, "status": "modified", "patch": PATCH + " " + "x" * 9000 + "\n"}
                 for name in ("a.py", "b.py", "c.py")]
        ticks = iter(range(0, 10 ** 6, 100))
        with mock.patch.object(RUN["pr_model"], "BATCH_BYTES", 10000):
            report = RUN["review"](self.row, github(self.row, files=large), "qwen3:14b", request=answer,
                                   budget=1000, clock=lambda: next(ticks))
        self.assertEqual((report["items"], report["late"], list(report["sent"])), (3, 1, ["a.py", "b.py"]))
        self.assertEqual(RUN["summary"]([report], [])["hunks_sent"], 2)

    def test_an_invalid_pin_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "pins.json").write_text(json.dumps({"heads": {"a/b#1": "main"}}), encoding="utf-8")
            with mock.patch.dict(RUN["cases"].__globals__, HERE=Path(folder)), self.assertRaises(ValueError):
                RUN["cases"]()

    def test_the_summary_tells_a_miss_from_a_line_never_sent(self):
        good = RUN["review"](self.row, github(self.row), "qwen3:14b", request=answer)
        bad = RUN["review"](self.row, github(self.row), "qwen3:14b", request=failure, last=True)
        case = self.row["case"]
        counts = RUN["summary"]([good], [{"case": case, "file": "a.py", "lines": [2, 3]},
                                         {"case": case, "file": "a.py", "lines": [5]},
                                         {"case": case, "file": "a.py", "lines": [9]},
                                         {"case": case, "file": "b.py", "lines": [2]}])
        self.assertEqual((counts["defects"], counts["defects_on_sent_lines"], counts["defects_within_three_lines"],
                          counts["without_an_answer"]), (4, 1, 2, []))
        self.assertEqual(RUN["summary"]([bad], [])["without_an_answer"], [case])
        self.assertEqual(bad["findings"], [])

    def test_reads_only_the_named_repository_with_a_size_limit(self):
        calls = []

        def opener(call, timeout):
            calls.append((call.full_url, call.get_header("Authorization")))
            return BytesIO(b'{"ok": 1}')
        self.assertEqual(RUN["reader"]("a/b", "t", opener)("pulls/1"), {"ok": 1})
        RUN["reader"]("a/b", "", opener)("pulls/1")
        url = "https://api.github.com/repos/a/b/pulls/1"
        self.assertEqual(calls, [(url, "Bearer t"), (url, None)])
        with mock.patch.dict(RUN["reader"].__globals__, MAX_REPLY=3), self.assertRaises(ValueError):
            RUN["reader"]("a/b", "", opener)("pulls/1")


    def test_a_transient_failure_is_retried_and_a_refusal_is_not(self):
        def failing(code, times):
            calls = []

            def opener(call, timeout):
                calls.append(1)
                if len(calls) <= times:
                    raise urllib.error.HTTPError(call.full_url, code, "No", None, None)
                return BytesIO(b"{}")
            return calls, opener
        for code, times, expected in ((502, 2, 3), (429, 1, 2)):
            calls, opener = failing(code, times)
            self.assertEqual(RUN["reader"]("a/b", "", opener, lambda seconds: None)("pulls/1"), {})
            self.assertEqual(len(calls), expected)
        for code, expected in ((404, 1), (503, 3)):
            calls, opener = failing(code, 9)
            with self.assertRaises(urllib.error.HTTPError):
                RUN["reader"]("a/b", "", opener, lambda seconds: None)("pulls/1")
            self.assertEqual(len(calls), expected)


class Commands(unittest.TestCase):
    def run_main(self, *args, **kwargs):
        with redirect_stdout(StringIO()) as shown:
            self.assertEqual(RUN["main"]([str(a) for a in args], **kwargs), 0)
        return shown.getvalue()

    def test_from_reviews_to_a_score_without_the_quoted_code(self):
        rows = RUN["cases"]()
        with tempfile.TemporaryDirectory() as name:
            folder, paths = Path(name), []
            for number, row in enumerate(rows, 1):
                paths.append(folder / f"review-{number}.json")
                self.run_main("review", number, paths[-1], "--last", get=github(row),
                              request=answer if number == 1 else failure)
            whole = folder / "all.json"
            self.assertEqual(json.loads(self.run_main("merge", whole, *reversed(paths)))["pull_requests"], 100)
            self.assertNotIn("return sum", whole.read_text(encoding="utf-8"))
            for flags in ((), ("--open",)):
                self.run_main("findings", whole, folder / "out.json", *flags)
                text = (folder / "out.json").read_text(encoding="utf-8")
                self.assertNotIn("return sum", text)
                self.assertEqual(len(review_bench.load_findings(json.loads(text))[1]), 1)
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                RUN["merge"](paths[1:])
            with self.assertRaisesRegex(ValueError, "twice"):
                RUN["merge"](paths + paths[:1])

    def test_ready_reads_every_pull_request(self):
        rows = {row["number"]: row for row in RUN["cases"]()}
        with mock.patch.dict(RUN["main"].__globals__, cases=lambda: [rows[1]]):
            self.assertIn("1 pull requests", self.run_main("ready", get=github(rows[1])))

    def test_refuses_a_position_outside_the_list(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            RUN["main"](["review", "101", "out.json"])


if __name__ == "__main__":
    unittest.main()
