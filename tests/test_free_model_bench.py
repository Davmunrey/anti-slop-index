# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the free model benchmark without a network or a model."""
import io
import json
import runpy
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN = runpy.run_path(str(ROOT / "evals/results/2026-12-13-free-model/run.py"))
SOURCE = b"export function last(items) {\n  return items[items.length]\n}\n"


def row(data=SOURCE, path="src/last.js"):
    return {"repo": "example/demo", "commit": "a" * 40, "parent": "b" * 40, "before": RUN["blob_id"](data),
            "path": path, "lines": [2], "case": "example/demo@aaaaaaaaaaaa", "manifest": "x"}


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
        with tempfile.NamedTemporaryFile() as handle:
            handle.write(SOURCE)
            handle.flush()
            expected = subprocess.run(["git", "hash-object", handle.name], capture_output=True, text=True,
                                      check=True).stdout.strip()
        self.assertEqual(RUN["blob_id"](SOURCE), expected)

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
            return Reply(SOURCE)

        RUN["fetch"](self.folder, opener)
        self.assertEqual(urls, ["https://raw.githubusercontent.com/example/demo/" + "b" * 40 + "/src/last.js"])
        self.assertEqual(RUN["read"](self.folder, self.row), SOURCE)
        truth = json.loads((self.folder / "truth.json").read_text())["defects"]
        self.assertEqual(len(truth), 59)
        RUN["fetch"](self.folder, opener)
        self.assertEqual(len(urls), 1)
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
                                 "max_tokens": 2048, "json_mode": True, "no_think": True})
        out = self.folder / "model.json"
        progress = io.StringIO()
        with redirect_stderr(progress):
            RUN["model"](self.folder, out, args, request=request)
        self.assertIn("kept 1 dropped 1", progress.getvalue())
        data = json.loads(out.read_text())
        self.assertEqual(data["tool"], "qwen3:8b via ollama")
        self.assertEqual([(f["line"], f["case"]) for f in data["findings"]], [(2, self.row["case"])])
        self.assertEqual((data["stats"]["rejected"], data["stats"]["errors"], data["stats"]["prompt_tokens"]),
                         (1, 0, 10))
        self.assertEqual(bodies[0]["response_format"], {"type": "json_object"})
        self.assertEqual(bodies[0]["reasoning_effort"], "none")
        self.assertIn('"first_line":1', bodies[0]["messages"][1]["content"])
        with redirect_stderr(progress):
            RUN["model"](self.folder, out, args, request=request)
        self.assertEqual(json.loads(out.read_text())["stats"]["errors"], 1)

    def test_scanner_reviews_whole_files_without_labels(self):
        self.row = row(b"def ratio(a, b):\n    return a / b\n", "src/ratio.py")
        target = RUN["local"](self.folder, self.row)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"def ratio(a, b):\n    return a / b\n")
        out = self.folder / "scanner.json"
        RUN["scanner"](self.folder, out)
        data = json.loads(out.read_text())
        self.assertEqual((data["tool"], data["stats"]["files"]), ("anti-slop scanner", 1))
        self.assertTrue(all(f["case"] == self.row["case"] and f["line"] > 0 for f in data["findings"]))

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


if __name__ == "__main__":
    unittest.main()
