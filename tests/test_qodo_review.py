# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the review of Qodo's pull requests without a network or a model."""
import http.client
import json
import os
import runpy
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from unittest import mock

from test_workflows import job, workflow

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


def clean(*_args, **_kwargs):
    return '{"findings": []}'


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

    def test_the_model_is_asked_as_the_product_asks_it(self):
        product = (ROOT / ".github/workflows/model-review.yml").read_text(encoding="utf-8")
        bench = (ROOT / ".github/workflows/qodo-bench.yml").read_text(encoding="utf-8")
        sent = []
        RUN["review"](self.row, github(self.row), "qwen3:14b", request=lambda url, data, *a: sent.append(
            json.loads(data)) or answer())
        self.assertEqual(len(sent), 3)
        for setting in ("MODEL_PROMPT: recall", "MODEL_SAMPLES: '3'", "MODEL_TEMPERATURE: '0.7'"):
            self.assertIn(setting, product)
        self.assertEqual({(call["model"], call["temperature"]) for call in sent}, {("qwen3:14b", 0.7)})
        self.assertTrue(all(RUN["advise"]._FINDINGS_RECALL in json.dumps(call, ensure_ascii=False)
                            or json.dumps(RUN["advise"]._FINDINGS_RECALL)[1:-1] in json.dumps(call) for call in sent))
        for shared in ("OLLAMA_CONTEXT_LENGTH=16384", "+ 70 * 60 ))", "OLLAMA_VERSION: v", "OLLAMA_SHA256: "):
            lines = [[row.strip().removeprefix("run: ") for row in text.splitlines() if shared in row]
                     for text in (product, bench)]
            self.assertEqual(len(lines[0]), 1)
            self.assertEqual(*lines)

    def test_the_workflow_can_repeat_one_review_but_not_all(self):
        bench = workflow("qodo-bench")
        self.assertIn('        run: test "$ATTEMPT" = 1\n', job(bench, "ready"))
        self.assertIn("ATTEMPT: ${{ github.run_attempt }}", job(bench, "ready"))
        self.assertIn('echo "MODEL_DIGEST=$(awk', job(bench, "review"))
        self.assertIn("needs: ready", job(bench, "review"))
        self.assertIn("fail-fast: false", job(bench, "review"))
        self.assertIn("timeout-minutes: 100", job(bench, "review"))
        self.assertNotIn("overwrite", job(bench, "review"))
        self.assertNotIn("run_attempt", job(bench, "review"))

    def test_the_report_scores_the_bugs_with_the_fixed_rules(self):
        bench = workflow("qodo-bench")
        report = " ".join(job(bench, "report").replace("\\\n", " ").split())
        self.assertIn("if: ${{ !cancelled() && inputs.show_run == '' }}", report)
        self.assertIn("set -euo pipefail", report)
        for command in ('review.py" merge "$RUNNER_TEMP/score/reviews.json" "$RUNNER_TEMP"/results/review-*.json',
                        'findings "$RUNNER_TEMP/score/reviews.json" "$RUNNER_TEMP/score/every.json" python3',
                        'findings "$RUNNER_TEMP/score/reviews.json" "$RUNNER_TEMP/score/open.json" --open',
                        '"$study/truth-bugs.json" "$RUNNER_TEMP/score/every.json" "$RUNNER_TEMP/score/open.json" --markdown'):
            self.assertIn(command, report)
        self.assertNotIn("--tolerance", report)
        self.assertIn("default: qwen3:14b", bench)
        self.assertEqual(bench.count("inputs.model || 'qwen3:14b'"), 2)

    def test_showing_a_finished_run_starts_no_review(self):
        bench = workflow("qodo-bench")
        self.assertIn("    if: inputs.show_run == ''\n", job(bench, "ready"))
        self.assertIn("    if: inputs.show_run != ''\n", job(bench, "show"))
        self.assertNotIn("review.py", job(bench, "show"))

    def test_merge_accepts_a_later_attempt_and_refuses_any_other_difference(self):
        run = {"GITHUB_SHA": "a", "GITHUB_RUN_ID": "1", "GITHUB_RUN_ATTEMPT": "1", "OLLAMA_VERSION": "v1",
               "MODEL_DIGEST": "d"}
        rows = [{"case": row["case"], "model": "m:1", "error": None, "run": run} for row in RUN["cases"]()]
        with tempfile.TemporaryDirectory() as folder:
            def merged(*changed):
                paths = []
                for n, report in enumerate([*changed, *rows[len(changed):]]):
                    paths.append(Path(folder, f"{n}.json"))
                    paths[-1].write_text(json.dumps(report), encoding="utf-8")
                return RUN["merge"](paths)
            self.assertEqual(len(merged(dict(rows[0], run=dict(run, GITHUB_RUN_ATTEMPT="2")))), 100)
            for name in run.keys() - {"GITHUB_RUN_ATTEMPT"}:
                with self.subTest(name), self.assertRaisesRegex(ValueError, "different setups"):
                    merged(dict(rows[0], run=dict(run, **{name: "other"})))
            with self.assertRaisesRegex(ValueError, "no model digest"):
                merged(*[dict(row, run=dict(run, MODEL_DIGEST="")) for row in rows])
            silent = [dict(row, error="No answer.") for row in rows]
            self.assertEqual(len(merged(*silent[:10])), 100)
            with self.assertRaisesRegex(ValueError, "The setup failed: 11"):
                merged(*silent[:11])

    def test_only_five_confident_findings_are_open(self):
        lines = [f"value_{n} = compute({n})" for n in range(1, 13)]
        patch = "@@ -0,0 +1,12 @@\n" + "".join(f"+{row}\n" for row in lines)
        files = [{"filename": f"{name}.py", "status": "added", "patch": patch} for name in ("a", "b")]

        def many(_url, data, *_args):
            items = json.loads(json.loads(data)["messages"][-1]["content"])["items"]
            return json.dumps({"findings": [
                {"id": item["id"], "line": n, "severity": "bug", "evidence": lines[n - 1], "claim": "Wrong.",
                 "test": "Call it."} for item in items for n in (1, 5, 9)]})
        report = RUN["review"](self.row, github(self.row, files=files), "qwen3:14b", request=many)
        self.assertEqual([f["open"] for f in report["findings"]], [True] * 5 + [False])
        self.assertEqual([len(RUN["findings"]([report], flag)["findings"]) for flag in (False, True)], [6, 5])

    def test_hunks_left_out_by_the_time_budget_are_not_counted_as_sent(self):
        large = [{"filename": name, "status": "modified", "patch": PATCH + " " + "x" * 9000 + "\n"}
                 for name in ("a.py", "b.py", "c.py")]
        ticks = iter(range(0, 10 ** 6, 100))
        with mock.patch.object(RUN["pr_model"], "BATCH_BYTES", 10000):
            report = RUN["review"](self.row, github(self.row, files=large), "qwen3:14b", request=answer,
                                   budget=1000, clock=lambda: next(ticks))
        self.assertEqual((report["items"], report["late"], list(report["sent"])), (3, 1, ["a.py", "b.py"]))
        report["run"] = {"GITHUB_RUN_ATTEMPT": "1"}
        self.assertEqual(RUN["summary"]([report], [])["hunks_sent"], 2)

    def test_an_invalid_pin_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "pins.json").write_text(json.dumps({"heads": {"a/b#1": "main"}}), encoding="utf-8")
            with mock.patch.dict(RUN["cases"].__globals__, HERE=Path(folder)), self.assertRaises(ValueError):
                RUN["cases"]()

    def test_the_summary_tells_a_miss_from_a_line_never_sent(self):
        good = RUN["review"](self.row, github(self.row), "qwen3:14b", request=answer)
        bad = RUN["review"](self.row, github(self.row), "qwen3:14b", request=failure)
        for report in (good, bad):
            report["run"] = {"GITHUB_RUN_ATTEMPT": "1"}
        bad["run"] = {"GITHUB_RUN_ATTEMPT": "2"}
        case = self.row["case"]
        counts = RUN["summary"]([good], [{"case": case, "file": "a.py", "lines": [2, 3]},
                                         {"case": case, "file": "a.py", "lines": [5]},
                                         {"case": case, "file": "a.py", "lines": [9]},
                                         {"case": case, "file": "b.py", "lines": [2]}])
        self.assertEqual((counts["defects"], counts["defects_on_sent_lines"], counts["defects_within_three_lines"],
                          counts["without_an_answer"]), (4, 1, 2, []))
        self.assertEqual(RUN["summary"]([bad], [])["without_an_answer"], [case])
        self.assertEqual((bad["findings"], RUN["summary"]([good, bad], [])["later_attempts"]), ([], {case: "2"}))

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
        for code, times, expected in ((502, 2, 3), (429, 1, 2), (403, 1, 2)):
            calls, opener = failing(code, times)
            self.assertEqual(RUN["reader"]("a/b", "", opener, lambda seconds: None)("pulls/1"), {})
            self.assertEqual(len(calls), expected)
        cut = iter([http.client.IncompleteRead(b""), TimeoutError()])

        def lost(call, timeout):
            for error in cut:
                raise error
            return BytesIO(b"{}")
        self.assertEqual(RUN["reader"]("a/b", "", lost, lambda seconds: None)("pulls/1"), {})
        for code, expected in ((404, 1), (503, 3)):
            calls, opener = failing(code, 9)
            with self.assertRaises(urllib.error.HTTPError):
                RUN["reader"]("a/b", "", opener, lambda seconds: None)("pulls/1")
            self.assertEqual(len(calls), expected)


class Score(unittest.TestCase):
    def test_the_readme_quotes_the_published_labels(self):
        folder = ROOT / "evals/results/2026-12-24-qodo"
        text = (folder / "README.md").read_text(encoding="utf-8")
        score = json.loads((folder / "score.json").read_text(encoding="utf-8"))
        bugs = {d["id"]: d for d in json.loads((folder / "truth-bugs.json").read_text(encoding="utf-8"))["defects"]}
        for name, rows in (("Every finding", score["findings"]),
                           ("Open in the comment", [f for f in score["findings"] if f["open"]])):
            named = [f for f in rows if f.get("defect")]
            for f in named:
                bug = bugs[f["defect"]]
                self.assertEqual((f["case"], f["file"]), (bug["case"], bug["file"]))
                self.assertLessEqual(min(abs(f["line"] - n) for n in bug["lines"]), 3)
                self.assertGreater(2 * f["readers"].count(f["defect"]), len(f["readers"]))
            row = next(line for line in text.splitlines() if line.startswith(f"| {name} |"))
            self.assertIn(f'| {len({f["defect"] for f in named})} of 273 ', row)
            self.assertRegex(row, rf"\| {len(named)} \([\d.]+%\) \| {len(rows)} \|$")
        self.assertEqual(sum("readers" in f for f in score["findings"]), 102)


class Commands(unittest.TestCase):
    def run_main(self, *args, **kwargs):
        with redirect_stdout(StringIO()) as shown:
            self.assertEqual(RUN["main"]([str(a) for a in args], **kwargs), 0)
        return shown.getvalue()

    def test_the_budget_counts_from_the_start_of_the_job(self):
        row, budgets = RUN["cases"]()[0], []
        clock = mock.Mock(time=lambda: 1000.0)

        def spy(*args, **limits):
            budgets.append(limits["budget"])
            return RUN["review"](*args, **limits)
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(
                RUN["main"].__globals__, review=spy, time=clock):
            for deadline in ("", "1600", "900", "999999"):
                late = deadline == "900"
                with mock.patch.dict(os.environ, MODEL_DEADLINE=deadline):
                    shown = self.run_main("review", 1, Path(folder, "out.json"), get=github(row), request=answer)
                self.assertIn("0 hunks sent" if late else "1 hunks sent", shown)
        self.assertEqual(budgets, [4200, 600, 0, 4200])

    def test_from_reviews_to_a_score_without_the_quoted_code(self):
        rows = RUN["cases"]()
        with tempfile.TemporaryDirectory() as name, mock.patch.dict(os.environ, MODEL_DIGEST="d"):
            folder, paths = Path(name), []
            for number, row in enumerate(rows, 1):
                paths.append(folder / f"review-{number}.json")
                self.run_main("review", number, paths[-1], get=github(row), request=answer if number == 1 else clean)
            whole = folder / "all.json"
            self.assertEqual(json.loads(self.run_main("merge", whole, *reversed(paths)))["pull_requests"], 100)
            self.assertNotIn("return sum", whole.read_text(encoding="utf-8"))
            for flags in ((), ("--open",)):
                self.run_main("findings", whole, folder / "out.json", *flags)
                text = (folder / "out.json").read_text(encoding="utf-8")
                self.assertNotIn("return sum", text)
                self.assertEqual(len(review_bench.load_findings(json.loads(text))[1]), 1)
            other = dict(json.loads(paths[5].read_text(encoding="utf-8")), model="another:1b")
            (folder / "other.json").write_text(json.dumps(other), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "different setups"):
                RUN["merge"]([*paths[:5], folder / "other.json", *paths[6:]])
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                RUN["merge"](paths[1:])
            with self.assertRaisesRegex(ValueError, "twice"):
                RUN["merge"](paths + paths[:1])

    def test_a_review_stores_the_setup_that_merge_compares(self):
        run = {"GITHUB_SHA": "a", "GITHUB_RUN_ID": "1", "GITHUB_RUN_ATTEMPT": "2", "OLLAMA_VERSION": "v1",
               "MODEL_DIGEST": "d"}
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, run):
            path = Path(folder, "out.json")
            self.run_main("review", 1, path, get=github(RUN["cases"]()[0]), request=clean)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["run"], run)

    def test_ready_reads_every_pull_request(self):
        rows = {row["number"]: row for row in RUN["cases"]()}
        with mock.patch.dict(RUN["main"].__globals__, cases=lambda: [rows[1]]):
            self.assertIn("1 pull requests", self.run_main("ready", get=github(rows[1])))

    def test_refuses_a_position_outside_the_list(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            RUN["main"](["review", "101", "out.json"])


if __name__ == "__main__":
    unittest.main()
