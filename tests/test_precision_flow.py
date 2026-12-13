# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise integer intent, factor loops and direct rounding without running reviewed code."""
import ast
import unittest

from scorer.verify_precision import inspect_precision


def sites(source):
    return [(n.lineno, ast.get_source_segment(source, n)) for n in inspect_precision(ast.parse(source))]


class PrecisionFlowTests(unittest.TestCase):
    def test_returned_count_needs_an_exact_repeated_division(self):
        src = ("def exponents(n, /, *, base=7):\n"
               "    count = 0\n"
               "    while n and not n % base:\n"
               "        count += 1\n"
               "        n /= base\n"
               "    return count\n")
        self.assertEqual(sites(src), [(5, "n /= base")])
        for old, new in (("/=", "//="), ("/= base", "/= 5"), ("base=7", "base=7.0"), ("n,", "n: float,"),
                         ("n,", "n=1.5,"), ("base=7", "base: float=7"), ("count = 0", "count = external()"),
                         ("count += 1", "count += 0.5"), ("count += 1", "counter += 1"),
                         ("count += 1", "count += 1; count += 1"), ("return count", "return other"),
                         ("not n % base", "n % base"), ("n /=", "n = other; n /="), ("):", ") -> float:")):
            with self.subTest(change=new):
                self.assertEqual(sites(src.replace(old, new)), [])

    def test_factor_sequence_has_a_local_scope_and_cannot_be_shadowed(self):
        src = ("def smooth(size):\n"
               "    for p in (13, 17):\n"
               "        while size % p == 0:\n"
               "            size = size / p\n"
               "    return size == 1\n")
        self.assertEqual(sites(src), [(4, "size / p")])
        self.assertEqual(sites(src.replace("(13, 17)", "[13]")), [(4, "size / p")])
        for seq in ("[]", "[1, 2]", "(True, 17)", "[13, 17.0]", "factors()", "(13, x)"):
            self.assertEqual(sites(src.replace("(13, 17)", seq)), [])
        self.assertEqual(sites(src.replace("while", "p = 13.0\n        while")), [])
        direct = src.replace("while", "if").replace("== 1", "")
        self.assertEqual(sites(direct), [(4, "size / p")])
        self.assertEqual(sites(direct.replace("(13, 17)", "[13]")), [])
        outside = src.replace("        while", "        pass\n    while")
        self.assertEqual(sites(outside), [])

    def test_integer_use_after_division_and_remainder_exit(self):
        src = ("def fold(units) -> int:\n"
               "    while units % 9 == 0: units /= 9\n"
               "    return int(units % 9)")
        self.assertEqual(sites(src), [(2, "units /= 9")])
        self.assertEqual(sites(src.replace("int(units % 9)", "int(units)")), [(2, "units /= 9")])
        self.assertEqual(sites(src.replace("int(units % 9)", "other(units)")), [])
        self.assertEqual(sites("int = transform\n" + src), [])
        src = ("def square_grid(width) -> bool:\n"
               "    while width > 1:\n"
               "        if width % 9: return False\n"
               "        width /= 9\n"
               "    return True")
        self.assertEqual(sites(src), [(4, "width /= 9")])
        for old, new in (("% 9", "% 5"), ("False", "True"), ("False", "0"), ("if width %", "if other %"),
                         ("if width % 9", "if not width % 9"), ("width)", "width: float)")):
            self.assertEqual(sites(src.replace(old, new)), [])

    def test_direct_quotient_or_one_temporary(self):
        x = 7 * (2**53 + 1)
        self.assertNotEqual(int(x / 7), x // 7)
        header = "def units(n: int, step: int):\n    "
        for expr, line in (("return int(n / step)", 2), ("q = n / step\n    return int(q)", 2),
                           ("q = int(n / step)\n    return q", 2), ("return (n / step) % 7 == 0", 2),
                           ("if n % step: raise ValueError\n    return int(n / step)", 3)):
            self.assertEqual(sites(header + expr), [(line, "n / step")])
            self.assertEqual(sites(header + expr.replace(" / ", " // ")), [])
        src = header + "q = n / step\n    return int(q)"
        for old, new in (("step: int", "step: float"), ("n: int", "n"), ("n: int", "n: float"),
                         ("q =", "n = 1.0; q ="), ("q =", "step = external(); q ="), ("q =", "other ="),
                         ("q =", "q = 0; q ="), ("n / step", "n / n"), ("n / step", "n / 7.0"),
                         ("n / step", "n / 1"), ("n / step", "n / True"), ("int(q)", "q"),
                         ("int(q)", "int(q, 10)"), ("int(q)", "float(q)"), ("int(q)", "int(data)")):
            self.assertEqual(sites(src.replace(old, new)), [], new)
        self.assertEqual(sites("def raw(n: int): return int(n / 7)"), [(1, "n / 7")])

    def test_floor_and_ceiling_must_resolve_to_math(self):
        src = "def boxes(n: int): return OP(n / 6)"
        for imp, op in (("import math", "math.ceil"), ("import math as m", "m.floor"),
                        ("from math import floor as down", "down"), ("from math import ceil", "ceil")):
            self.assertEqual(sites(imp + "\n" + src.replace("OP", op)), [(2, "n / 6")])
        for imp, op in (("", "ceil"), ("import other as math", "math.ceil"), ("from .math import ceil", "ceil"),
                        ("from math import sqrt", "sqrt"), ("from math import ceil\nceil = custom", "ceil"),
                        ("import math\nmath.floor = fn", "math.floor"), ("import math", "math.sqrt")):
            self.assertEqual(sites(imp + "\n" + src.replace("OP", op)), [])

    def test_bounded_input_remains_exact_across_an_unrelated_assignment(self):
        check = "if not 1 <= n <= 2048: raise ValueError\n    "
        for body in ("return int(n / 3)", "count = 0\n    while n % 3 == 0: n /= 3; count += 1\n    return count"):
            header = "def f(n: int):\n    "
            self.assertEqual(sites(header + check + body), [])
            self.assertEqual(len(sites(header + body)), 1)
        alias = "def f(x: int):\n    n = x\n    " + check + "while n % 3 == 0: n /= 3"
        self.assertEqual(sites(alias), [])

    def test_rounding_integer_expressions_without_float_operands(self):
        src = "def units(a: int, b: int): return round((a + b) / 8)"
        for expr in ("a + b", "a - b", "2 * b", "a + 11"):
            self.assertEqual(sites(src.replace("a + b", expr)), [(1, f"({expr}) / 8")])
        for expr in ("a + 1.0", "b * 0", "a / b", "2 + 3", "a + other", "f(a)", "a + True"):
            self.assertEqual(sites(src.replace("a + b", expr)), [], expr)
        for sample in ("round = custom\n" + src, src.replace("a: int", "a"), src.replace("8)", "8, 1)"),
                       src.replace("b: int", "b: float"), src.replace("8)", "8, ndigits=0)")):
            self.assertEqual(sites(sample), [])
        self.assertEqual(sites("def reduce(n): return int(n / 64)"), [(1, "n / 64")])
        self.assertEqual(sites("def reduce(n=2.5): return int(n / 64)"), [])

    def test_integer_predicate_uses_the_result_of_a_division(self):
        src = "def fits(amount, step):\n    groups = amount / step\n    return groups.is_integer()"
        self.assertEqual(sites(src), [(2, "amount / step")])
        self.assertEqual(sites("def fits(n, k): return (n / k).is_integer()"), [(1, "n / k")])
        for old, new in (("amount,", "amount: float,"), ("step):", "step: float):"), ("()", "(1)"),
                         ("is_integer", "is_valid"), ("groups =", "groups = 1; groups ="),
                         ("groups =", "other ="), ("amount / step", "amount // step")):
            self.assertEqual(sites(src.replace(old, new)), [])

    def test_local_imports_and_a_pair_of_assignments(self):
        src = ("def blocks(n: int, width: int):\n"
               "    from math import ceil as up\n"
               "    q = n / width\n"
               "    k = up(q)\n"
               "    return k, k * width, k")
        self.assertEqual(sites(src), [(3, "n / width")])
        for old, new in (("from math", "from other"), ("q =", "up = fn; q ="), ("up(q)", "q"),
                         ("q =", "width = 2.5; q ="), ("k =", "copy = q; k =")):
            self.assertEqual(sites(src.replace(old, new)), [])
        for op in ("floor", "ceil", "trunc"):
            self.assertEqual(sites(f"def f(n):\n    import math as m\n    return m.{op}(n / 5)"), [(3, "n / 5")])

    def test_indexed_remainder_matches_a_truncating_digit_loop(self):
        src = ("def display(n, table):\n"
               "    while n:\n"
               "        pass\n"
               "        emit(table[n % 13])\n"
               "        n = int(n / 13)\n")
        self.assertEqual(sites(src), [(5, "n / 13")])
        for old, new in (("n / 13", "n / 12"), ("n / 13", "n // 13"), ("n %", "other %"),
                         ("int(n / 13)", "n / 13"), ("n,", "n: float,"),
                         ("emit(", "lambda: emit("), ("n % 13", "n % 13 != 0"), ("n % 13", "n + 13"),
                         ("emit(", "emit(x for x in "), ("int(n", "float(n")):
            self.assertEqual(sites(src.replace(old, new)), [], new)

    def test_fractional_defaults_do_not_shift_keyword_only_parameters(self):
        for signature in ("x, /, amount=6, *, other=1.5", "x, /, y=1.5, *, amount", "x, /, y=1.5, *, amount=6"):
            self.assertEqual(len(sites(f"def f({signature}): return int(amount / 6)")), 1)
        self.assertEqual(sites("def f(x, /, y=1, *, amount=1.5): return int(amount / 6)"), [])
