# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify input witnesses, abstention and reporting without running any sample."""
import ast
import json
import os
import unittest
from unittest.mock import patch

from scorer import pr_comment, verify, verify_recursion


def witness(code):
    return [values for _, values in verify_recursion.inspect_recursion(ast.parse(code))]


class RecursiveCalls(unittest.TestCase):
    def test_integer_arguments_and_branch_paths(self):
        src = ("def drain(a: int, b: int):\n"
               "    if b == 0: return a\n"
               "    return drain(a % b, b)")
        self.assertEqual(witness(src), [(1, 2)])
        self.assertEqual(witness(src.replace("a % b, b", "b, a % b")), [])
        halving = ("def count(n, /):\n"
                   "    if n == 0: return 0\n"
                   "    half = (n + 1) // 2\n"
                   "    if n > 0: return count(half)")
        self.assertEqual(witness(halving), [(1,)])
        self.assertEqual(witness(halving.replace("n == 0", "n <= 1")), [])
        self.assertEqual(witness("def f(x): return f(x - (x % 2))"), [(2,)])
        self.assertEqual(witness("def f(x): return f(x * 2)"), [(0,)])

    def test_safe_paths_and_ambiguous_dispatch(self):
        for body in ("return f(x - 1)", "return f(y)", "return f(1 % 0)", "return f(1 / x)",
                     "if x: return f(x)", "return f(x * 999999 + 1000000)",
                     "return f((x > 0) + 1)", "return f(x > 0)", "x = 2; return f(x)", "return f(x=1)", "return f()",
                     "return f(helper(x))", "do_work(); return f(x)", "return f(x, 2)",
                     "yield f(x)", "return f(None)", "return g(x)", "return f('input')"):
            self.assertEqual(witness("def f(x):\n    " + body), [], body)
        for signature in ("x: str", "x, *rest", "x, *, flag", "x, y, z, j, k"):
            self.assertEqual(witness("def f(" + signature + "): return f(x)"), [])
        for prefix in ("@decorate\n", "from source import *\n", "f = unknown\n"):
            self.assertEqual(witness(prefix + "def f(x): return f(x)"), [])

    def test_pr_reports_only_the_synthetic_values(self):
        src = "def private_name(été):\n    if été == 2: return private_name(été)"
        calls = verify.ReviewInputs()
        with patch.object(verify, "check_python", return_value=[]):
            item = verify.check_input("calc.py", src.encode(), calls)
        calls.finish([item])
        note, = item["advice"]
        self.assertEqual((note["line"], note["column"]), (2, src.splitlines()[1].index("private_name") + 1))
        self.assertNotIn("private_name", json.dumps(item))
        review = {"files": [item], "sha": "c" * 40, "removed": 0, "unscanned": 0}
        self.assertFalse(pr_comment.needs_review(review))
        self.assertIn("Test arguments (2)", pr_comment.render(review, 8))
        self.assertEqual(note["rule"], "RECURSE001")


SAMPLES = {
    "java": "class Worker { static int step(int x, int y){if(y==0)return x;return step(x%y,y);} }",
    "go": "package t\nfunc step(x int,y int) int {if y==0 {return x};return step(x%y,y)}",
    "cs": "class Worker { static int step(int x,int y){if(y==0)return x;return step(x%y,y);} }",
    "ts": "function step(x:number,y:number):number {if(y===0)return x;return step(x%y,y)}",
    "js": "function step(x,y){if(y===0)return x;else return step(x%y,y)}",
}


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class ParsedCalls(unittest.TestCase):
    def inspect(self, language, code):
        with patch.object(verify, "check_js", return_value=[]):
            return verify.review_bytes("file." + language, code.encode())

    def notes(self, language, code):
        return [d for d in self.inspect(language, code).get("advice", []) if d["rule"] == "RECURSE001"]

    def test_cross_language_fixed_points(self):
        for language, code in SAMPLES.items():
            with self.subTest(language=language):
                item, = self.notes(language, code)
                self.assertIn("Test arguments (1, 2)", item["fix"])
                self.assertEqual(item["line"], len(code.splitlines()))
                self.assertEqual(self.notes(language, code.replace("x%y,y", "y,x%y")), [])

    def test_half_open_search(self):
        src = ("class Search { static int next(int[] a, int x, int lo, int hi) {\n"
               " if (lo >= hi) return 0;\n"
               " int middle = lo + (hi - lo) / 2;\n"
               " if (a[middle] < x) return next(a,x,middle,hi);\n"
               " return next(a,x,lo,middle); } }")
        item, = self.notes("java", src)
        self.assertEqual(item["line"], 4)
        self.assertIn("singleton array containing 0, 1, 0, 1", item["fix"])
        for change in ("middle+1", "other()", "middle << 1"):
            self.assertEqual(self.notes("java", src.replace("middle,hi", change + ",hi")), [])
        self.assertEqual(self.notes("java", src.replace("int middle", "long middle")), [])
        self.assertEqual(self.notes("java", src.replace("a[middle]", "a[9]")), [])

    def test_abstain_on_ambiguous_effects_and_limit_the_report(self):
        for lang, old, new in (("js", "x,y", "step,y"), ("ts", "x:number", "x:string"),
                               ("java", "return step", "return Other.step"), ("cs", "x%y,y", "ref x,y"),
                               ("js", "x%y", "x/y"), ("js", "return step", "x++; return step"),
                               ("go", "func step", "type int float32\nfunc step"),
                               ("js", "x%y", "x + 9999999"), ("js", "x%y", "x|y")):
            self.assertEqual(self.notes(lang, SAMPLES[lang].replace(old, new)), [])
        self.assertEqual(self.notes("js", SAMPLES["js"] * 2), [])
        self.assertEqual(self.notes("js", SAMPLES["js"].replace("else", "else" + " " * 4096)), [])
        code = "\n".join(SAMPLES["ts"].replace("step", f"step{i}") for i in range(12))
        result = self.inspect("ts", code)
        self.assertTrue(result["calls_limited"])
        self.assertEqual(len(result["advice"]), 10)
