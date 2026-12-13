# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Follow explicit Python module calls in verified Git snapshots."""
import unittest

from test_pr_context import policy, run

from scorer.business import MANIFEST
from scorer.business_python import predict

INVOICE = "invoice.py"
SHIPPING = "shipping.py"
RULE = b"def free(total, *, threshold): return total >= threshold\n"
CHANGED = RULE.replace(b">=", b">")
CASES = policy(*({"file": INVOICE, "function": "invoice", "args": [amount], "expected": due}
                 for amount, due in ((4999, 5398), (5000, 5000), (5001, 5001))))
CALLER = (b"import shipping as rates\n"
          b"def invoice(n): return n if rates.free(n, threshold=5000) else n + 399\n")


class ModuleCalls(unittest.TestCase):
    def test_module_imports_retain_boundary_and_caller_locations(self):
        for path, source in ((SHIPPING, CALLER),
                             (SHIPPING, CALLER.replace(b" as rates", b"").replace(b"rates.", b"shipping.")),
                             ("src/shop/shipping.py", CALLER.replace(b"import shipping", b"import shop.shipping"))):
            with self.subTest(path=path, source=source):
                base = {MANIFEST: CASES, INVOICE: source, path: RULE}
                head = {**base, path: CHANGED}
                result, (report,) = run(base, head, path)
                self.assertEqual([item["result"] for item in result["base_examples"]],
                                 ["match", "mismatch", "match"])
                finding, = report["findings"]
                self.assertEqual((finding["rule"], finding["line"], finding["case"]), ("LOGIC001", 1, 2))
                self.assertEqual(finding["caller"], {"file": INVOICE, "line": 2, "column": 29})
                fixed, (report,) = run(head, base, path)
                self.assertEqual((fixed["examples"], report["status"]), (3, "passed"))

    def test_local_helper_and_module_member_can_share_a_name(self):
        source = (b"import shipping as rates\n"
                  b"def free(n): return rates.free(n, threshold=5000)\n"
                  b"def invoice(n): return n if free(n) else n + 399\n")
        base = {MANIFEST: CASES, INVOICE: source, SHIPPING: RULE}
        result, (report,) = run(base, {**base, SHIPPING: CHANGED}, SHIPPING)
        self.assertEqual(result["examples"], 3)
        finding, = report["findings"]
        self.assertEqual(finding["caller"], {"file": INVOICE, "line": 2, "column": 21})
        unused = {**base, INVOICE: source.replace(b"if free(n)", b"if n")}
        result, _ = run(unused, {**unused, SHIPPING: CHANGED}, SHIPPING)
        self.assertNotIn("base_examples", result)

    def test_module_name_must_be_unique_and_resolve_to_one_member(self):
        for change in [{INVOICE: CALLER + b"def other(rates): return rates\n"},
                       {INVOICE: CALLER + b"def other(): rates.free = 0\n"},
                       {INVOICE: CALLER.replace(b"else n + 399", b"else rates.fee(n)")},
                       {INVOICE: CALLER.replace(b"rates", b"list")},
                       {"src/shipping.py": RULE}, {"shipping/__init__.py": RULE}]:
            with self.subTest(change=change):
                base = {MANIFEST: CASES, INVOICE: CALLER, SHIPPING: RULE, **change}
                result, (report,) = run(base, {**base, SHIPPING: CHANGED}, SHIPPING)
                self.assertEqual([row["result"] for row in result["base_examples"]], ["unknown"] * 3)
                self.assertEqual((report["status"], report["findings"]), ("incomplete", []))

    def test_edited_invoice_needs_a_verified_module_and_a_direct_call(self):
        base = {MANIFEST: CASES, INVOICE: CALLER, SHIPPING: RULE}
        result, (report,) = run(base, {**base, INVOICE: CALLER.replace(b"5000", b"5001")}, INVOICE)
        self.assertEqual((result["examples"], report["findings"][0]["case"]), (3, 2))
        for target in (b"rates.service.free", b"other.free", b"factory().free", b"rates"):
            source = CALLER.replace(b"rates.free", target)
            result, (report,) = run(base, {**base, INVOICE: source}, INVOICE)
            self.assertEqual((result["examples"], report["status"]), (0, "incomplete"))
        with self.assertRaises(ValueError):
            predict(CALLER.decode(), "invoice", [5000])
