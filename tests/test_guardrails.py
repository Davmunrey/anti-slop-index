# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Hold back weak model findings and choose nearby code without a model."""
import unittest

from scorer import guardrails

PATCH = "@@ -2,3 +2,3 @@\n def total(items):\n-    return price(items, 1)\n+    return cost(items)\n     # end\n"
GUARDED = "@@ -1,2 +1,1 @@\n-if (user) greet(user)\n+greet(user)\n"
FINDING = {"claim": "Calls cost without the quantity.", "test": "total([2]) is 2.", "votes": 3}


class Reasons(unittest.TestCase):
    def test_each_rule_and_a_near_miss(self):
        cases = [
            (FINDING, PATCH, []),
            (dict(FINDING, votes=1), PATCH, ["one-sample"]),
            (dict(FINDING, votes=2), PATCH, []),
            (dict(FINDING, test="Verify that it works."), PATCH, ["generic-check"]),
            (dict(FINDING, test="Checksum of [1] is 1."), PATCH, []),
            (dict(FINDING, claim="The code may not properly handle all cases."), PATCH, ["vague-gap"]),
            (dict(FINDING, claim="The code no longer handles bigint values."), PATCH, []),
            (dict(FINDING, claim="user can be null here."), PATCH, ["empty-value"]),
            (dict(FINDING, claim="user can be null here."), GUARDED, []),
            (dict(FINDING, claim="It does not check for null.", votes=1), PATCH,
             ["one-sample", "vague-gap", "empty-value"]),
        ]
        for finding, patch, expected in cases:
            with self.subTest(claim=finding["claim"], votes=finding["votes"]):
                self.assertEqual(guardrails.reasons(finding, patch), expected)
        self.assertEqual(guardrails.reasons(dict(FINDING, votes=1), PATCH, samples=1), [])

    def test_one_finding_a_hunk_keeps_the_most_votes_and_the_order(self):
        rows = [{"n": 1, "hunk": "a", "votes": 1}, {"n": 2, "hunk": "b", "votes": 2}, {"n": 3, "hunk": "a", "votes": 3},
                {"n": 4, "hunk": "b", "votes": 2}]
        self.assertEqual([r["n"] for r in guardrails.one_per_hunk(rows, lambda r: r["hunk"])], [2, 3])


def hunk(*rows):
    return "@@ -1,9 +1,9 @@\n" + "\n".join(rows) + "\n"


class Questions(unittest.TestCase):
    def test_each_kind_of_change_and_a_near_miss(self):
        cases = [
            (hunk("+pos = text.find(';', pos) + 1"), "when nothing is found? Follow `pos`"),
            (hunk("+while (node.parent) {"), "never stop"),
            (hunk("+  use(weights[i])"), "Can `i` pass the end of `weights`"),
            (hunk("-if a in b:", "+if any(x in a for x in b):"), "Which value passes one and not the other"),
            (hunk('-  x === "" ? "<>" : url(x),', "+  url(x),"), "The change drops the condition"),
            (hunk("-  release(x)", "+  y = 1"), "no longer calls `release`"),
            (hunk("+  const keys = capture(context)"), "now runs at this point"),
            (hunk("+  Group group = (Group) groups.lookup(id);"), "missing or of another type"),
            (hunk('+  if (name.endsWith("_total")) return;'), "also matches"),
        ]
        for patch, expected in cases:
            with self.subTest(expected=expected):
                self.assertIn(expected, " ".join(guardrails.questions(patch)))
        for quiet in (hunk("+# if a while loop calls find() here"), hunk("-a = 1", "+a = 2"), hunk('+log.debug("gone")')):
            with self.subTest(quiet=quiet):
                self.assertEqual(guardrails.questions(quiet), [])

    def test_the_limit_and_no_repeats(self):
        rows = [f"+a{n} = text.find('{n}')" for n in range(9)]
        self.assertEqual(len(guardrails.questions(hunk(*rows))), guardrails.QUESTIONS)
        self.assertEqual(len(guardrails.questions(hunk(*rows), 1)), 1)
        self.assertEqual(len(guardrails.questions(hunk(rows[0], rows[0]))), 1)


class Context(unittest.TestCase):
    def test_nearby_lines_and_other_uses_without_the_hunk(self):
        source = "\n".join(["import x", "def total(items):", "    return cost(items)", "    # end"]
                           + [f"pad{n} = 0" for n in range(5, 120)] + ["before = 1", "again = cost(basket)", "after = 1"]) + "\n"
        text = guardrails.context(source, PATCH)
        self.assertTrue(text.startswith("1: import x\n...\n5: pad5 = 0\n"))
        self.assertNotIn("return cost(items)", text)  # The hunk itself is sent as the patch.
        self.assertIn("44: pad44 = 0\n...\n120: before = 1\n121: again = cost(basket)\n122: after = 1", text)
        self.assertNotIn("pad60 ", text)

    def test_it_shrinks_to_the_limit(self):
        source = "\n".join(["a", "def total(items):", "    return cost(items)", "    # end"]
                           + ["x" * 50] * 100 + ["cost(1)"]) + "\n"
        for limit in (2000, 300, 90, 0):
            with self.subTest(limit=limit):
                self.assertLessEqual(len(guardrails.context(source, PATCH, limit).encode()), limit)
        self.assertIn("cost(1)", guardrails.context(source, PATCH, 300))
        self.assertEqual(guardrails.context(source, "no hunk"), "")


if __name__ == "__main__":
    unittest.main()
