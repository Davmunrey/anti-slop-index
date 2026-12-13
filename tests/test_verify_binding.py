# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Binding diagnostics and a comparison with Python's own argument handling."""
import ast
import inspect
import itertools
import textwrap
import unittest

from scorer.verify_binding import mismatch, signature


def check(params, count, *names):
    function = ast.parse(f"def example({params}): pass").body[0]
    return mismatch(signature(function.args), count, names)


class Binding(unittest.TestCase):
    def test_definite_mismatch_reports_a_stable_rule_and_private_guidance(self):
        examples = [
            ("", 1, (), "PY-CALL001"),
            ("*, hidden", 1, (), "PY-CALL001"),
            ("hidden, other", 0, ("other",), "PY-CALL002"),
            ("hidden, /, **extras", 0, ("hidden",), "PY-CALL002"),
            ("*items, hidden, **extras", 0, ("other",), "PY-CALL002"),
            ("hidden, /", 0, ("hidden",), "PY-CALL003"),
            ("hidden=1, /", 1, ("hidden",), "PY-CALL003"),
            ("hidden, **extras", 1, ("hidden",), "PY-CALL004"),
            ("**extras", 0, ("hidden", "hidden"), "PY-CALL004"),
            ("hidden=1", 0, ("other",), "PY-CALL005"),
            ("*hidden", 0, ("hidden",), "PY-CALL005"),
        ]
        for params, count, names, expected in examples:
            with self.subTest(params=params, count=count, names=names):
                rule, problem, fix = check(params, count, *names)
                self.assertEqual(rule, expected)
                self.assertTrue(problem and fix)
                self.assertNotIn("hidden", problem + fix)
                self.assertNotIn("other", problem + fix)
        self.assertIn("keyword-only", check("*, hidden", 0)[1])

    def test_defaults_apply_to_the_trailing_slots_without_evaluation(self):
        params = "a, b=unavailable(), /, c=None, *, d, e=None"
        self.assertIsNone(check(params, 1, "d"))
        self.assertIsNone(check(params, 2, "c", "e", "d"))
        self.assertIsNone(check("a, /, **kwargs", 1, "a"))
        self.assertIsNone(check("a=1, /, **kwargs", 0, "a"))
        self.assertIsNone(check("a, b, *items, c, **extra", 5, "c", "extra", "items"))

    def test_agrees_with_python_for_mixed_signatures_and_keyword_subsets(self):
        def fixed(a, /, b, c=0, *, d, e=None):
            pass

        def flexible(a, /, b=0, *values, d, **extra):
            pass

        def named(*, d, e=None):
            pass

        for function in (fixed, flexible, named):
            definition = ast.parse(textwrap.dedent(inspect.getsource(function))).body[0]
            sig = signature(definition.args)
            for count, size in itertools.product(range(5), range(7)):
                for names in itertools.combinations("abcdef", size):
                    try:
                        function(*([0] * count), **dict.fromkeys(names))
                    except TypeError:
                        allowed = False
                    else:
                        allowed = True
                    self.assertEqual(mismatch(sig, count, names) is None, allowed,
                                     (function.__name__, count, names))
