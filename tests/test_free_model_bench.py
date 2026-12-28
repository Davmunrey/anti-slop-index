# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the free model benchmark without a network or a model."""
import io
import json
import runpy
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from scorer.advise import _new_side as advise_new_side

ROOT = Path(__file__).resolve().parent.parent
RUN = runpy.run_path(str(ROOT / "evals/results/2026-12-13-free-model/run.py"))
SOURCE = b"export function last(items) {\n  return items[items.length]\n}\n"


FIXED = b"export function last(items) {\n  return items[items.length - 1]\n}\n"


def row(data=SOURCE, path="src/last.js", after=FIXED):
    return {"repo": "example/demo", "commit": "a" * 40, "parent": "b" * 40, "before": RUN["blob_id"](data),
            "after": RUN["blob_id"](after), "path": path, "lines": [2], "case": "example/demo@aaaaaaaaaaaa",
            "manifest": "x"}


def place(folder, entry, data=SOURCE, after=FIXED):
    for side, content in (("files", data), ("after", after)):
        target = RUN["local"](folder, entry, side)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)


class Reply(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class Inputs(unittest.TestCase):
    def test_manifests_are_frozen_and_complete(self):
        rows = RUN["rows"]()
        self.assertEqual(len(rows), 59)
        self.assertEqual(len({(r["case"], r["path"]) for r in rows}), 59)
        self.assertTrue(all(r["case"] == f'{r["repo"]}@{r["commit"][:12]}' for r in rows))

    def test_blob_id_matches_git(self):
        # Values from `git hash-object` for an empty file and for "hello" with a line feed.
        self.assertEqual(RUN["blob_id"](b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(RUN["blob_id"](b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_changed_or_invalid_manifests_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            study = Path(folder)
            for name in RUN["MANIFESTS"]:
                (study / name).write_bytes((RUN["STUDY"] / name).read_bytes())
            module = RUN["rows"].__globals__
            original = module["STUDY"], dict(module["MANIFESTS"])
            self.addCleanup(module.__setitem__, "STUDY", original[0])
            self.addCleanup(module["MANIFESTS"].update, original[1])
            module["STUDY"] = study
            self.assertEqual(len(RUN["rows"]()), 59)
            (study / "dayjs.json").write_bytes((study / "dayjs.json").read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "changed"):
                RUN["rows"]()
            bad = [dict(json.loads((RUN["STUDY"] / "pairs.json").read_bytes())[0], path="../escape.js")]
            raw = json.dumps(bad).encode()
            (study / "dayjs.json").write_bytes((RUN["STUDY"] / "dayjs.json").read_bytes())
            (study / "pairs.json").write_bytes(raw)
            module["MANIFESTS"]["pairs.json"] = RUN["_digest"](raw)
            with self.assertRaisesRegex(ValueError, "invalid row"):
                RUN["rows"]()

    def test_holdout_is_frozen_and_shares_no_project_with_the_development_fixes(self):
        module = RUN["rows"].__globals__
        self.addCleanup(module.__setitem__, "SET", module["SET"])
        dev = {r["repo"] for r in RUN["rows"]()}
        module["SET"] = "holdout"
        rows = RUN["rows"]()
        self.assertEqual(len(rows), 58)
        self.assertEqual(len({(r["case"], r["path"]) for r in rows}), 58)
        self.assertFalse(dev & {r["repo"] for r in rows})

    def test_introduced_development_cases_share_no_project_with_any_other_set(self):
        module = RUN["rows"].__globals__
        self.addCleanup(module.__setitem__, "SET", module["SET"])
        rows = {}
        for name in module["SETS"]:
            module["SET"] = name
            rows[name] = module["rows"]()
        for name, count in (("introduced-dev", 42), ("introduced-more-1", 69), ("introduced-more-2", 43),
                            ("introduced-more-3", 50), ("introduced-frozen", 106)):
            with self.subTest(set=name):
                cases = rows[name]
                self.assertEqual(len({(r["case"], r["path"]) for r in cases}), count)
                self.assertEqual({r["kind"] for r in cases}, {"introduce"})
                # Two batches for tuning may share a project, but never a case. A frozen set shares neither.
                batches = module["INTRODUCED_MORE_MANIFESTS"] if name.startswith("introduced-more") else (name,)
                others = {r["repo"].lower() for other, found in rows.items() if other not in batches for r in found}
                self.assertFalse(others & {r["repo"].lower() for r in cases})
        self.assertEqual({r["kind"] for r in rows["controls-1"]}, {"control"})
        self.assertFalse(any("lines" in r for r in rows["controls-1"]))
        batches = [r["case"] + r["path"] for name in module["INTRODUCED_MORE_MANIFESTS"] for r in rows[name]]
        self.assertEqual(len(batches), len(set(batches)))

    def test_introduced_set_must_be_frozen_before_it_runs(self):
        module = RUN["rows"].__globals__
        with mock.patch.dict(module, {"SET": "introduced", "INTRODUCED_MANIFESTS": {}}), \
                self.assertRaisesRegex(ValueError, "not frozen"):
            module["rows"]()
        row = json.loads((RUN["STUDY"] / "pairs.json").read_bytes())[0]
        with tempfile.TemporaryDirectory() as folder:
            for extra in ({"kind": "introduce", "fix": "c" * 40}, {"kind": "other"}, {"fix": "nope"}):
                raw = json.dumps([dict(row, **extra)]).encode()
                Path(folder, "introduced.json").write_bytes(raw)
                with mock.patch.dict(module, {"SET": "introduced", "INTRODUCED": Path(folder),
                                              "INTRODUCED_MANIFESTS": {"introduced.json": RUN["_digest"](raw)}}):
                    if extra.get("kind") == "introduce":
                        self.assertEqual(module["rows"]()[0]["kind"], "introduce")
                    else:
                        with self.assertRaisesRegex(ValueError, "invalid row"):
                            module["rows"]()

    def test_holdout_is_a_separate_frozen_set(self):
        module = RUN["rows"].__globals__
        self.addCleanup(module.__setitem__, "SET", module["SET"])
        with tempfile.TemporaryDirectory() as folder:
            raw = json.dumps(json.loads((RUN["STUDY"] / "pairs.json").read_bytes())[:2]).encode()
            Path(folder, "holdout.json").write_bytes(raw)
            calls = []
            with mock.patch.dict(module, {"HOLDOUT": Path(folder),
                                          "HOLDOUT_MANIFESTS": {"holdout.json": RUN["_digest"](raw)},
                                          "fetch": lambda folder: calls.append(len(module["rows"]()))}):
                module["main"](["--set", "holdout", "fetch", "f"])
                self.assertEqual(calls, [2])
                self.assertEqual(module["sources"]()[0], Path(folder))
                module["main"](["fetch", "f"])
                self.assertEqual(calls, [2, 59])
            with mock.patch.dict(module, {"HOLDOUT": Path(folder), "SET": "holdout"}), \
                    self.assertRaisesRegex(ValueError, "changed"):
                module["rows"]()

    def test_empty_text_has_no_chunks(self):
        self.assertEqual(list(RUN["chunks"]("")), [])

    def test_long_lines_advance_without_tiny_steps(self):
        text = "".join(f"v{n} = '{'x' * 200}'\n" for n in range(1, 31))
        parts = list(RUN["chunks"](text, limit=1000, overlap=5))
        self.assertLessEqual(len(parts), 8)
        self.assertEqual(parts[-1][0] + len(parts[-1][1].splitlines()) - 1, 30)

    def test_chunks_cover_every_line_with_overlap(self):
        text = "".join(f"line_{n} = {n}\n" for n in range(1, 401))
        parts = list(RUN["chunks"](text, limit=1000, overlap=5))
        self.assertGreater(len(parts), 3)
        self.assertEqual(parts[0][0], 1)
        covered = set()
        for first, chunk in parts:
            numbers = [int(line.split(" = ")[1]) for line in chunk.splitlines()]
            self.assertEqual(numbers[0], first)
            self.assertEqual(numbers, list(range(first, first + len(numbers))))
            covered.update(numbers)
        self.assertEqual(covered, set(range(1, 401)))
        self.assertEqual(parts[1][0], int(parts[0][1].splitlines()[-1].split(" = ")[1]) - 4)
        long = list(RUN["chunks"]("x" * 5000 + "\nshort\n", limit=100, overlap=5))
        self.assertEqual([first for first, _ in long], [1, 2])


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.row = row()
        self.rows = RUN["rows"]
        RUN["rows"].__globals__["rows"] = lambda: [self.row]
        self.addCleanup(RUN["rows"].__globals__.__setitem__, "rows", self.rows)

    def test_fetch_keeps_only_matching_blobs_and_writes_truth(self):
        urls = []

        def opener(url, timeout):
            urls.append(url)
            return Reply(SOURCE if "/" + "b" * 40 + "/" in url else FIXED)

        RUN["fetch"](self.folder, opener)
        base = "https://raw.githubusercontent.com/example/demo/"
        self.assertEqual(urls, [base + "b" * 40 + "/src/last.js", base + "a" * 40 + "/src/last.js"])
        self.assertEqual(RUN["read"](self.folder, self.row, "after"), FIXED)
        self.assertEqual(RUN["read"](self.folder, self.row), SOURCE)
        truth = json.loads((self.folder / "truth.json").read_text())["defects"]
        self.assertEqual(len(truth), 59)
        RUN["fetch"](self.folder, opener)
        self.assertEqual(len(urls), 2)
        RUN["local"](self.folder, self.row).write_bytes(SOURCE + b"// changed\n")
        with self.assertRaisesRegex(ValueError, "frozen blob"):
            RUN["read"](self.folder, self.row)
        with self.assertRaisesRegex(ValueError, "frozen blob"):
            RUN["fetch"](self.folder, lambda url, timeout: Reply(b"other"))

    def test_shards_partition_the_files(self):
        rows = [row(SOURCE * n, f"src/f{n}.js") for n in range(1, 8)]
        for entry in rows:
            target = RUN["local"](self.folder, entry)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(SOURCE * int(entry["path"][5]))
        groups = [RUN["shard"](rows, self.folder, i, 3) for i in (1, 2, 3)]
        self.assertEqual(sorted(r["path"] for g in groups for r in g), sorted(r["path"] for r in rows))
        sizes = [sum(len(SOURCE) * int(r["path"][5]) for r in g) for g in groups]
        self.assertLessEqual(max(sizes) - min(sizes), len(SOURCE) * 7)

    def test_model_keeps_grounded_findings_once_and_counts_errors(self):
        target = RUN["local"](self.folder, self.row)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(SOURCE)
        bodies = []
        answers = [json.dumps({"findings": [{"id": 1, "line": 2, "severity": "bug", "claim": "Reads past the end.",
                                             "evidence": "items[items.length]", "test": "last([1]) is 1."},
                                            {"id": 1, "line": 1, "severity": "risk", "claim": "Invented.",
                                             "evidence": "items.pop()", "test": "None."}]})]

        def request(url, body, key, protocol, on_usage):
            bodies.append(json.loads(body))
            on_usage({"prompt_tokens": 10, "completion_tokens": 5})
            if not answers:
                raise ValueError("bad")
            return answers.pop()

        args = type("Args", (), {"provider": "ollama", "endpoint": None, "model": "qwen3:8b", "shard": "1/1",
                                 "max_tokens": 2048, "json_mode": True, "no_think": True, "mode": "file"})
        out = self.folder / "model.json"
        progress = io.StringIO()
        with redirect_stderr(progress):
            RUN["model"](self.folder, out, args, request=request)
        self.assertIn("kept 1 dropped 1", progress.getvalue())
        data = json.loads(out.read_text())
        self.assertEqual(data["tool"], "qwen3:8b via ollama on whole files")
        self.assertEqual([(f["line"], f["case"]) for f in data["findings"]], [(2, self.row["case"])])
        self.assertEqual((data["stats"]["rejected"], data["stats"]["request_errors"], data["stats"]["prompt_tokens"]),
                         (1, 0, 10))
        self.assertEqual(data["findings"][0]["end_line"], data["findings"][0]["line"])
        self.assertEqual(bodies[0]["response_format"], {"type": "json_object"})
        self.assertEqual(bodies[0]["reasoning_effort"], "none")
        self.assertIn('"first_line":1', bodies[0]["messages"][1]["content"])
        with redirect_stderr(progress):
            RUN["model"](self.folder, out, args, request=request)
        stats = json.loads(out.read_text())["stats"]
        self.assertEqual((stats["request_errors"], stats["invalid_answers"]), (1, 0))
        answers.append("not json")
        with redirect_stderr(progress):
            RUN["model"](self.folder, out, args, request=request)
        stats = json.loads(out.read_text())["stats"]
        self.assertEqual((stats["request_errors"], stats["invalid_answers"]), (0, 1))
        self.assertEqual(RUN["check"](out, 8, 1), [])
        self.assertEqual(RUN["check"](out, 7, 2), ["7 of 8 shards", "1 of 2 files"])

    def test_scanner_reviews_whole_files_without_labels(self):
        self.row = row(b"def ratio(a, b):\n    return a / b\n", "src/ratio.py")
        target = RUN["local"](self.folder, self.row)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"def ratio(a, b):\n    return a / b\n")
        out = self.folder / "scanner.json"
        RUN["scanner"](self.folder, out)
        data = json.loads(out.read_text())
        self.assertEqual((data["tool"], data["stats"]["files"]), ("anti-slop scanner on whole files", 1))
        self.assertTrue(all(f["case"] == self.row["case"] and f["line"] > 0 for f in data["findings"]))

    def test_overlapping_chunks_report_a_quote_once(self):
        lines = [f"marker_{n} = {n}  # padding to make the file long enough" for n in range(1, 1001)]
        data = ("\n".join(lines) + "\n").encode()
        self.row = row(data, "src/long.js")
        target = RUN["local"](self.folder, self.row)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        firsts = [first for first, _ in RUN["chunks"](data.decode())]
        self.assertGreater(len(firsts), 1)
        shared = firsts[1] + 2
        answer = json.dumps({"findings": [{"id": 1, "line": shared, "severity": "risk", "claim": "Shared.",
                                           "evidence": f"marker_{shared} = {shared}", "test": "None."}]})
        bodies = []

        def request(url, body, key, protocol, on_usage):
            bodies.append(json.loads(body))
            on_usage(None)
            return answer

        args = type("Args", (), {"provider": "ollama", "endpoint": None, "model": "m", "shard": "1/1",
                                 "max_tokens": 1024, "json_mode": False, "no_think": False, "mode": "file"})
        with redirect_stderr(io.StringIO()):
            RUN["model"](self.folder, self.folder / "m.json", args, request=request)
        data = json.loads((self.folder / "m.json").read_text())
        self.assertEqual([f["line"] for f in data["findings"]], [shared])
        self.assertEqual(data["stats"]["prompt_tokens"], 0)
        self.assertNotIn("response_format", bodies[0])
        self.assertNotIn("reasoning_effort", bodies[0])

    def test_scanner_skips_incomplete_reports_and_keeps_line_findings(self):
        reports = iter([{"status": "incomplete"},
                        {"status": "findings", "findings": [{"line": 2, "rule": "R1"}, {"line": None}],
                         "advice": [{"line": 1, "rule": "A1"}]}])
        self.rows_two = [row(), row(SOURCE, "src/other.js")]
        RUN["rows"].__globals__["rows"] = lambda: self.rows_two
        for entry in self.rows_two:
            target = RUN["local"](self.folder, entry)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(SOURCE)

        class Inputs:
            def finish(self, reports):
                self.done = reports

        with mock.patch("scorer.verify.ReviewInputs", Inputs), \
                mock.patch("scorer.verify.check_input", lambda name, data, inputs: next(reports)):
            RUN["scanner"](self.folder, self.folder / "s.json")
        data = json.loads((self.folder / "s.json").read_text())
        self.assertEqual(data["stats"], {"files": 2, "incomplete": 1})
        self.assertEqual([(f["line"], f["kind"], f["message"]) for f in data["findings"]],
                         [(2, "finding", "R1"), (1, "suggestion", "A1")])

    def test_pull_request_mode_reintroduces_the_defect(self):
        place(self.folder, self.row)
        patch = RUN["revert"](self.folder, self.row)
        self.assertIn("-  return items[items.length - 1]\n+  return items[items.length]\n", patch)
        [(label, items)] = list(RUN["requests"](self.folder, self.row, "diff"))
        self.assertEqual((label, [i["id"] for i in items]), ("hunks 1-1", [1]))
        self.assertEqual(advise_new_side(items[0])[1], {2})
        many = "".join(f"keep_{n} = {n}\n" for n in range(200))
        changed = many.replace("keep_10 =", "lost_10 =").replace("keep_190 =", "lost_190 =")
        wide = row(changed.encode(), "src/wide.js", many.encode())
        place(self.folder, wide, changed.encode(), many.encode())
        self.assertEqual(len(RUN["hunks"](RUN["revert"](self.folder, wide))), 2)
        same = row(FIXED, "src/same.js", FIXED)
        place(self.folder, same, FIXED, FIXED)
        self.assertEqual(list(RUN["requests"](self.folder, same, "diff")), [])

    def test_pull_request_mode_batches_many_hunks(self):
        base = "".join(f"keep_{n} = {n}\n" for n in range(600))
        changed = base
        for n in range(0, 600, 60):
            changed = changed.replace(f"keep_{n} = {n}\n", f"lost_{n} = {n}\n")
        entry = row(changed.encode(), "src/many.js", base.encode())
        place(self.folder, entry, changed.encode(), base.encode())
        batches = list(RUN["requests"](self.folder, entry, "diff"))
        self.assertEqual([label for label, _ in batches], ["hunks 1-8", "hunks 9-10"])
        self.assertEqual([i["id"] for i in batches[1][1]], [1, 2])

    def test_scanner_in_pull_request_mode_keeps_changed_lines_only(self):
        place(self.folder, self.row)
        report = {"status": "findings", "findings": [{"line": 2, "rule": "R1"}, {"line": 1, "rule": "R2"}]}

        class Inputs:
            def finish(self, reports):
                self.done = reports

        with mock.patch("scorer.verify.ReviewInputs", Inputs), \
                mock.patch("scorer.verify.check_input", lambda name, data, inputs: report):
            RUN["scanner"](self.folder, self.folder / "d.json", "diff")
        data = json.loads((self.folder / "d.json").read_text())
        self.assertEqual((data["tool"], [f["line"] for f in data["findings"]]), ("anti-slop scanner on pull requests", [2]))

    def test_samples_vote_and_recall_prompt(self):
        place(self.folder, self.row)
        good = {"id": 1, "line": 2, "severity": "bug", "claim": "Reads past the end.",
                "evidence": "items[items.length]", "test": "last([1]) is 1."}
        other = dict(good, line=1, claim="Other.", evidence="export function last(items)")
        answers = [json.dumps({"findings": [good, other]}), json.dumps({"findings": [good]}), "bad"]
        bodies = []

        def request(url, body, key, protocol, on_usage):
            bodies.append(json.loads(body))
            return answers.pop(0)

        args = type("Args", (), {"provider": "ollama", "endpoint": None, "model": "m", "shard": "1/1",
                                 "max_tokens": 1024, "json_mode": False, "no_think": False, "mode": "diff",
                                 "prompt": "recall", "samples": 3, "vote": 2, "temperature": 0.7,
                                 "context": 4, "batch": 1})
        with redirect_stderr(io.StringIO()):
            RUN["model"](self.folder, self.folder / "v.json", args, request=request)
        data = json.loads((self.folder / "v.json").read_text())
        self.assertEqual([f["line"] for f in data["findings"]], [2])
        self.assertEqual(data["stats"]["invalid_answers"], 1)
        self.assertEqual(data["tool"], "m via ollama on pull requests (recall, 2 of 3 samples, 4 lines of context, "
                                       "at most 1 hunks a request, temperature 0.7, 1024 tokens)")
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            RUN["main"](["model", "f", "o", "--model", "m", "--samples", "1", "--vote", "2"])
        self.assertEqual(len(bodies), 3)
        self.assertEqual(bodies[0]["temperature"], 0.7)
        self.assertIn("off-by-one", bodies[0]["messages"][0]["content"])
        kept = {"file": "a.js", "line": 2, "claim": "first"}
        self.assertEqual(RUN["_vote"]([[kept], [dict(kept, claim="second")]], 1), [dict(kept, votes=2)])
        self.assertEqual(RUN["_vote"]([[kept], []], 2), [])

    def test_consequence_prompts_replace_the_checklist_and_keep_the_contract(self):
        for name in ("consequence", "effects"):
            text = RUN["PROMPTS"][name]
            self.assertIn("worked before", text)
            self.assertNotIn("off-by-one", text)
            self.assertNotIn("An empty list is a good answer", text)
            self.assertIn('"findings":[{"id":1,"line":12', text)
        self.assertNotIn('"effects"', RUN["PROMPTS"]["consequence"])
        self.assertLess(RUN["PROMPTS"]["effects"].index('"effects"'), RUN["PROMPTS"]["effects"].index('"findings"'))

    def test_effects_are_dropped_before_the_product_parser(self):
        place(self.folder, self.row)
        good = {"id": 1, "line": 2, "severity": "bug", "claim": "Reads past the end.",
                "evidence": "items[items.length]", "test": "last([1]) is 1."}
        notes = {"effects": [{"id": 1, "before": "a", "after": "b", "breaks": "c"}], "findings": [good]}
        answers = [json.dumps(notes), "```json\n" + json.dumps(notes) + "\n```", json.dumps({"findings": [good]}),
                   json.dumps(dict(notes, extra=1)), '{"effects": [']
        args = type("Args", (), {"provider": "ollama", "endpoint": None, "model": "m", "shard": "1/1",
                                 "max_tokens": 4096, "json_mode": True, "no_think": True, "mode": "diff",
                                 "prompt": "effects", "samples": 5, "vote": 1, "temperature": None,
                                 "context": 3, "batch": 16, "changed_only": True})
        with redirect_stderr(io.StringIO()):
            RUN["model"](self.folder, self.folder / "e.json", args,
                         request=lambda url, body, key, protocol, on_usage: answers.pop(0))
        data = json.loads((self.folder / "e.json").read_text())
        self.assertEqual([(f["line"], f["votes"]) for f in data["findings"]], [(2, 3)])
        self.assertEqual(data["stats"]["invalid_answers"], 2)
        self.assertIn("(effects, ", data["tool"])

    def test_verify_records_upheld_checks_and_merge_filters_them(self):
        place(self.folder, self.row)
        found = self.folder / "found.json"
        found.write_text(json.dumps({"tool": "m", "stats": {"files": 1}, "findings": [
            {"case": self.row["case"], "file": self.row["path"], "line": 2, "claim": "Reads past the end.", "test": "t"},
            {"case": self.row["case"], "file": self.row["path"], "line": 1, "claim": "Wrong.", "test": "t"}]}))
        answers = ['{"trace": "Index is past the end.", "cause": "last([1]) is undefined.", "real": true}', "bad",
                   '{"trace": "x", "real": "yes"}',
                   '{"trace": "Same.", "real": false}', '[1]', '{"trace": "Same."}']
        bodies = []

        def request(url, body, key, protocol):
            bodies.append(json.loads(json.loads(body)["messages"][1]["content"]))
            return answers.pop(0)

        args = type("Args", (), {"provider": "ollama", "endpoint": None, "model": "m", "samples": 3, "temperature": 0.7})
        out = self.folder / "checked.json"
        with redirect_stderr(io.StringIO()), mock.patch.dict(RUN["rows"].__globals__, {"rows": lambda: [self.row]}):
            RUN["verify"](self.folder, found, out, args, request=request)
        data = json.loads(out.read_text())
        self.assertEqual([f["upheld"] for f in data["findings"]], [1, 0])
        self.assertEqual((data["stats"]["checks"], data["stats"]["check_errors"]), (6, 4))
        self.assertIn("+  return items[items.length]", bodies[0]["patch"])
        self.assertEqual((bodies[0]["first_line"], bodies[0]["line"]), (1, 2))
        self.assertNotIn("lines", bodies[0])  # The labels stay hidden.
        merged = self.folder / "merged.json"
        self.assertEqual(RUN["main"](["merge", str(merged), str(out), "--upheld", "1"]), 0)
        self.assertEqual([f["line"] for f in json.loads(merged.read_text())["findings"]], [2])
        RUN["main"](["merge", str(merged), str(out), "--upheld", "1", "--causes"])
        found_cause, = json.loads(merged.read_text())["findings"]
        self.assertEqual((found_cause["claim"], found_cause["first_claim"]),
                         ("last([1]) is undefined.", "Reads past the end."))
        silent = {"claim": "c", "traces": [{"real": True, "trace": "", "cause": " "}]}
        self.assertEqual(RUN["recause"]([silent]), [silent])
        with self.assertRaisesRegex(ValueError, "not checked"):
            RUN["merge"](merged, [found], 1, 1)
        self.assertEqual(RUN["around"]("a\nb\nc\nd\n", 3, reach=1), (2, "b\nc\nd"))
        self.assertEqual(RUN["around"]("aaaa\nbbbb\ncccc", 2, reach=1, limit=5), (2, "bbbb"))

    def test_guard_records_what_each_rule_holds_back(self):
        place(self.folder, self.row)
        base = {"case": self.row["case"], "file": self.row["path"], "line": 2, "votes": 3, "test": "last([1]) is 1.",
                "claim": "Reads past the end."}
        found, out = self.folder / "found.json", self.folder / "guarded.json"
        found.write_text(json.dumps({"tool": "m", "stats": {"files": 1}, "findings": [
            dict(base, votes=2, claim="Same place."), base, dict(base, claim="It may not handle strings.")]}))
        with mock.patch.dict(RUN["rows"].__globals__, {"rows": lambda: [self.row]}):
            self.assertEqual(RUN["main"](["guard", str(self.folder), str(found), str(out)]), 0)
            data = json.loads(out.read_text())
            self.assertEqual([f["claim"] for f in data["findings"]], ["Reads past the end."])
            self.assertEqual(data["stats"]["held"], {"vague-gap": 1, "same-hunk": 1})
            RUN["guard"](self.folder, found, out, ["one-sample"], False)
        data = json.loads(out.read_text())
        self.assertEqual((len(data["findings"]), data["tool"]), (3, "m, guardrails one-sample"))

    def test_nearby_code_goes_with_each_hunk(self):
        source = SOURCE + b"\nexport const tail = last([1])\n"
        fixed = FIXED + b"\nexport const tail = last([1])\n"
        entry = row(source, after=fixed)
        place(self.folder, entry, source, fixed)
        bodies = []

        def request(url, body, key, protocol, on_usage):
            bodies.append(json.loads(body))
            return '{"findings": []}'

        args = type("Args", (), {"provider": "ollama", "endpoint": None, "model": "m", "shard": "1/1", "prompt": "recall",
                                 "max_tokens": 4096, "json_mode": True, "no_think": True, "mode": "diff",
                                 "context": 0, "batch": 16, "nearby": True})
        with redirect_stderr(io.StringIO()), mock.patch.dict(RUN["rows"].__globals__, {"rows": lambda: [entry]}):
            RUN["model"](self.folder, self.folder / "n.json", args, request=request)
        item = json.loads(bodies[0]["messages"][1]["content"])["items"][0]
        self.assertIn("5: export const tail = last([1])", item["nearby"])
        self.assertNotIn("items[items.length]", item["nearby"])
        self.assertIn("nearby, which is unchanged code", bodies[0]["messages"][0]["content"])
        self.assertIn("nearby code", json.loads((self.folder / "n.json").read_text())["tool"])

    def test_questions_go_with_each_hunk_and_their_answers_are_dropped(self):
        place(self.folder, self.row)
        bodies = []

        def request(url, body, key, protocol, on_usage):
            bodies.append(json.loads(body))
            return json.dumps({"answers": [{"id": 1, "answer": "It reads past the end."}], "findings": [
                {"id": 1, "line": 2, "severity": "bug", "evidence": "return items[items.length]",
                 "claim": "Reads past the end.", "test": "last([1]) is 1."}]})

        args = type("Args", (), {"provider": "ollama", "endpoint": None, "model": "m", "shard": "1/1", "prompt": "recall",
                                 "max_tokens": 4096, "json_mode": True, "no_think": True, "mode": "diff",
                                 "context": 3, "batch": 16, "questions": True})
        asked = mock.patch.object(RUN["guardrails"], "questions", return_value=["What if it is empty?"])
        with redirect_stderr(io.StringIO()), asked, \
                mock.patch.dict(RUN["rows"].__globals__, {"rows": lambda: [self.row]}):
            RUN["model"](self.folder, self.folder / "q.json", args, request=request)
            args.prompt = "effects"
            with self.assertRaisesRegex(ValueError, "another prompt"):
                RUN["model"](self.folder, self.folder / "q.json", args, request=request)
        item = json.loads(bodies[0]["messages"][1]["content"])["items"][0]
        self.assertEqual(item["questions"], ["What if it is empty?"])
        self.assertIn("answer each one in answers", bodies[0]["messages"][0]["content"])
        data = json.loads((self.folder / "q.json").read_text())
        self.assertEqual([f["line"] for f in data["findings"]], [2])
        self.assertEqual(data["stats"]["invalid_answers"], 0)
        self.assertIn("questions", data["tool"])

    def test_replay_reads_recorded_answers_with_the_current_parser(self):
        place(self.folder, self.row)
        texts = ["not json", json.dumps({"findings": [
            {"id": 1, "line": 2, "severity": "bug", "evidence": "return items[items.length]",
             "claim": "Reads past the end.", "test": "last([1]) is 1."}]})]
        pending = list(texts)

        def request(url, body, key, protocol, on_usage):
            return pending.pop(0)

        args = type("Args", (), {"provider": "ollama", "endpoint": None, "model": "m", "shard": "1/1", "prompt": "recall",
                                 "max_tokens": 4096, "json_mode": True, "no_think": True, "mode": "diff",
                                 "context": 3, "batch": 16, "samples": 2})
        first, again, merged = (self.folder / name for name in ("first.json", "again.json", "merged.json"))
        with redirect_stderr(io.StringIO()), mock.patch.dict(RUN["rows"].__globals__, {"rows": lambda: [self.row]}):
            RUN["model"](self.folder, first, args, request=request)
            RUN["merge"](merged, [first])
            RUN["replay"](self.folder, merged, again, args)
            args.prompt = "precise"
            with self.assertRaisesRegex(ValueError, "2 recorded answers belong to other requests"):
                RUN["replay"](self.folder, merged, self.folder / "other.json", args)
            self.assertFalse((self.folder / "other.json").exists())
            args.prompt = "recall"
        data = json.loads(merged.read_text())
        self.assertEqual([a["text"] for a in data["answers"]], texts)
        self.assertEqual(data["stats"]["invalid_answers"], 1)
        replayed = json.loads(again.read_text())
        self.assertEqual(replayed["findings"], data["findings"])
        self.assertEqual(len(replayed["findings"]), 1)
        first.write_text(json.dumps({"tool": "m", "stats": {}, "findings": []}))
        with self.assertRaisesRegex(ValueError, "did not record"):
            RUN["replay"](self.folder, first, again, args)

    def test_noise_counts_findings_on_changes_without_a_known_defect(self):
        control = dict(self.row, kind="control")
        place(self.folder, control)
        path = self.folder / "run.json"
        path.write_text(json.dumps({"tool": "m", "findings": [
            {"case": control["case"], "file": control["path"], "line": n} for n in (1, 2)]}))
        with mock.patch.dict(RUN["rows"].__globals__, {"rows": lambda: [control]}):
            report = RUN["noise"](self.folder, path)
            self.assertEqual((report["changes"], report["with_findings"], report["findings"]), (1, 1, 2))
            self.assertEqual(report["findings_per_100_added_lines"], round(200 / report["added_lines"], 2))
        with mock.patch.dict(RUN["rows"].__globals__, {"rows": lambda: [self.row]}), \
                self.assertRaisesRegex(ValueError, "no known defect"):
            RUN["noise"](self.folder, path)

    def test_show_prints_only_development_findings(self):
        path = self.folder / "run.json"
        finding = {"case": self.row["case"], "file": "a.js", "line": 1, "claim": "::error::x\n::warning::y ##[error]z"}
        gone = {"case": "gone", "file": "secret.js", "line": 1}
        path.write_text(json.dumps({"tool": "m", "stats": {}, "findings": [finding, gone], "answers": [gone]}))
        out = io.StringIO()
        with mock.patch.dict(RUN["rows"].__globals__, {"rows": lambda: [self.row]}):
            with redirect_stdout(out):
                RUN["show"](path)
            with mock.patch.dict(RUN["rows"].__globals__, {"SET": "introduced"}), \
                    self.assertRaisesRegex(ValueError, "frozen"):
                RUN["show"](path)
        lines = out.getvalue().splitlines()
        self.assertEqual((json.loads(lines[0])["left_out"], json.loads(lines[1]), len(lines)), (2, finding, 2))
        self.assertTrue(all(line.startswith("{") and "##[" not in line for line in lines))
        with mock.patch.dict(RUN["rows"].__globals__, {"rows": lambda: []}), \
                self.assertRaisesRegex(ValueError, "another set"):
            RUN["show"](path)

    def test_blind_sheet_and_paired_comparison(self):
        truth = [{"id": f"d{n}", "case": f"c{n}", "file": "a.js", "lines": [10]} for n in range(7)]
        (self.folder / "truth.json").write_text(json.dumps({"defects": truth}))

        def run(name, claims):
            path = self.folder / f"{name}.json"
            path.write_text(json.dumps({"tool": name, "findings": [
                {"case": f"c{n}", "file": "a.js", "line": line, "claim": claim} for n, line, claim in claims]}))
            return path

        base = run("base", [(0, 10, "right"), (1, 10, "wrong"), (2, 90, "far")])
        other = run("other", [(0, 10, "right")] + [(n, 11, "right") for n in range(1, 7)])
        out = self.folder / "sheet.json"
        with redirect_stdout(io.StringIO()) as text:
            RUN["main"](["sheet", str(self.folder), str(out), str(base), str(other)])
        self.assertEqual(text.getvalue(), "8 claims to label.\n")  # The shared claim appears once.
        data = json.loads(out.read_text())
        self.assertNotIn("other", out.read_text())
        with self.assertRaisesRegex(ValueError, "no label"):
            RUN["compare"](self.folder, out, base, other)
        for claim in data["claims"]:
            claim["label"] = "valid" if claim["claim"] == "right" else "invalid"
        out.write_text(json.dumps(data))
        with redirect_stdout(io.StringIO()) as text:
            RUN["main"](["compare", str(self.folder), str(out), str(base), str(other)])
        result = json.loads(text.getvalue())
        self.assertEqual([r["detected"] for r in result["runs"]], [1, 7])
        self.assertEqual((result["gained"], result["lost"], result["p"]), (6, 0, 0.0312))
        labels = self.folder / "labels.json"
        labels.write_text(json.dumps({"labels": {c["key"]: c["label"] for c in data["claims"]}}))
        self.assertEqual(RUN["compare"](self.folder, labels, base, base)["p"], 1.0)

    def test_an_introducing_commit_is_reviewed_as_it_was_written(self):
        # The defect lives in the commit's version, so the pull request runs from the parent to the commit.
        place(self.folder, self.row)
        self.assertIn("+  return items[items.length]", RUN["change"](self.folder, self.row, 3))
        entry = dict(self.row, kind="introduce", before=RUN["blob_id"](FIXED), after=RUN["blob_id"](SOURCE))
        place(self.folder, entry, FIXED, SOURCE)
        self.assertEqual(RUN["defect_side"](entry), "after")
        self.assertEqual(RUN["defect_side"](self.row), "files")
        patch = RUN["change"](self.folder, entry, 3)
        self.assertIn("+  return items[items.length]", patch)
        self.assertIn("-  return items[items.length - 1]", patch)
        self.assertEqual(advise_new_side({"patch": RUN["hunks"](patch)[0]})[1], {2})
        (_, items), = RUN["requests"](self.folder, entry, "file")
        self.assertIn("items[items.length]", items[0]["source"])
        same = dict(entry, after=entry["before"])
        place(self.folder, same, FIXED, FIXED)
        self.assertEqual(RUN["change"](self.folder, same, 3), "")

    def test_changed_only_filters_each_sample_before_joining(self):
        # Sample 1 quotes an unchanged line. Sample 2 quotes the same first line plus the changed one.
        place(self.folder, self.row)
        context = {"id": 1, "line": 1, "severity": "bug", "claim": "Context.", "evidence": "export function last(items) {",
                   "test": "t"}
        spanning = dict(context, claim="Reads past the end.",
                        evidence="export function last(items) {\n  return items[items.length]")
        answers = [json.dumps({"findings": [context]}), json.dumps({"findings": [spanning]})]
        args = type("Args", (), {"provider": "ollama", "endpoint": None, "model": "m", "shard": "1/1",
                                 "max_tokens": 4096, "json_mode": True, "no_think": True, "mode": "diff",
                                 "prompt": "recall", "samples": 2, "vote": 1, "temperature": None,
                                 "context": 3, "batch": 16, "changed_only": True})
        with redirect_stderr(io.StringIO()):
            RUN["model"](self.folder, self.folder / "c.json", args,
                         request=lambda url, body, key, protocol, on_usage: answers.pop(0))
        data = json.loads((self.folder / "c.json").read_text())
        self.assertEqual([(f["line"], f["claim"]) for f in data["findings"]], [(1, "Reads past the end.")])
        self.assertTrue(data["tool"].endswith("3 lines of context, at most 16 hunks a request, 4096 tokens, "
                                              "changed lines only)"))

    def test_judge_rejects_matches_whose_claim_names_another_cause(self):
        self.row = dict(row(), cause="Reads one past the end of the list.")
        (self.folder / "truth.json").write_text(json.dumps({"defects": [
            {"id": "d", "case": self.row["case"], "file": "src/last.js", "lines": [2]}]}))
        found = self.folder / "found.json"
        found.write_text(json.dumps({"tool": "m", "findings": [
            {"case": self.row["case"], "file": "src/last.js", "line": 2, "claim": "Off by one at the end."},
            {"case": self.row["case"], "file": "src/last.js", "line": 2, "claim": "Unrelated style."}]}))
        RUN["rows"].__globals__["rows"] = lambda: [self.row]
        prompts = []

        def request(url, body, key, protocol):
            prompts.append(json.loads(body))
            return json.dumps({"same": True, "reason": "Both describe reading past the end."})

        args = type("Args", (), {"provider": "ollama", "endpoint": None, "model": "judge", "tolerance": 3})
        RUN["judge"](self.folder, found, self.folder / "labels.json", args, request=request)
        data = json.loads((self.folder / "labels.json").read_text())
        self.assertEqual((data["labels"], len(data["notes"]), data["notes"][0]["same"]), ({}, 1, True))
        self.assertIn("Reads one past the end", prompts[0]["messages"][1]["content"])
        self.assertIn('"fix":""', prompts[0]["messages"][1]["content"])
        place(self.folder, self.row)
        RUN["judge"](self.folder, found, self.folder / "labels.json", args, request=request)
        self.assertIn("items.length - 1", json.loads(prompts[-1]["messages"][1]["content"])["fix"])
        self.assertEqual(prompts[0]["temperature"], 0)
        # An outage or an unclear answer is not a verdict. It leaves the claim for a person to label.
        def down(*args):
            raise ValueError("Could not complete the request.")

        for broken in (lambda *a: "not json", lambda *a: json.dumps({"same": "maybe"}), down):
            self.assertEqual(RUN["judge"](self.folder, found, self.folder / "labels.json", args, request=broken), 1)
            data = json.loads((self.folder / "labels.json").read_text())
            self.assertEqual((data["labels"], data["no_verdict"], data["notes"][0]["same"]), ({}, 1, None))
        self.assertEqual(RUN["judge"](self.folder, found, self.folder / "labels.json", args,
                                      request=lambda *a: json.dumps({"same": False, "reason": "different"})), 0)
        self.assertEqual(list(json.loads((self.folder / "labels.json").read_text())["labels"].values()), ["invalid"])
        with mock.patch.dict(RUN["main"].__globals__, {"judge": lambda *a: calls.append("judge")}):
            calls = []
            self.assertEqual(RUN["main"](["judge", "f", "x.json", "o.json", "--model", "m"]), 0)
            self.assertEqual(calls, ["judge"])
        with mock.patch.dict(RUN["main"].__globals__, {"judge": lambda *a: 2}), redirect_stderr(io.StringIO()) as err:
            self.assertEqual(RUN["main"](["judge", "f", "x.json", "o.json", "--model", "m"]), 1)
        self.assertIn("Label them by hand", err.getvalue())

    def test_scanner_refuses_to_run_without_its_parser(self):
        with mock.patch.dict("os.environ", {"ANTI_SLOP_AST": "1"}), \
                mock.patch("importlib.util.find_spec", return_value=None), \
                self.assertRaisesRegex(ValueError, "ast-grep-py"):
            RUN["scanner"](self.folder, self.folder / "s.json")

    def test_check_reports_failed_requests(self):
        out = self.folder / "m.json"
        out.write_text(json.dumps({"tool": "m", "findings": [], "stats": {"files": 59, "request_errors": 2}}))
        self.assertEqual(RUN["check"](out, 8, 59), ["2 failed requests"])
        module = RUN["main"].__globals__
        self.addCleanup(module.__setitem__, "rows", module["rows"])
        module["rows"] = lambda: [None] * 59
        with redirect_stdout(io.StringIO()) as printed:
            self.assertEqual(RUN["main"](["check", str(out), "--shards", "8"]), 1)
        self.assertIn("INCOMPLETE: 2 failed requests", printed.getvalue())
        out.write_text(json.dumps({"tool": "m", "findings": [], "stats": {"files": 59, "request_errors": 0}}))
        with redirect_stdout(io.StringIO()) as printed:
            self.assertEqual(RUN["main"](["check", str(out), "--shards", "8"]), 0)
        self.assertIn("Complete run.", printed.getvalue())

    def test_command_line_routes_each_step(self):
        module = RUN["main"].__globals__
        calls = []
        for name in ("fetch", "scanner", "model", "merge"):
            original = module[name]
            self.addCleanup(module.__setitem__, name, original)
            module[name] = lambda *args, name=name: calls.append(name)
        RUN["main"](["fetch", "f"])
        RUN["main"](["scanner", "f", "o"])
        RUN["main"](["model", "f", "o", "--model", "m", "--shard", "2/8"])
        RUN["main"](["merge", "o", "a", "b"])
        self.assertEqual(calls, ["fetch", "scanner", "model", "merge"])
        for shard in ("1/106", "106/106"):  # The GPU trial gives each case its own shard.
            RUN["main"](["model", "f", "o", "--model", "m", "--shard", shard])
        self.assertEqual(calls[4:], ["model", "model"])
        for shard in ("0/8", "1/1000"):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                RUN["main"](["model", "f", "o", "--model", "m", "--shard", shard])

    def test_merge_refuses_mixed_reviewers(self):
        first, second, other = (self.folder / name for name in ("a.json", "b.json", "c.json"))
        first.write_text(json.dumps({"tool": "m", "findings": [{"line": 1}], "stats": {"chunks": 2}}))
        second.write_text(json.dumps({"tool": "m", "findings": [{"line": 2}], "stats": {"chunks": 3}}))
        other.write_text(json.dumps({"tool": "n", "findings": []}))
        RUN["merge"](self.folder / "all.json", [first, second])
        merged = json.loads((self.folder / "all.json").read_text())
        self.assertEqual((len(merged["findings"]), merged["stats"]["chunks"]), (2, 5))
        with self.assertRaisesRegex(ValueError, "one reviewer"):
            RUN["merge"](self.folder / "all.json", [first, other])
        with self.assertRaisesRegex(ValueError, "do not record votes"):
            RUN["merge"](self.folder / "all.json", [first], 2)

    def test_merge_keeps_lines_that_enough_samples_agree_on(self):
        part = self.folder / "a.json"
        part.write_text(json.dumps({"tool": "m (recall, 1 of 3 samples)", "findings": [
            {"line": 1, "votes": 1}, {"line": 2, "votes": 2}, {"line": 3, "votes": 3}]}))
        RUN["main"](["merge", str(self.folder / "two.json"), str(part), "--votes", "2"])
        merged = json.loads((self.folder / "two.json").read_text())
        self.assertEqual([f["line"] for f in merged["findings"]], [2, 3])
        self.assertEqual(merged["tool"], "m (recall, 1 of 3 samples), kept at 2 or more votes")


class ProductBatches(unittest.TestCase):
    def test_product_mode_sends_hunks_as_the_free_review_does(self):
        header = "--- a/x.py\n+++ b/x.py\n"
        small = [header + f"@@ -{n},1 +{n},1 @@\n-a = {n}\n+a = {n + 1}\n" for n in range(1, 21)]
        groups = RUN["product_batches"](small)
        # Small hunks: one request, cut at the review's 16 hunks.
        self.assertEqual([len(g) for g in groups], [16])
        self.assertEqual(groups[0], small[:16])
        big = [header + f"@@ -{n},1 +{n},1 @@\n+" + "x" * 5000 + "\n" for n in range(1, 9)]
        groups = RUN["product_batches"](big)
        # About 5 KiB each: two to a 12 KiB request, and nothing past 32 KiB in all.
        self.assertEqual([len(g) for g in groups], [2, 2, 2])
        self.assertEqual(sum(groups, []), big[:6])
        # The requests carry the same items as before, numbered from one in each request.
        requests = RUN["requests"]
        with mock.patch.dict(requests.__globals__, change=lambda folder, row, context: "".join(big),
                             hunks=RUN["hunks"]):
            labels = [label for label, _ in requests("f", {"path": "x.py"}, "diff", 3, 16)]
            self.assertEqual(labels, ["hunks 1-2", "hunks 3-4", "hunks 5-6"])
            labels = [label for label, _ in requests("f", {"path": "x.py"}, "diff", 3, 8)]
            self.assertEqual(labels, ["hunks 1-8"])


if __name__ == "__main__":
    unittest.main()
