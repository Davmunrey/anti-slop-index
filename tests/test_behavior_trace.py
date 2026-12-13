# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Use unchanged test examples to locate regressions without running project code."""
import unittest
from unittest.mock import patch

from scorer import behavior_trace as trace

PRICE = b"""def discounted(price, coupon):
    if price >= 1000:
        return price - coupon
    return price
"""
CHECKOUT = b"""from .pricing import discounted as adjust

def shipping(net):
    return 0 if net >= 950 else 50

def total(price, *, coupon):
    net = adjust(price, coupon)
    return net + shipping(net)
"""
TEST = b"""from store.checkout import total as pay

def test_promotion():
    'Discounts start at 1000 cents. Shipping uses the reduced total.'
    assert pay(1000, coupon=100) == 950
    assert pay(999, coupon=100) == 999
    assert pay(1050, coupon=100) == 950
"""
PATH = "src/store/pricing.py"
FILES = {"tests/test_checkout.py": TEST, "src/store/checkout.py": CHECKOUT}


def check(modules, before, after):
    reports = [dict(file=path, status="passed", findings=[]) for path in after]
    return trace.check_regressions(reports, modules, before, after), reports


def direct(example, old=b"def f(x): return x", new=b"def f(x): return x + 1"):
    test = b"from tools import f as work\ndef test_case():\n    assert " + example
    return check({"math_test.py": test}, {"tools.py": old}, {"tools.py": new})


class BehaviorTrace(unittest.TestCase):
    def test_module_imports_and_aliases_follow_the_same_checkout_boundary(self):
        for statement, local, path in ((b"import checkout", b"checkout", "checkout.py"),
                                       (b"import checkout as shop", b"shop", "src/checkout.py"),
                                       (b"import store.checkout as shop", b"shop", "src/store/checkout.py")):
            with self.subTest(statement=statement):
                test = TEST.replace(TEST.splitlines()[0], statement).replace(b"pay(", local + b".total(")
                # The checkout calls a second function in the same file.
                source = PRICE + CHECKOUT.replace(b"from .pricing import discounted as adjust", b"").replace(
                    b"adjust(", b"discounted(")
                modules = {"tests/test_checkout.py": test}
                count, (bad,) = check(modules, {path: source}, {path: source.replace(b">= 1000", b"> 1000")})
                self.assertEqual((count, bad["status"]), (3, "findings"))
                issue, = bad["findings"]
                self.assertEqual((issue["rule"], issue["line"]), ("LOGIC002", 4))
                self.assertEqual(issue["test"], dict(file="tests/test_checkout.py", line=5, column=5))
                count, (good,) = check(modules, {path: source}, {path: source.replace(b">= 1000", b"> 999")})
                self.assertEqual((count, good["findings"]), (3, []))

    def test_qualified_calls_require_an_unambiguous_module_binding(self):
        old = {"tools.py": b"def free(x): return x >= 5"}
        new = {"tools.py": b"def free(x): return x > 5"}
        test = b"import tools as t\ndef test_fee(): assert t.free(5)"
        for candidate in (test.replace(b"import tools as t", b"from tools import helper as t"),
                          test.replace(b"import tools as t", b"from . import tools as t"),
                          test.replace(b"t.free", b"t.child.free"), test.replace(b"t.free", b"t().free"),
                          test.replace(b"t.free", b"t"), test.replace(b"t.free", b"other.free"),
                          test.replace(b"(5)", b"(4)"), b"import other as t\n" + test,
                          test + b"\ndef patch(): t.free = other"):
            with self.subTest(candidate=candidate):
                self.assertEqual(check({"test_tools.py": candidate}, old, new)[0], 0)
        for rival in ("src/tools.py", "tools/__init__.py"):
            self.assertEqual(check({"test_tools.py": test, rival: b""}, old, new)[0], 0)

    def test_free_shipping_at_the_threshold_and_on_both_sides(self):
        source = b"def f(x): return x >= 5000"
        for expression, error in (
                (b"work(5000)", b"x > 5000"), (b"not work(4999)", b"x >= 4999"),
                (b"work(5000) is True", b"x > 5000"), (b"False is work(x=4999)", b"x >= 4999"),
                (b"True == work(5000)", b"x > 5000"), (b"False is not work(5001)", b"x > 5001"),
                (b"work(4999) is not True", b"x >= 4999")):
            with self.subTest(expression=expression):
                count, (bad,) = direct(expression, source, b"def f(x): return " + error)
                self.assertEqual((count, bad["status"]), (1, "findings"))
                issue, = bad["findings"]
                self.assertEqual((issue["rule"], issue["line"], issue["column"]), ("LOGIC002", 1, 18))
                self.assertEqual(issue["test"], dict(file="math_test.py", line=3, column=5))
                count, (good,) = direct(expression, source, b"def f(x): return x > 4999")
                self.assertEqual((count, good["findings"]), (1, []))

    def test_equality_identity_and_truth_use_different_python_rules(self):
        for assertion, before, after, findings in (
                (b"work(5)", b"True", b"-2", 0), (b"work(5)", b"True", b"0", 1),
                (b"not work(5)", b"False", b"0", 0), (b"not work(5)", b"False", b"3", 1),
                (b"work(5) == True", b"True", b"1", 0), (b"0 == work(5)", b"False", b"0", 0),
                (b"work(5) is True", b"True", b"1", 1), (b"False is work(5)", b"False", b"0", 1),
                (b"work(5) is not True", b"1", b"True", 1), (b"-5 == work(5)", b"-x", b"x", 1)):
            with self.subTest(assertion=assertion, after=after):
                code = b"def f(x): return "
                count, (report,) = direct(assertion, code + before, code + after)
                self.assertEqual((count, len(report["findings"])), (1, findings))

    def test_no_inference_from_invalid_or_previously_failing_predicates(self):
        for assertion in (b"work(1) is True", b"not work(0)", b"work(1) is 1", b"not 0",
                          b"not work(1) == 1", b"1 == work.x(1)", b"work(1) == work(1)"):
            with self.subTest(assertion=assertion):
                self.assertEqual(direct(assertion)[0], 0)
        self.assertEqual(direct(b"work(1)", old=b"def f(x): return False")[0], 0)
        self.assertEqual(direct(b"not work(1)", old=b"def f(x): return True")[0], 0)

    def test_different_input_types_do_not_implicate_an_unchanged_helper(self):
        for argument in (b"True", b"x=True"):
            source = b"def echo(x): return x\ndef f(x): return echo(" + argument + b")"
            count, (report,) = direct(b"work(1) is True", source, source.replace(b"True", b"1"))
            self.assertEqual((count, report["findings"][0]["line"]), (1, 2))
        old = b"def fee(x): return 0\ndef f(x): return fee(x) + x"
        new = b"def fee(x): return False\ndef f(x): return fee(x) - x"
        self.assertEqual(direct(b"1 == work(1)", old, new)[1][0]["findings"][0]["line"], 2)

    def test_promotion_boundary_includes_shipping_and_links_both_ends(self):
        changed = PRICE.replace(b">=", b">")
        count, (report,) = check(FILES, {PATH: PRICE}, {PATH: changed})
        self.assertEqual((count, report["assertions_checked"], report["status"]), (3, 3, "findings"))
        issue, = report["findings"]
        self.assertEqual((issue["rule"], issue["line"], issue["column"]), ("LOGIC002", 4, 12))
        self.assertEqual(issue["test"], dict(file="tests/test_checkout.py", line=5, column=5))
        self.assertEqual(issue["scope"], "unknown")
        self.assertIsNone(issue["reference"])
        for secret in ("1000", "950", "discounted", "coupon", "pay("):
            self.assertNotIn(secret, issue["problem"] + issue["fix"])
        count, (report,) = check(FILES, {PATH: PRICE}, {PATH: PRICE.replace(b">= 1000", b"> 999")})
        self.assertEqual((count, report["findings"], report["status"]), (3, [], "passed"))

    def test_first_divergent_return_is_precise_even_with_other_local_calls(self):
        before = b"""def fee(x): return x + 1
def adjust(x): return x * 2
def f(x):
    return fee(x) + adjust(x)
"""
        count, (report,) = direct(b"work(+3) == 10", before, before.replace(b"* 2", b"* 4"))
        self.assertEqual(count, 1)
        self.assertEqual(report["findings"][0]["line"], 2)

    def test_negative_literals_boolean_keywords_and_pytest_suffix(self):
        old = b"def f(x, flag=False): return x < 0 and flag"
        count, (report,) = direct(b"work(-1, flag=True) == True", old, old.replace(b"<", b">"))
        self.assertEqual(count, 1)
        self.assertEqual(report["findings"][0]["test"]["file"], "math_test.py")

    def test_unrelated_assertions_and_old_failures_never_blame_a_change(self):
        self.assertEqual(direct(b"work(1) == 3")[0], 0)
        self.assertEqual(direct(b"work(1) == 1", new=b"def f(x): return list(range(x))")[0], 0)
        self.assertEqual(direct(b"work(1) == 1", new=b"def renamed(x): return x + 1")[0], 0)
        self.assertEqual(direct(b"work(1) == 1", new=b"prepare()\ndef f(x): return x + 1")[0], 0)
        self.assertEqual(check(FILES, {}, {PATH: PRICE})[0], 0)
        self.assertEqual(check(FILES, {PATH: PRICE}, {})[0], 0)
        modules = dict(FILES, **{PATH: PRICE})
        self.assertEqual(check(modules, {"x.py": b"pass"}, {"x.py": PRICE})[0], 0)
        self.assertEqual(check({"test_prices.py": b"bad("}, {PATH: PRICE}, {PATH: PRICE})[0], 0)
        self.assertEqual(check({"test_a.py": b"bad(", "test_b.py": b"bad("},
                               {PATH: PRICE}, {PATH: PRICE})[0], 0)

    def test_ambiguous_names_and_two_changed_modules_have_no_single_location(self):
        for collision in ("store/checkout.py", "src/store/pricing/__init__.py"):
            modules = {**FILES, collision: b"pass"}
            self.assertEqual(check(modules, {PATH: PRICE}, {PATH: PRICE.replace(b">=", b">")})[0], 0)
        before = {PATH: PRICE, "src/store/checkout.py": CHECKOUT}
        after = {PATH: PRICE.replace(b">=", b">"), "src/store/checkout.py": CHECKOUT.replace(b"50", b"60")}
        self.assertEqual(check(FILES, before, after)[0], 0)

    def test_nonliteral_cases_and_unpacked_calls_are_skipped(self):
        for example in (b"work(2)", b"work(1) == 1 == 1", b"work(2) != 0", b"work.x(1) == 1",
                        b"work(-True) == -1", b"work(1) == value", b"work(x=1, x=1) == 1",
                        b"work(**1) == 1", b"work(*values) == 1", b"work(2.0) == 2",
                        b"work(1000000001) == 1000000001", b"work(" + b"1," * 33 + b") == 1"):
            with self.subTest(example=example):
                self.assertEqual(direct(example)[0], 0)

    def test_only_unchanged_unambiguous_plain_test_functions_contribute(self):
        for test in (TEST.replace(b"test_promotion", b"helper"), TEST.replace(b"def ", b"async def "),
                     TEST.replace(b"def ", b"@mark\ndef "), TEST.replace(b"():", b"(fixture):"),
                     TEST.replace(b"assert ", b"if enabled: assert "), TEST + b"pay = replacement\n",
                     TEST + b"from external import *\n", TEST + b"    side_effect()\n",
                     TEST + b"configure_mocks()\n", TEST + b"__test__ = False\n",
                     TEST.replace(b"from store.checkout import total as pay", b"import store as pay")):
            with self.subTest(test=test):
                modules = {**FILES, "tests/test_checkout.py": test}
                self.assertEqual(check(modules, {PATH: PRICE}, {PATH: PRICE.replace(b"-", b"+")})[0], 0)
        self.assertEqual(check({"example.py": TEST, "test_case.txt": TEST},
                               {PATH: PRICE}, {PATH: PRICE})[0], 0)
        before = {PATH: PRICE, "tests/test_checkout.py": TEST}
        self.assertEqual(check(FILES, before, {**before, PATH: PRICE.replace(b"-", b"+")})[0], 0)

    def test_cycles_and_per_module_limits_are_bounded(self):
        cyclic = b"def f(x): return g(x)\ndef g(x): return f(x)"
        with patch.object(trace.business_python, "predict", wraps=trace.business_python.predict) as predict:
            self.assertEqual(direct(b"work(1) == 1", old=cyclic)[0], 0)
            self.assertEqual(predict.call_count, 2)
        self.assertEqual(direct(b"work(1) == 1", old=b" " * (trace.MAX_MODULE + 1))[0], 0)
        for key in ("MAX_BYTES", "MAX_DEPTH", "MAX_CALLS"):
            with self.subTest(limit=key), patch.object(trace, key, 1):
                self.assertEqual(check(FILES, {PATH: PRICE}, {PATH: PRICE})[0], 0)

    def test_global_assertion_cap_and_existing_diagnostics(self):
        report = dict(file=PATH, status="incomplete", findings=[{"rule": "old"}], assertions_checked=2)
        with patch.object(trace, "MAX_ASSERTIONS", 1):
            modules = {**FILES, "test_second.py": TEST}
            count = trace.check_regressions([report], modules, {PATH: PRICE}, {PATH: PRICE.replace(b">=", b">")})
        self.assertEqual((count, report["assertions_checked"], report["status"]), (1, 3, "incomplete"))
        self.assertEqual([i["rule"] for i in report["findings"]], ["old", "LOGIC002"])


class RetainedExamples(unittest.TestCase):
    test_path = "tests/test_store.py"
    source = b"from tools import f as work\ndef test_price():\n    assert work(1) == 1\n"

    def test_qualified_claims_require_the_same_module_import_in_both_revisions(self):
        test = b"import tools as work\ndef test_fee(): assert work.free(5)"
        old = {"tools.py": b"def free(x): return x >= 5", self.test_path: test}
        new = {"tools.py": b"def free(x): return x > 5", self.test_path: b"# comment\n" + test}
        count, (report, _) = check({}, old, new)
        self.assertEqual((count, report["findings"][0]["test"]["line"]), (1, 3))
        for changed in (test.replace(b"tools", b"other"), test.replace(b"work.free", b"work.helper"),
                        test.replace(b"import tools", b"from tools import helper"), test.replace(b"(5)", b"(4)")):
            with self.subTest(changed=changed):
                self.assertEqual(check({}, old, {**new, self.test_path: changed})[0], 0)

    def test_shifted_boolean_assertions_keep_their_operator_and_location(self):
        source = self.source.replace(b"work(1) == 1", b"work(1) is True")
        before = {"tools.py": b"def f(x): return x >= 1", self.test_path: source}
        after = {"tools.py": b"def f(x): return x > 1", self.test_path: b"# comment\n" + source}
        count, (report, _) = check({}, before, after)
        self.assertEqual((count, report["findings"][0]["test"]["line"]), (1, 4))
        for change in (b" == True", b" is False", b"", b" is not False"):
            after[self.test_path] = source.replace(b" is True", change)
            self.assertEqual(check({}, before, after)[0], 0)

    def edited(self, proposal, *, neighbors=None):
        before = {"tools.py": b"def f(x): return x", self.test_path: self.source}
        after = {"tools.py": b"def f(x): return x + 1", self.test_path: proposal}
        return check(neighbors or {}, before, after)

    def test_match_one_claim_once_and_use_the_new_line(self):
        proposal = self.source.replace(b"assert ", b"assert work(2) == 2\n    assert ")
        proposal += b"    assert work(1) == 1\n"
        count, (report, test) = self.edited(proposal)
        self.assertEqual((count, test["findings"]), (1, []))
        issue, = report["findings"]
        self.assertEqual((issue["rule"], issue["test"]), ("LOGIC002", dict(file=self.test_path, line=4, column=5)))

    def test_changed_claims_and_ambiguous_bindings_supply_no_evidence(self):
        for proposal in (self.source.replace(b"== 1", b"== 2"), self.source.replace(b"== 1", b"== True"),
                         self.source.replace(b"work(1)", b"work(True)"), self.source.replace(b"tools", b"prices"),
                         self.source.replace(b"test_price", b"test_cart"), self.source + b"work = f\n",
                         self.source + b"from other import *\n", self.source + b"setup()\n", b"def bad("):
            with self.subTest(proposal=proposal):
                count, (report, _) = self.edited(proposal)
                self.assertEqual((count, report["findings"]), (0, []))
        for rival in ("src/tools.py", "tools/__init__.py"):
            self.assertEqual(self.edited(b"# comment\n" + self.source, neighbors={rival: b""})[0], 0)

    def test_edited_tests_share_the_budget_after_unchanged_tests(self):
        with patch.object(trace, "MAX_ASSERTIONS", 1):
            count, (report, _) = self.edited(b"# comment\n" + self.source, neighbors={"z_test.py": self.source})
        self.assertEqual((count, report["findings"][0]["test"]["file"]), (1, "z_test.py"))
