# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Manual Linux benchmark. Run python3 tests/compare_stress.py with Git and Ruff on PATH.

Each comparison runs in a fresh process. Times exclude fixture generation.
Peak RSS covers the Python CLI alone, excluding Git and Ruff subprocesses.
"""
import json
import multiprocessing
import os
import shutil
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


def run_cli(repo, output, base, left, right):
    import resource

    from scorer.web import code_main

    resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
    resource.setrlimit(resource.RLIMIT_CPU, (45, 45))
    os.chdir(repo)
    with output.open("w", encoding="utf-8") as stream, redirect_stdout(stream):
        code = code_main(["compare", "--json", "--base", base, "--head", left, "--against", right])
        print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    sys.exit(code)


class CompareStress(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "repo"
        self.repo.mkdir()
        self.output = Path(temp.name) / "result"
        env = patch.dict(os.environ, PATH=os.environ["PATH"], HOME=temp.name, GIT_CONFIG_NOSYSTEM="1",
                         PYTHONDONTWRITEBYTECODE="1", clear=True)
        env.start()
        self.addCleanup(env.stop)
        if not shutil.which("git") or not shutil.which("ruff"):
            self.fail("Git and Ruff must be installed on PATH.")
        self.git("init", "--object-format=sha1", "-q")

    def git(self, *args):
        from scorer.slop_score import _git

        return _git(["-c", "user.name=Load test", "-c", "user.email=test@example.invalid", *args], self.repo).strip()

    def commit(self, files, parent=None):
        for path in self.repo.iterdir():
            if path.name != ".git" and path.name not in files:
                path.unlink()
        for name, data in files.items():
            (self.repo / name).write_bytes(data)
        self.git("add", "--all")
        return self.git("commit-tree", self.git("write-tree"), "-m", "fixture", *(["-p", parent] if parent else []))

    def compare(self, label, base, left, right, status):
        self.output.unlink(missing_ok=True)
        process = multiprocessing.get_context("spawn").Process(
            target=run_cli, args=(self.repo, self.output, base, left, right))
        start = time.monotonic()
        process.start()
        process.join(60)
        if process.is_alive():
            process.kill()
            process.join()
            self.fail(f"{label} timed out")
        elapsed = time.monotonic() - start
        code = process.exitcode
        process.close()
        self.assertIn(code, (0, 1, 2))
        raw, rss = self.output.read_bytes().splitlines()
        report = json.loads(raw)
        print(f"{label}: {elapsed:.3f}s, {int(rss) / 1024:.1f} MiB peak RSS, "
              f"{len(raw)} JSON bytes, {report['status']} (exit {code})", flush=True)
        self.assertEqual((report["status"], code), (status, {"incomplete": 2, "findings": 1}.get(status, 0)))
        self.assertEqual(report["base"], base)
        return report

    def test_compare(self):
        empty = self.commit({})
        config = b'{"units":1}\n'
        updated = b'{"units":2}\n'
        files = {f"config{i:03}.json": config for i in range(464)}
        base = self.commit(files, empty)
        block = b"".join(f"remaining_units_{i} = available_units_{i} = {i}\n".encode() for i in range(12))
        common = {name: updated for name in files}
        common.update({f"calc{i:03}.py": block for i in range(32)})
        left = common | {f"left{i}.json": config for i in range(16)}
        right = common | {f"right{i}.json": config for i in range(16)}
        for i in range(232):
            right[f"config{i:03}.json"] = f'{{"units":{i + 3}}}\n'.encode()

        extra = {f"zone{i:04}.json": config for i in range(3584)}
        broken = b'{"units":}\n'
        large = self.compare("4096 paths per side", base, self.commit(left | extra | {"left0.json": broken}, base),
                             self.commit(right | extra, base), "incomplete")
        self.assertEqual(len(large["paths"]["unknown"]), 32)
        self.assertFalse(large["paths"]["left_only"] or large["paths"]["right_only"])
        self.assertEqual(large["left"]["finding_count"], 1)
        full = self.compare("512 paths per side", base, self.commit(left, base), self.commit(right, base), "passed")
        self.assertEqual(len(full["paths"]["left_only"]), 16)
        self.assertEqual(len(full["paths"]["right_only"]), 16)
        for report, skipped in ((large, 3584), (full, 0)):
            self.assertEqual(len(report["paths"]["shared_different"]), 232)
            self.assertEqual(len(report["paths"]["shared_same"]), 264)
            for side in ("left", "right"):
                review = report[side]
                self.assertEqual((len(review["files"]), review["unscanned"]), (512, skipped))
                duplicates = [note for f in review["files"] for note in f.get("advice", []) if note["rule"] == "DUP001"]
                self.assertEqual(len(duplicates), 31)

        neighbors = {f"util{i}.py": block for i in range(544)}
        before = self.commit(neighbors, empty)
        after = self.commit(neighbors | {"entry.py": b"units = 1\n"}, before)
        context = self.compare("544 neighbors", before, after, after, "limited")["left"]["context"]
        self.assertEqual((context["read"], context["eligible"]), (512, 544))

        # A repeated object must still count against the budget once per path.
        data = b'["' + b"x" * (2 * 1024**2 - 5) + b'"]\n'
        exact = {f"item{i}.json": data for i in range(16)}
        above = exact | {"more.json": config, "big.json": data + b"\n"}
        budget = self.compare("32 MiB vs over budget", empty, self.commit(exact, empty),
                              self.commit(above, empty), "incomplete")
        self.assertEqual(budget["left"]["status"], "passed")
        self.assertEqual([f["file"] for f in budget["right"]["files"] if f["status"] == "incomplete"],
                         ["big.json", "more.json"])

        one = self.commit({"item.json": config}, empty)
        two = self.commit({"item.json": updated}, empty)
        bad = self.commit({"item.json": broken}, empty)
        flagged = self.compare("one JSON error", empty, bad, two, "findings")
        self.assertEqual(flagged["left"]["files"][0]["findings"][0]["rule"], "json-invalid-syntax")
        small = self.compare("one path per side", empty, one, two, "passed")
        self.assertEqual(small["paths"]["shared_different"], ["item.json"])


if __name__ == "__main__":
    if len(sys.argv) != 1 or sys.platform != "linux":
        sys.exit("Run on Linux without arguments.")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    unittest.main()
