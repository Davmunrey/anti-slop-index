# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the Qodo conversion without a network or the dataset."""
import hashlib
import http.client
import json
import runpy
import sys
import tempfile
import unittest
import urllib.error
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from unittest import mock

from scorer import review_bench

FOLDER = Path(__file__).resolve().parent.parent / "evals/results/2026-12-24-qodo"
CONVERT = runpy.run_path(str(FOLDER / "convert.py"))
with mock.patch.object(sys, "path", [str(FOLDER), *sys.path]):
    CHECK = runpy.run_path(str(FOLDER / "check.py"))
sys.modules.pop("convert", None)
convert, misfit = CONVERT["convert"], CHECK["misfit"]

# Freeze the published labels and commits. A changed file is a different benchmark.
DIGESTS = {
    "truth.json": "8dac780d70c0465da6be112b323a784bdec3da66d4da93cc3b1b1c0dc3990852",
    "truth-bugs.json": "f49742a713b21737c64ed8d26e94e3424b76e3d9bf95def576bfd2192248cbf6",
    "pins.json": "aad8065593f4b2eab4cab1bf5ece47f223756a3bfb9fb6e9c78e455ff8af4920",
}


def issue(path="a.py", start=3, end=4, rule="", code="total = price"):
    return {"title": "a title", "description": "a description", "problematic_code_snippet": code,
            "file_path": path, "start_line": start, "end_line": end, "rule_name": rule}


def line(*issues, url="https://github.com/example/shop/pull/7"):
    return json.dumps({"repo": "shop", "pr_url_to_review": url, "issues": issues, "num_of_issues": len(issues)})


@contextmanager
def pinned(text, excluded=("example/shop#7:2",)):
    """A folder with a dataset and the pins that describe it."""
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        source = folder / "in.jsonl"
        source.write_bytes(text.encode())
        (folder / "pins.json").write_text(json.dumps({
            "sha256": hashlib.sha256(text.encode()).hexdigest(), "heads": {"example/shop#7": "a" * 40},
            "excluded": {k: "file not in the pull request head" for k in excluded}}), encoding="utf-8")
        yield folder, source


class Convert(unittest.TestCase):
    def test_keeps_only_the_location(self):
        self.assertEqual(convert(line(issue()))[0], [
            {"id": "example/shop#7:1", "case": "example/shop#7", "file": "a.py", "lines": [3, 4]}])

    def test_splits_bugs_from_rules(self):
        text = line(issue(), issue(rule="Use yarn"))
        for kind, ending in (("bugs", "1"), ("rules", "2")):
            self.assertEqual([d["id"][-1] for d in convert(text, kind)[0]], [ending])

    def test_counts_labels_it_cannot_place(self):
        text = line(issue(path=""), issue(path="../x"), issue(start=None), issue(start=9), issue(end=5000), issue())
        defects, counts = convert(text, excluded={"example/shop#7:6": "moved"})
        self.assertEqual(defects, [])
        self.assertEqual(counts["skipped"],
                         {"moved": 1, "no file": 1, "no line range": 2, "range too long": 1, "unsafe path": 1})

    def test_refuses_an_unknown_shape(self):
        for text in (line(url="https://example.com/x"), line(issue()) + "\n" + line(issue()), '{"issues": []}'):
            with self.assertRaises(ValueError):
                convert(text)

    def test_writes_the_pinned_dataset_without_its_text(self):
        with pinned(line(issue(), issue())) as (folder, source), redirect_stdout(StringIO()):
            target = folder / "out.json"
            with mock.patch.dict(CONVERT["main"].__globals__, HERE=folder):
                self.assertEqual(CONVERT["main"]([str(source), str(target)]), 0)
            text = target.read_text(encoding="utf-8")
        self.assertEqual([d["id"] for d in json.loads(text)["defects"]], ["example/shop#7:1"])
        for private in ("a title", "a description", "price"):
            self.assertNotIn(private, text)

    def test_refuses_an_oversized_dataset(self):
        with pinned(line(issue())) as (folder, source), redirect_stderr(StringIO()) as shown, \
                mock.patch.dict(CONVERT["main"].__globals__, HERE=folder, MAX_BYTES=5):
            self.assertEqual(CONVERT["main"]([str(source), str(folder / "out.json")]), 2)
        self.assertIn("larger", shown.getvalue())

    def test_refuses_malformed_issues_and_counts(self):
        self.assertEqual(convert(line("text"))[1]["skipped"], {"malformed": 1})
        row = json.loads(line(issue()))
        with self.assertRaises(ValueError):
            convert(json.dumps(dict(row, num_of_issues=9)) + "\n\n")

    def test_refuses_another_dataset(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stderr(StringIO()) as shown:
            source, target = Path(folder, "in.jsonl"), Path(folder, "out.json")
            source.write_text(line(issue()), encoding="utf-8")
            self.assertEqual(CONVERT["main"]([str(source), str(target)]), 2)
            self.assertFalse(target.exists())
        self.assertIn("not the file", shown.getvalue())


class Misfit(unittest.TestCase):
    SOURCE = "\n".join(["# one", "# two", "total = price", "return total"] + ["# more"] * 20)

    def test_accepts_code_at_or_near_the_label(self):
        self.assertIsNone(misfit(self.SOURCE, issue()))
        self.assertIsNone(misfit(self.SOURCE, issue(start=6, end=6)))
        for quoted in ("+  total  =  price", "3: total = price", "3| total = price"):
            self.assertIsNone(misfit(self.SOURCE, issue(code=quoted)))

    def test_reports_each_reason(self):
        self.assertIn("not in the pull request", misfit(None, issue()))
        self.assertIn("past the end", misfit(self.SOURCE, issue(end=99)))
        self.assertIn("not at the labelled", misfit(self.SOURCE, issue(start=7, end=7)))


class Reply(BytesIO):
    def __init__(self, data, size=None):
        super().__init__(data)
        self.headers = {} if size is None else {"Content-Length": str(size)}


class Check(unittest.TestCase):
    TEXT = line(issue(), issue(path="gone file.py"), issue(path=""))

    def setUp(self):
        self.urls = []

    def opener(self, url, timeout):
        self.urls.append(url)
        if "gone" in url:
            raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
        return Reply(Misfit.SOURCE.encode(), len(Misfit.SOURCE.encode()))

    def run_check(self, text=TEXT, opener=None, **pins):
        with pinned(text, **pins) as (folder, source), redirect_stdout(StringIO()) as shown, \
                mock.patch.dict(CHECK["main"].__globals__, HERE=folder):
            return CHECK["main"]([str(source)], opener or self.opener), shown.getvalue()

    def test_reads_pinned_commits_and_agrees_with_the_pins(self):
        status, shown = self.run_check()
        self.assertEqual((status, shown), (0, "1 labels do not fit, 0 differ from pins.json\n"))
        base = "https://raw.githubusercontent.com/example/shop/" + "a" * 40
        self.assertEqual(sorted(self.urls), [base + "/a.py", base + "/gone%20file.py"])

    def test_reports_a_label_the_pins_do_not_name(self):
        status, shown = self.run_check(excluded=())
        self.assertEqual(status, 1)
        self.assertIn("example/shop#7:2: file not in the pull request head, but pins.json says it fits", shown)

    def test_a_failed_or_oversized_download_is_never_a_verdict(self):
        def broken(url, timeout):
            raise urllib.error.HTTPError(url, 500, "Error", None, None)
        with redirect_stderr(StringIO()) as shown:
            self.assertEqual(self.run_check(opener=broken), (2, ""))
            with mock.patch.dict(CHECK["main"].__globals__, MAX_FILE=3):
                self.assertEqual(self.run_check(), (2, ""))
            self.assertEqual(CHECK["main"](["missing.jsonl"], self.opener), 2)
        self.assertIn("HTTP Error 500", shown.getvalue())
        self.assertIn("larger than expected", shown.getvalue())

    def test_a_download_that_was_cut_off_is_never_a_verdict(self):
        def cut(url, timeout):
            raise http.client.IncompleteRead(b"")
        for opener in (cut, lambda url, timeout: Reply(b"short", 1000)):
            with redirect_stderr(StringIO()) as shown:
                self.assertEqual(self.run_check(opener=opener), (2, ""))
            self.assertIn("was cut off", shown.getvalue())

    def test_refuses_another_dataset(self):
        with pinned(self.TEXT) as (folder, source), redirect_stderr(StringIO()):
            source.write_text(line(issue()), encoding="utf-8")
            with mock.patch.dict(CHECK["main"].__globals__, HERE=folder):
                self.assertEqual(CHECK["main"]([str(source)], self.opener), 2)
        self.assertEqual(self.urls, [])


class Published(unittest.TestCase):
    def test_the_labels_are_frozen_and_bugs_are_a_subset(self):
        defects = {}
        for name, digest in DIGESTS.items():
            raw = (FOLDER / name).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest, name)
            defects[name] = json.loads(raw).get("defects")
        self.assertTrue(all(d in defects["truth.json"] for d in defects["truth-bugs.json"]))

    def test_the_bench_scores_both_files(self):
        pins = json.loads((FOLDER / "pins.json").read_text(encoding="utf-8"))
        for name, total in (("truth.json", 508), ("truth-bugs.json", 273)):
            truth = json.loads((FOLDER / name).read_text(encoding="utf-8"))
            defects = review_bench.load_truth(truth)
            self.assertEqual(len(defects), total)
            self.assertEqual({d["case"] for d in defects}, set(pins["heads"]))
            self.assertFalse({d["id"] for d in defects} & set(pins["excluded"]))
            self.assertEqual(truth["source"]["sha256"], pins["sha256"])
            self.assertTrue(all(set(d) == {"id", "case", "file", "lines"} for d in truth["defects"]))
            with tempfile.TemporaryDirectory() as folder, redirect_stdout(StringIO()) as shown:
                findings = Path(folder, "found.json")
                findings.write_text(json.dumps({"tool": "exact", "findings": [
                    {"case": d["case"], "file": d["file"], "line": d["lines"][0], "end_line": d["lines"][-1]}
                    for d in defects]}), encoding="utf-8")
                self.assertEqual(review_bench.main([str(FOLDER / name), str(findings), "--json"]), 0)
            self.assertEqual(json.loads(shown.getvalue())["reports"][0]["detected"], total)


if __name__ == "__main__":
    unittest.main()
