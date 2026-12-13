# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Business examples for a deliberately small arithmetic and comparison grammar."""
import unittest

from scorer.business_js import predict


class BusinessJS(unittest.TestCase):
    def test_numeric_unit_conversion_and_inclusive_threshold(self):
        minutes = "export const seconds = (minutes: number) => minutes / 60;"
        self.assertEqual(predict(minutes, "seconds", [2]), (2 / 60, 1, 45))
        self.assertEqual(predict(minutes.replace("/", "*"), "seconds", [2]), (120, 1, 45))
        threshold = "export const qualifies = (n, minimum) => n > minimum;"
        self.assertEqual(predict(threshold, "qualifies", [10, 10]), (False, 1, 42))
        inclusive = threshold.replace("n > minimum", "n >= minimum")
        for value, expected in [(9, False), (10, True), (11, True)]:
            answer, line, column = predict(inclusive, "qualifies", [value, 10])
            self.assertIs(answer, expected)
            self.assertEqual((line, column), (1, 42))

    def test_multiple_declarations_comments_and_expression_coordinates(self):
        source = ("// const fee = x => 0;\r\n"
                  "const reciprocal = x => 1 / x;\r"
                  "export const fee = (base: number, tax: number,): number =>\n"
                  "  /* cents */ (base * tax + 50) / 100; // rounded elsewhere\n"
                  "const fallback = () => 0")
        self.assertEqual(predict(source, "fee", [50, 5]), (3, 4, 15))
        self.assertEqual(predict(source, "reciprocal", [4]), (0.25, 2, 25))
        self.assertEqual(predict(source, "fallback", []), (0, 5, 24))
        self.assertEqual(predict("const $f = _n =>\u2028\t_n + 1", "$f", [1]), (2, 2, 2))

    def test_single_return_blocks_check_both_sides_of_the_threshold(self):
        for typed, params in [(False, "(n)"), (True, "(n: number): number")]:
            source = f"export const fee = {params} => {{\n  return n > 5000 ? 0 : 399;\n}};"
            fixed = source.replace("> 5000", ">= 5000")
            for total, before, after in [(4999, 399, 399), (5000, 399, 0), (5001, 0, 0)]:
                with self.subTest(typed=typed, total=total):
                    self.assertEqual(predict(source, "fee", [total], typed=typed), (before, 2, 10))
                    self.assertEqual(predict(fixed, "fee", [total], typed=typed), (after, 2, 10))

    def test_return_locations_and_optional_semicolon(self):
        self.assertEqual(predict("const f = x => { return 1; }", "f", [1]), (1, 1, 25))
        source = ("const plain = x => x * 2;\n"
                  "export const free = (n: number): boolean => {\r\n"
                  "  // Include orders at the threshold.\r"
                  "  return /* € */ (\n    n >= 5000\n  )\n};\n"
                  "const reciprocal = x => { return x === 0 ? 0 : 1 / x }")
        self.assertEqual(predict(source, "plain", [4]), (8, 1, 20))
        self.assertEqual(predict(source, "free", [5000]), (True, 4, 18))
        self.assertEqual(predict(source, "reciprocal", [0])[0], 0)

    def test_parameters_and_initialized_locals_supply_values(self):
        self.assertEqual(predict("const f = x => { const y = x; return y; }", "f", [1])[0], 1)
        for source in ("const f = f => { return f; }", "const f = g => { return g; }; const g = x => x;",
                       "const g = x => x; const f = g => { return g; }"):
            self.assertEqual(predict(source, "f", [42])[0], 42)
        with self.assertRaises(ValueError):
            predict("const g = x => x; const f = n => { return g; }", "f", [42])

    def test_return_rejects_line_terminators_including_comments(self):
        for newline in ("\n", "\r", "\r\n", "\u2028", "\u2029"):
            for gap in (newline, " // ignored" + newline, " /*" + newline + "*/ "):
                with self.subTest(gap=gap), self.assertRaises(ValueError):
                    predict("const f = x => { return" + gap + "(x + 1); }", "f", [1])

    def test_blocks_reject_other_statements_ambiguous_names_and_unbounded_expressions(self):
        for body in ("", "return", "return;", "x;", "return x;;", "return x; return 0;",
                     "return x\nprivate_name(x)", "const y = x; y = 0; return y;", "let x = 0; return x;",
                     "if (x) return 1;", "{return x;}", "return x = 2;", "return x > 0 ? 1 : private_name();",
                     "return " + "(" * 33 + "x" + ")" * 33, "return " + "x+" * 1022 + "x"):
            with self.subTest(body=body[:40]), self.assertRaises(ValueError) as error:
                predict("const f = x => { " + body + " }", "f", [1])
            self.assertNotIn("private_name", str(error.exception))
        for source in ("const f = x => { return x;", "const f = x => { return x; }}",
                       "const f = (x, x) => { return x; }", "const f = x => { return x; }; const f = x => x;",
                       "const f = x => { return x; }; const g = x => { return\nx; }",
                       "const f = (x): boolean => { return x; }"):
            with self.subTest(source=source), self.assertRaises(ValueError):
                predict(source, "f", [1])

    def test_operators_are_left_associative_with_js_precedence_and_remainder(self):
        samples = {
            "x * 3 + 6 / 2": 18,
            "(x + 3) * 2": 16,
            "x - 3 - 1": 1,
            "x / 2 / 5": 0.5,
            "-x % 3": -2,
            "x % -3": 2,
            "x + +2.5": 7.5,
            "-(x - 3) * 2": -4,
            "x / 2 >= 2.5": True,
            "x < 5": False,
            "x <= 5": True,
            "x !== 5": False,
            "x > 0 === true": True,
            "x > 0 === x < 10": True,
            "x === 5": True,
            "false": False,
        }
        for expression, expected in samples.items():
            with self.subTest(expression=expression):
                value = predict("const f = x => " + expression, "f", [5])[0]
                self.assertEqual(value, expected)
                self.assertIs(type(value), type(expected))
        self.assertIs(predict("const f = (b: boolean): boolean => b", "f", [False])[0], False)

    def test_conditional_precedence_and_nesting(self):
        samples = {
            "x + 1 >= 6 === true ? 3 * 2 : 1": 6,
            "1 + (x < 5 ? 2 : 3) * 2": 7,
            "x < 5 ? 1 : x < 6 ? 2 : 3": 2,
            "x > 0 ? x < 4 ? 1 : 2 : 3": 2,
            "(x < 0 ? false : x > 3) ? -x : +x": -5,
            "x > 2 ? x === 5 : false": True,
            "x !== 5 ? true : x < 1": False,
        }
        for expression, expected in samples.items():
            with self.subTest(expression=expression):
                value = predict("const f = x => " + expression, "f", [5], typed=False)[0]
                self.assertEqual(value, expected)
                self.assertIs(type(value), type(expected))
        typed = "const fee = (free: boolean): number => free ? 0 : 399"
        self.assertEqual(predict(typed, "fee", [False])[0], 399)
        with self.assertRaises(ValueError):
            predict(typed.replace("0", "true"), "fee", [True])

    def test_only_selected_arm_performs_arithmetic(self):
        prefix = "const other = n => n > 0 ? 1 / n : 0; const f = x => "
        for expression in ("x === 0 ? 7 : -(1 / x)",
                           "x > 0 ? 1 + (1 % x) : 7",
                           "x > 0 ? 1 / x > 1 ? 2 : 3 : 7",
                           "x === 0 ? 7 : 9007199254740991 * 2"):
            with self.subTest(expression=expression):
                self.assertEqual(predict(prefix + expression, "f", [0])[0], 7)
        with self.assertRaises(ValueError):
            predict(prefix + "x === 0 ? 1 / x : 0", "f", [0])

    def test_conditional_requires_boolean_and_parses_both_arms_within_limits(self):
        for expression in ("x ? 1 : 2", "0 ? 1 : 2", "x + 1 ? 1 : 2", "true ? 1", "true ? 1 :",
                           "false ? : 2", "false ? 1 + : 2", "true ? 1 : (x + 2", "true ? 1 : 2 : 3",
                           "true ? 1 : private_name", "false ? x(2) : 0", "true ? 1 : x.hidden",
                           "true ? 1 : 9007199254740992", "true ? 1 : " * 33 + "2"):
            with self.subTest(expression=expression), self.assertRaises(ValueError) as error:
                predict("const f = x => " + expression, "f", [1])
            self.assertNotIn("private_name", str(error.exception))

    def test_unsupported_syntax_does_not_guess_or_quote_the_source(self):
        for text in (
                "", "const", "const f = x", "const f = () =>", "const 5 = x => 0",
                "const f = (return) => 0", "const f = (x, x) => x", "const f = (x: string) => x",
                "const f = (x: boolean) => x", "const f = (x): boolean => x", "const f = x => x++",
                "const f = x => x--", "const f = x => x++1", "const f = x => (x + 1",
                "const f = x => x == 1", "const f = x => x + true", "const f = x => -true",
                "const f = x => x === true", "const f = x => x > 2 > 1", "const f = x => 01",
                "const f = a => a * x", "const f = x => x(y)", "const f = x => 2 ** 3",
                "const f = x => 'private_literal'", "const f = x => globalThis.sensitive",
                "const f = x => privateFn(x)", "const f = x => { return\n1; }",
                "const f = x => x; console.log(x)", "const f = x => x; const f = x => 2",
                "const f = x => x /* unfinished", "const f = x /*\n*/ => 1", "const f = x\n=> 1",
                "/* const f = x => x */", "const g = () => 1", "const f = () => 42"):
            with self.subTest(text=text), self.assertRaises(ValueError) as error:
                predict(text, "f", [1])
            self.assertNotIn("private", str(error.exception))

    def test_numeric_domain_and_input_limits(self):
        for expression in ("x / 0", "x % 0", "9007199254740992", "x * 9007199254740991 / x"):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                predict("const f = x => " + expression, "f", [2])
        for arg in [1.5, 10 ** 9 + 1, -10 ** 9 - 1, "1", {}, None, []]:
            with self.subTest(arg=arg), self.assertRaises(ValueError):
                predict("const f = x => x", "f", [arg])
        for source in (None, "\ud800", " " * 131073, "//" + "é" * 65536, "const f = x => " + "9" * 97,
                       "const f = x => " + "x+" * 1022 + "x", "const f = x => " + "(" * 33 + "1" + ")" * 33,
                       "const f = (" + ",".join("a" + str(i) for i in range(33)) + ") => 1"):
            with self.assertRaises(ValueError):
                predict(source, "f", [1])
        for args in ([0] * 33, {}, None):
            with self.assertRaises(ValueError):
                predict("const f = x => x", "f", args)
        with self.assertRaises(ValueError):
            predict("const f = x => x", None, [1])
