# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise exact reversal advice using real local Git and bounded metadata doubles."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scorer import slop_score
from scorer import verify_history as history

BASE, PARENT, ROOT, OLD, NEW = (ch * 40 for ch in "abcde")
SOURCE = "src/subtotal.ts"
TEST = "tests/subtotal.spec.ts"
CHANGES = {SOURCE: (NEW, OLD)}


def entry(path, old=OLD, new=NEW, mode="100644"):
    return f":{mode} {mode} {old} {new} M\0{path}\0"


def metadata(raw, commits=f"{BASE} {PARENT}\n{PARENT}\n", shallow=False):
    def git(command, *args):
        if command == "rev-list":
            return commits
        if command == "rev-parse":
            return f"{str(shallow).lower()}\n"
        if command == "diff-tree":
            return raw
        raise AssertionError(command)
    return git


class LocalHistory(unittest.TestCase):
    def test_exact_reversal_with_an_added_test_across_unrelated_work(self):
        with tempfile.TemporaryDirectory() as folder:
            cwd = Path(folder)

            def git(*args):
                return slop_score._git(["-c", "user.name=test", "-c", "user.email=test@example.invalid",
                                        "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
                                        "-c", "core.autocrlf=false", *args], cwd)

            def commit():
                git("add", "--all")
                git("commit", "-qm", "unrelated private message")
                return git("rev-parse", "HEAD").strip()

            git("init", "--quiet")
            path = cwd / "total fee.py"
            path.write_text("private_input = 3\n", encoding="utf-8")
            commit()
            old = git("rev-parse", "HEAD:total fee.py").strip()
            path.write_text("private_input = 5\n", encoding="utf-8")
            (cwd / "test_fee.py").write_text("new_example = 1\n", encoding="utf-8")
            fix = commit()
            new = git("rev-parse", "HEAD:total fee.py").strip()
            (cwd / "notes.md").write_text("Unrelated\n", encoding="utf-8")
            base = commit()
            commands = []

            def read(*args):
                commands.append(args)
                return git(*args)

            result = history.review(base, {path.name: (new, old)}, read)
            self.assertEqual(result, {"examined": 2, "limited": False,
                                      "matches": [{"file": path.name, "commit": fix, "test": "test_fee.py"}]})
            self.assertNotIn("private", json.dumps(result))
            self.assertEqual([args[0] for args in commands], ["rev-list", "rev-parse", "diff-tree", "diff-tree"])
            self.assertIn("--first-parent", commands[0])
            self.assertIn("--max-count=32", commands[0])
            for args in commands[2:]:
                self.assertIn("--no-ext-diff", args)
                self.assertIn("--no-textconv", args)
                self.assertIn("--no-renames", args)
                self.assertIn("--raw", args)
                self.assertNotIn(path.name, args)

    def test_negative_cases(self):
        for raw in ("", entry(SOURCE), entry(TEST), entry(SOURCE) + entry("tests/data.json"),
                    entry(SOURCE) + entry(TEST, mode="120000"), entry(SOURCE, mode="120000") + entry(TEST),
                    entry(SOURCE) + entry(TEST, OLD, OLD), entry("lib/subtotal.ts") + entry(TEST),
                    entry(SOURCE, NEW, OLD) + entry(TEST), entry(SOURCE, ROOT, NEW) + entry(TEST),
                    entry(SOURCE, OLD, ROOT) + entry(TEST), entry(TEST) + entry("tests/retry.ts"),
                    entry(SOURCE) + entry("tests/a.ts") + entry("tests/b.ts")):
            result = history.review(BASE, {**CHANGES, TEST: (NEW, OLD)}, metadata(raw))
            self.assertEqual(result, {"examined": 1, "limited": False, "matches": []}, raw)

    def test_matching_name_takes_precedence_and_latest_commit_wins(self):
        commits = f"{BASE} {PARENT}\n{PARENT} {ROOT}\n{ROOT}\n"
        raw = entry("src/Price.java") + entry("src/PriceTest.java") + entry("tests/random.java")
        result = history.review(BASE, {"src/Price.java": (NEW, OLD)}, metadata(raw, commits))
        self.assertEqual(result["matches"], [{"file": "src/Price.java", "commit": BASE, "test": "src/PriceTest.java"}])
        self.assertEqual(result["examined"], 2)

    def test_rank_whole_tokens_before_paths_and_never_resolve_ties_by_order(self):
        path = "packages/payments/src/fee.js"
        near = "packages/payments/test/subscription.test.js"
        far = "packages/orders/test/coffee.test.js"
        scenario = "packages/orders/test-fee-integer.js"
        exact = "tests/fee.spec.js"

        def pick(*tests):
            raw = entry(path) + "".join(entry(name) for name in tests)
            result = history.review(BASE, {path: (NEW, OLD)}, metadata(raw))
            return [match["test"] for match in result["matches"]]

        self.assertEqual(pick(near, far), [near])
        self.assertEqual(pick(far, near), [near])
        self.assertEqual(pick(near, far, scenario), [scenario])
        self.assertEqual(pick(near, scenario, exact), [exact])
        self.assertEqual(pick(near, far, "packages/payments/test/second.test.js"), [])
        self.assertEqual(pick(scenario, "packages/catalog/tests/old_fee_limit.py"), [])
        self.assertEqual(pick(far, "other/tests/random.js", scenario, "tests/FeeTest.java"), ["tests/FeeTest.java"])
        self.assertEqual(pick(near, far, "packages/payments/src/fee.test.js", exact),
                         ["packages/payments/src/fee.test.js"])

    def test_test_prefixes_rank_exact_stems_equally_in_either_order(self):
        path = "src/fee.js"
        hyphen = "tests/test-fee.js"
        underscore = "tests/test_fee.js"
        variant = "tests/test-fee-integer.js"
        for first, second, expected in ((hyphen, variant, [hyphen]),
                                        (underscore, variant, [underscore]),
                                        (hyphen, underscore, [])):
            for left, right in ((first, second), (second, first)):
                with self.subTest(left=left, right=right):
                    raw = entry(path) + entry(left) + entry(right)
                    result = history.review(BASE, {path: (NEW, OLD)}, metadata(raw))
                    self.assertEqual([match["test"] for match in result["matches"]], expected)
                    self.assertFalse(history.review(BASE, {path: (OLD, NEW)}, metadata(raw))["matches"])

    def test_exclude_test_inputs_even_with_matching_stems(self):
        for folder in ("fixture", "fixtures", "__fixtures__", "Mock", "__mocks__", "snapshot", "__snapshots__"):
            raw = entry(SOURCE) + entry(f"tests/{folder}/subtotal.ts")
            self.assertFalse(history.review(BASE, CHANGES, metadata(raw))["matches"])
            raw += entry("tests/payment.ts")
            self.assertEqual(history.review(BASE, CHANGES, metadata(raw))["matches"][0]["test"], "tests/payment.ts")

    def test_skip_merge_and_root_and_report_incomplete_history(self):
        raw = entry(SOURCE) + entry(TEST)
        commits = f"{BASE} {PARENT} {ROOT}\n{PARENT}\n"
        result = history.review(BASE, CHANGES, metadata(raw, commits))
        self.assertEqual(result, {"examined": 0, "limited": False, "matches": []})
        for read in (metadata(raw, shallow=True), metadata(raw, f"{BASE} {PARENT}\n")):
            result = history.review(BASE, CHANGES, read)
            self.assertTrue(result["limited"])
            self.assertEqual(result["examined"], 1)
            self.assertEqual(result["matches"][0]["test"], TEST)

    def test_malformed_or_oversized_metadata_does_not_produce_matches(self):
        good = entry(SOURCE) + entry(TEST)
        for raw in (good[:-1], good + "extra\0", good + entry(SOURCE), good + entry("../test_other.py"),
                    good + entry("tests/x.ts", new="0" * 40), good.replace(OLD, "bad"),
                    good + entry("tests/\udcff.ts")):
            self.assertEqual(history.review(BASE, CHANGES, metadata(raw)),
                             {"examined": 0, "limited": True, "matches": []})
        with patch.object(history, "MAX_ASSOCIATIONS", 1):
            self.assertTrue(history.review(BASE, CHANGES, metadata(good + entry("test_fee.ts")))["limited"])
        for limit in ("MAX_BYTES", "MAX_PATHS"):
            with patch.object(history, limit, 1):
                self.assertTrue(history.review(BASE, CHANGES, metadata(good))["limited"])

    def test_invalid_commit_chains_and_read_failures_are_explicit(self):
        def broken(*args):
            raise slop_score.GitError("private message")
        self.assertEqual(history.review(BASE, {}, broken), {"examined": 0, "limited": False, "matches": []})
        for commits in ("", f"{BASE} wrong\n", f"{BASE} {BASE}\n{BASE}\n", f"{BASE} {PARENT}\n{ROOT}\n",
                        f"{ROOT}\n", f"{BASE}\n" * 33):
            self.assertTrue(history.review(BASE, CHANGES, metadata("", commits))["limited"])
        for base in (BASE, "--all"):
            self.assertEqual(history.review(base, CHANGES, broken), {"examined": 0, "limited": True, "matches": []})
