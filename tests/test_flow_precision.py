# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check integer intent without evaluating any input program."""
import ast
import unittest

from scorer.verify_precision import inspect_precision


def sites(source):
    return [(n.lineno, ast.get_source_segment(source, n)) for n in inspect_precision(ast.parse(source))]


class IntegerFlow(unittest.TestCase):
    def test_integer_arithmetic_through_stores(self):
        src = ("def estimate(units: int, rate: int):\n"
               "    scaled = -units * (units + 2)\n"
               "    adjusted = scaled * rate\n"
               "    return {'units': int(adjusted / 7)}")
        self.assertEqual(sites(src), [(4, "adjusted / 7")])
        for old, new in (("/ 7", "// 7"), ("-units", "0"), ("+ 2", "+ 1.1"),
                         ("rate: int", "rate: float"), ("scaled =", "scaled = 2; scaled ="),
                         ("adjusted =", "adjusted = reader(); adjusted ="), ("-units", "abs(units)")):
            self.assertEqual(sites(src.replace(old, new)), [], new)

    def test_use_sites_and_shadowing(self):
        src = ("def quantize(offset):\n"
               "    stride = 128\n"
               "    bucket = int(offset / stride)\n"
               "    return bucket * stride")
        for value in ("bucket * stride", "bucket % 7", "[bucket, bucket]", "packet(bucket)",
                      "bucket + 1", "1 == bucket"):
            self.assertEqual(sites(src.replace("bucket * stride", value)), [(3, "offset / stride")])
        for old, new in (("128", "128.0"), ("128", "1"), ("128", "read()"), ("offset)", "offset: float)"),
                         ("bucket * stride", "stride"), ("stride =", "stride = 2; stride =")):
            self.assertEqual(sites(src.replace(old, new)), [], new)
        self.assertEqual(sites("def f(x, y) -> int: return round(x / y)"), [(1, "x / y")])
        self.assertEqual(sites("def f(x, y): return round(x / y)"), [])

    def test_rounded_shares_and_means(self):
        src = "def allocate(pool, users):\n    units = int(pool / len(users))\n    return dict.fromkeys(users, units)"
        self.assertEqual(sites(src), [(2, "pool / len(users)")])
        self.assertEqual(sites("len = count\n" + src), [])
        src = ("def pixels(events):\n"
               "    values = [event.pixels for event in events]\n"
               "    return round(sum(values) / len(values))")
        self.assertEqual(sites(src), [(3, "sum(values) / len(values)")])
        for old, new in (("event.pixels", "event.pixels * 0.1"), ("len(values)", "len(events)"),
                         ("sum(values)", "sum(values, 0.0)"), ("events):", "events: list[float]):"),
                         ("sum(values)", "sum(other)")):
            self.assertEqual(sites(src.replace(old, new)), [], new)
        self.assertEqual(sites("sum = twice\n" + src), [])
        self.assertEqual(sites("def f(x): return int(sum(x) / len(x))"), [(1, "sum(x) / len(x)")])

    def test_matching_upper_limit_for_scaled_fraction(self):
        src = ("def fill(x, y, z):\n"
               "    current = min(max(x, 0), y)\n"
               "    return round(current * 255 / y)")
        self.assertEqual(sites(src), [(3, "current * 255 / y")])
        for old, new in (("/ y", "/ z"), ("max(x, 0)", "x"), ("x, 0", "x, 0.0"), ("255", "255.0"),
                         ("x, y,", "x: float, y,"), ("max(x, 0)", "max(z * 1.1, 0)")):
            self.assertEqual(sites(src.replace(old, new)), [], new)
        self.assertEqual(sites("min = choose\n" + src), [])

    def test_bounded_power_and_shift_guards(self):
        src = "def frames(n: int):\n    if not 0 <= n < LIMIT: return 0\n    return int(n / 64)"
        for limit in ("2**53", "(1 << 20)"):
            self.assertEqual(sites(src.replace("LIMIT", limit)), [])
        for limit in ("2**54", "2**999999999", "2 << 53", "3**50", "2**k"):
            self.assertEqual(len(sites(src.replace("LIMIT", limit))), 1)
        guard = "if not 0 <= width <= 64: return 0"
        self.assertEqual(sites(f"def f(n: int, width: int):\n    {guard}\n    return int(n / width)"),
                         [(3, "n / width")])

    def test_matching_temporary_digit_and_radix(self):
        src = ("def output(n, table):\n"
               "    while n:\n"
               "        digit = n % 17\n"
               "        emit(table[digit])\n"
               "        n = int(n / 17)")
        self.assertEqual(sites(src), [(5, "n / 17")])
        for old, new in (("table[digit]", "table[j]"), ("% 17", "% 13"), ("emit", "digit = other; emit"),
                         ("n % 17", "n % 17 != 0"), ("n / 17", "n // 17")):
            self.assertEqual(sites(src.replace(old, new)), [], new)

    def test_explicit_binary_conversions_respect_input_types_and_rebinding(self):
        src = "def units(raw: str):\n    clean = raw.strip()\n    return int(100 * float(clean))"
        self.assertEqual(sites(src), [(3, "100 * float(clean)")])
        self.assertEqual(sites(src.replace("100 * ", "")), [(3, "float(clean)")])
        for old, new in (("100", "0"), ("strip()", "normalize()"), ("str", "float"),
                         ("float(clean)", "Decimal(clean)"), ("float(clean)", "float(raw.strip())")):
            self.assertEqual(sites(src.replace(old, new)), [])
        for name in ("float", "str"):
            self.assertEqual(sites(f"{name} = custom\n" + src), [])
        src = "from math import sqrt as root\ndef limit(area: int): return int(root(area))"
        self.assertEqual(sites(src), [(2, "root(area)")])
        for old, new in (("math", "other"), ("sqrt", "isqrt"), ("area: int", "area: float"),
                         ("root(area)", "root(area, 2)"), ("def limit", "root = fake\ndef limit")):
            self.assertEqual(sites(src.replace(old, new)), [])
        self.assertEqual(sites("def f(x: int): return round(float(x))"), [(1, "float(x)")])

    def test_integer_threshold_checks_require_matching_immutable_integers(self):
        src = "def ok(a: int, b: int):\n    share = a / b\n    if share >= 2: return False\n    return True"
        self.assertEqual(sites(src), [(2, "a / b")])
        self.assertEqual(sites("def ok(a: int, b: int): return 3 / 4 <= a / b"), [(1, "a / b")])
        for old, new in (("a / b", "a // b"), ("a / b", "a / a"), ("2:", "0:"), ("2:", "1 / 0:"),
                         ("a: int", "a"), ("b: int", "b: float"), ("share =", "share = 5; share ="),
                         ("if share", "if unknown"), ("share =", "a = 2; share =")):
            self.assertEqual(sites(src.replace(old, new)), [], new)

    def test_fractional_scales_and_directed_rounding(self):
        src = "def posted(balance: int): return round(balance * 1.15)"
        self.assertEqual(sites(src), [(1, "balance * 1.15")])
        for old, new in (("1.15", "1.0"), ("1.15", "Fraction(23, 20)"), ("balance: int", "balance: float")):
            self.assertEqual(sites(src.replace(old, new)), [])
        src = "def part(total: int, pct: int):\n    rate = pct / 100\n    return int(rate * total)"
        self.assertEqual(sites(src), [(3, "rate * total")])
        self.assertEqual(sites(src.replace("pct / 100", "pct // 100")), [])
        src = "import math\ndef f(start, end, size): return math.ceil((end - start) / size)"
        self.assertEqual(sites(src), [(2, "(end - start) / size")])
        self.assertEqual(sites(src.replace("end,", "end: float,")), [])
        self.assertEqual(sites(src.replace("math.ceil", "round")), [])
        src = "import math\ndef f(a, b):\n    d = a - b\n    return math.floor(d / 3600)"
        self.assertEqual(sites(src), [(4, "d / 3600")])
        self.assertEqual(sites(src.replace("a, b", "a, b: float")), [])
        src = "def f(n: int, x: int):\n    delta = max(n - x, 0)\n    return int(delta / 41)"
        self.assertEqual(sites(src), [(3, "delta / 41")])
        self.assertEqual(sites("max = choose\n" + src), [])

    def test_typed_integer_batches_under_two_forms_of_rounding(self):
        src = ("def elapsed(chunks: list[int]):\n    total = 0.0\n    for chunk in chunks:\n"
               "        total += chunk / 1000\n    return int(total)")
        self.assertEqual(sites(src), [(4, "chunk / 1000")])
        for old, new in (("int]", "float]"), ("/ 1000", "// 1000"), ("0.0", "read()"),
                         ("+=", "-="), ("chunk /", "someone /"), ("int(total)", "total"),
                         ("total +=", "total += 2; total +=")):
            self.assertEqual(sites(src.replace(old, new)), [])
        src = "def f(a: list[int]):\n    n = sum(a)\n    return round(n / 100)"
        self.assertEqual(sites(src), [(3, "n / 100")])
        self.assertEqual(sites("list = proxy\n" + src), [])
        self.assertEqual(sites("sum = proxy\n" + src), [])
