# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Business examples use literals and syntax trees only."""
import ast
import unittest
from unittest.mock import patch

from scorer.business_python import predict


class BusinessPython(unittest.TestCase):
    def rejects(self, source, args=None, name="f"):
        with self.assertRaisesRegex(ValueError, "bounded Python result") as caught:
            predict(source, name, [] if args is None else args)
        self.assertNotIn("private_name", str(caught.exception))

    def test_published_pairs_return_values_and_precise_locations(self):
        for op, value in [("+", 1150), ("-", 850)]:
            source = f"def subtotal(price, discount):\n    return price {op} discount\n"
            self.assertEqual(predict(source, "subtotal", [1000, 150]), (value, 2, 12))
        for stop, value in [("last", [1, 2]), ("last + 1", [1, 2, 3])]:
            source = f"def days(last):\n    return list(range(1, {stop}))\n"
            self.assertEqual(predict(source, "days", [3]), (value, 2, 12))

    def test_arguments_and_default_values(self):
        source = "def fee(size: int, /, amount=-2, enabled=True): return size + amount if enabled else 0"
        self.assertEqual(predict(source, "fee", [5])[0], 3)
        self.assertEqual(predict(source, "fee", [5, 1])[0], 6)
        self.assertEqual(predict(source, "fee", [5, 1, False])[0], 0)
        self.assertEqual(predict("def f(): return +1.5", "f", [])[0], 1.5)
        self.assertEqual(predict("def f(a): return a", "f", [10**9])[0], 10**9)

    def test_checkout_keyword_and_mixed_defaults(self):
        checkout = "def total(price, *, discount): return price - discount"
        self.assertEqual(predict(checkout, "total", [1000], {"discount": 150})[0], 850)
        self.assertEqual(predict(checkout, "total", [], {"price": 100, "discount": 12})[0], 88)
        mixed = "def f(base=1, /, amount=2, *, enabled, fee=-3): return base + amount + fee if enabled else 0"
        self.assertEqual(predict(mixed, "f", [], {"enabled": True})[0], 0)
        self.assertEqual(predict(mixed, "f", [10], {"enabled": True, "fee": 4})[0], 16)
        self.assertEqual(predict(mixed, "f", [], {"enabled": True, "amount": 10})[0], 8)

    def test_invalid_keyword_bindings_are_unavailable(self):
        for args, kwargs in [([1], {}), ([1, 2], {"amount": 0, "fee": 0}),
                             ([1], {"base": 3, "fee": 2}), ([1], {"fee": 2, "other": 1}),
                             ([1], {"fee": 1.0}), ([1], {"fee": 10**9 + 1}), ([1], []), ([1], {2: 2}),
                             ([1] * 32, {"fee": 1}), ([1], {"bad-key": 2})]:
            with self.subTest(args=args, kwargs=kwargs), self.assertRaises(ValueError):
                predict("def f(base, /, amount=1, *, fee): return base + amount + fee", "f", args, kwargs)
        with patch("scorer.business_python.ast.parse", side_effect=TypeError("private_name")):
            self.rejects("def f(): return 0")

    def test_documented_branch_results_use_character_columns(self):
        source = '''def fee(n):
    """Three rates."""
    cost = n * 2
    if n < 0:
        return 0
    elif 0 <= n < 5:
        return cost
    else:
        return cost // 2
'''
        for n, answer, line in [(-1, 0, 5), (4, 8, 7), (5, 5, 9)]:
            self.assertEqual(predict(source.replace("\n", "\r\n"), "fee", [n]), (answer, line, 16))
        inline = "def coût(é): return é"
        self.assertEqual(predict(inline, "coût", [4]), (4, 1, inline.rindex("é") + 1))

    def test_booleans_short_circuit_and_guard_returns(self):
        source = "def limit(n):\n    if n:\n        return n and 1 / n\n    return False"
        self.assertIs(predict(source, "limit", [0])[0], False)
        self.assertEqual(predict(source, "limit", [2])[0], 0.5)
        for expr, answer in [("1 or 1 / 0", 1), ("0 and 1 / 0", 0), ("False or 0", 0),
                             ("not False", True), ("2 >= 2 != 1", True), ("5 % 2 == 0", False)]:
            self.assertIs(predict(f"def f(): return {expr}", "f", [])[0], answer)

    def test_ranges_are_integer_only_and_bounded_before_materializing(self):
        for expr, answer in [("0", []), ("4, 0, -2", [4, 2]), ("1024", list(range(1024)))]:
            self.assertEqual(predict(f"def f(): return list(range({expr}))", "f", [])[0], answer)
        for expr in ("1025", "0, 1, 0", "1.5", "", "1, 2, 3, 4", "stop=5", "*items"):
            self.rejects(f"def f(): return list(range({expr}))")

    def test_shadowed_builtins_and_ambiguous_names_never_get_a_prediction(self):
        definition = "def f(): return list(range(2))\n"
        for prefix in ("import source as range", "from source import list", "from source import *",
                       "def range(n): return []", "def f(): return 42", "f = other", "class list: pass"):
            self.rejects(prefix + "\n" + definition)
        self.rejects("def f(list): return list(range(2))", [1])
        self.rejects("def f():\n    range = 1\n    return list(range(2))")
        self.rejects("class A:\n    def f(): return 1")
        self.rejects("async def f(): return 1")

    def test_unavailable_signatures_and_complex_or_unreachable_expressions(self):
        for signature in ("x", "*, x", "*xs", "**kw", "x=other()", "x=~2", "x='private_name'"):
            self.rejects(f"def f({signature}): return 1")
        self.rejects("def f(x, x): return x", [1, 2])
        self.rejects("def f(): return 1", [1])
        self.rejects("@wrapper\ndef f(): return 1")
        self.rejects("def f():\n    if False: return 1")
        self.rejects("def f(): return")
        self.rejects("def f():\n    if False: return private_name()\n    return 3")
        self.rejects("def f(): a = b = 1\n")
        self.rejects("def f(): return (i for i in [])")
        for expr in ("private_name", "f()", "obj.attr", "list()", "list(2)", "list(other(1))",
                     "list(range(2)) * 1", "[1]", "'abc' * 8", "1 / 0", "1e500",
                     "1e15 * 10", "10**4", "1 / 1e-320", "None", "2j"):
            self.rejects(f"def f(): return {expr}")

    def test_input_limits_and_invalid_syntax_are_private(self):
        for args in ([10**9 + 1], [-10**9 - 1], [1.5], ["private_name"], [{}], [1] * 33, (1,)):
            self.rejects("def f(a): return a", args)
        for source in ("def f(: private_name", "def f(): return 1" + " " * 131072, "\ud800",
                       "def f(): return 1 #" + "é" * 70000, "def f(): return " + "-" * 40 + "1",
                       "def f():\n" + "    x = 1\n" * 200 + "    return x"):
            self.rejects(source)
        with patch("scorer.business_python.ast.parse", side_effect=RecursionError("private_name")):
            self.rejects("def f(): return 0")

    def test_trace_import_alias_and_named_arguments_without_running_source(self):
        caller = ("from .price import total as due\n"
                  "def charge(ñ):\n"
                  "    net = ñ and due(ñ, discount=150)\n"
                  "    return net + 15\n")
        target = "def total(price, *, discount): return price - discount"
        calls = []

        def resolver(name, args, kwargs, line, column):
            calls.append((name, args, kwargs, line, column))
            return predict(target, "total", args, kwargs)[0]

        self.assertEqual(predict(caller, "charge", [1000], resolver=resolver), (865, 4, 12))
        self.assertEqual(calls, [("due", [1000], {"discount": 150}, 3, 17)])
        self.assertEqual(predict(caller, "charge", [0], resolver=resolver)[0], 15)
        self.assertEqual(len(calls), 1)
        self.rejects(caller, [1000], "charge")

    def test_same_module_calls_may_supply_scalars_or_range_limits(self):
        module = ("def inc(x): return x + 1\n"
                  "def days(last): return list(range(1, inc(last)))\n"
                  "def fee(n): return inc(inc(n))\n")

        def resolver(name, args, kwargs, line, column):
            return predict(module, name, args, kwargs)[0]

        self.assertEqual(predict(module, "days", [2], None, resolver)[0], [1, 2])
        self.assertEqual(predict(module, "fee", [2], {}, resolver)[0], 4)
        caller = "from prices import fee\ndef f(): return fee()"
        for value in (True, 1.25, 30):
            result = predict(caller, "f", [], resolver=lambda *args, answer=value: answer)
            self.assertIs(result[0], value)
        for value in (None, float("inf"), float("nan"), 10**16, [], "private_name"):
            with self.assertRaises(ValueError):
                predict(caller, "f", [], resolver=lambda *args, answer=value: answer)

    def test_local_helpers_share_one_tree_and_keep_separate_arguments(self):
        module = ('"""Checkout."""\n'
                  'from decimal import Decimal\n'
                  'def checkout(n):\n'
                  '    return charge(n) + charge(n, rebate=20) + n\n'
                  'def charge(n, *, rebate=10):\n'
                  '    """Apply one discount."""\n'
                  '    n = net(n, rebate)\n'
                  '    return n\n'
                  'def net(n, discount, /): return n - discount\n')
        with patch("scorer.business_python.ast.parse", wraps=ast.parse) as parse:
            self.assertEqual(predict(module, "checkout", [100]), (270, 4, 12))
            parse.assert_called_once()
        # An explicit resolver still controls all calls, including local ones.
        self.assertEqual(predict(module, "checkout", [100], resolver=lambda *args: 5)[0], 110)
        self.assertEqual(predict("def f(x): return list(range(g(x)))\ndef g(x): return x + 1", "f", [2])[0],
                         [0, 1, 2])

    def test_local_helpers_check_skipped_calls_without_evaluating_arithmetic(self):
        self.assertEqual(predict("def f(): return True or g(0)\ndef g(x): return 1 / x", "f", [])[0], True)
        for helper in ("from fees import g", "from fees import g\ndef g(): return 1",
                       "def g(x): return x", "def g(): return private_name()",
                       "def g(): return f()", "def g(): return g()", "@wrapper\ndef g(): return 1",
                       "def g(): return 1\ndef g(): return 2", "def g(): return 1\ng = other",
                       "def g(): return 1\nsetup()", "def g(x=setup()): return x",
                       "def g() -> setup(): return 1", "def g(): return 1\ndef other(g): return g"):
            with self.subTest(helper=helper):
                self.rejects(helper + "\ndef f(): return True or g()")
        self.rejects("def g(): return 1\ndef f(g=2): return g()")
        self.rejects("def g(): return 1\ndef f():\n    g = 2\n    return g()")
        self.rejects("def g(): return list(range(3))\ndef f(): return g()")

    def test_local_helpers_have_bounded_depth_and_total_calls(self):
        chain = "".join(f"def step{i}(): return step{i + 1}()\n" for i in range(9)) + "def step9(): return 1"
        self.rejects(chain, name="step0")
        self.assertEqual(predict(chain, "step1", [])[0], 1)
        repeated = "def fee(): return 1\ndef f():\n" + "    x = fee()\n" * 32
        self.rejects(repeated + "    return fee()")
        self.assertEqual(predict(repeated + "    return x", "f", [])[0], 1)
        helpers = "".join(f"def h{i}(): return {i}\n" for i in range(33))
        self.rejects(helpers + "def f():\n" + "".join(f"    x = h{i}()\n" for i in range(33)) + "    return x")

    def test_resolver_never_receives_unbound_shadowed_or_dynamic_calls(self):
        def resolver(*args):
            self.fail("An ambiguous call reached the resolver")

        prefix = "from other import fee\n"
        for source in ["def f(): return unknown()", "def f(): return f()", "def f(): return list(1)",
                       "def f(): return range(1)", "@wrapper\ndef fee(): return 1\ndef f(): return fee()",
                       prefix + "def fee(): return 0\ndef f(): return fee()",
                       prefix + "def f(fee=2): return fee()", prefix + "def f():\n    fee = 2\n    return fee()",
                       prefix + "def f(): return fee(1, *values)", prefix + "def f(): return fee(**kwargs)",
                       prefix + "def f(): return fee(x=1, x=2)", prefix + "def f(): return fee.method()",
                       prefix + "def f(): return fee(" + "1," * 33 + ")"]:
            with self.subTest(source=source), self.assertRaises(ValueError):
                predict(source, "f", [], resolver=resolver)

    def test_recursive_predictions_share_limits_then_reset(self):
        source = "from other import fee\ndef f(): return fee()"
        calls = []

        def recurse(*args):
            calls.append(1)
            return predict(source, "f", [], resolver=recurse)[0]

        with self.assertRaises(ValueError):
            predict(source, "f", [], resolver=recurse)
        self.assertEqual(len(calls), 8)
        calls.clear()

        def trace(*args):
            calls.append(1)
            return 1

        repeated = "from other import fee\ndef f():\n" + "    n = fee()\n" * 33 + "    return n"
        with self.assertRaises(ValueError):
            predict(repeated, "f", [], resolver=trace)
        self.assertEqual(len(calls), 32)
        self.assertEqual(predict(source, "f", [], resolver=trace)[0], 1)
