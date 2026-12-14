# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the Oxlint process and report contract without requiring an installed linter."""
import json
import os
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from scorer import verify_js


class VerifyJS(unittest.TestCase):
    def setUp(self):
        process = patch.object(verify_js.subprocess, "run")
        self.run = process.start()
        self.addCleanup(process.stop)
        self.issue = {"filename": "input.tsx", "severity": "error", "code": "eslint(no-unused-vars)",
                      "message": "private excerpt", "help": "private suggestion",
                      "labels": [{"label": "private name", "span": {"line": 1, "column": 7}},
                                 {"span": {"line": 3, "column": 2}}]}

    @staticmethod
    def report(*items, **fields):
        data = {"number_of_files": 1, "number_of_rules": 132, "diagnostics": list(items)}
        return json.dumps({**data, **fields})

    def check(self, status, output):
        self.run.return_value = subprocess.CompletedProcess(["oxlint"], status, output)
        return verify_js.check_js("const example = 1", ".tsx")

    def test_this_in_component_rule_only_for_jsx_files_and_modules_that_load_react(self):
        commands = []

        def capture(command, **kwargs):
            commands.append(command)
            return subprocess.CompletedProcess(command, 0, self.report())

        self.run.side_effect = capture
        cases = (("class A { m() { return this.x } }", ".js", False), ("import React from 'react'", ".js", True),
                 ("const dom = require('react-dom/client')", ".cjs", True), ("import { h } from 'preact'", ".mjs", True),
                 ("/** @jsx h */ const x = 1", ".js", True), ("const text = 'from react'", ".js", False),
                 ("const x = 1", ".jsx", True), ("const x = 1", ".tsx", True), ("const x = 1", ".ts", False),
                 ("const R = require ('react')", ".js", True), ("const R = await import ('react')", ".mjs", True),
                 ("export default () => <a href={u} target='_blank'>x</a>", ".js", False))
        for source, suffix, react in cases:
            with self.subTest(source=source, suffix=suffix):
                self.assertEqual(verify_js.uses_react(source, suffix), react)
                verify_js.check_js(source, suffix)
                command = commands[-1]
                # The JSX security rules run on every file, including JSX in .js files without a React import.
                self.assertIn("--react-plugin", command)
                self.assertIn("react/jsx-no-target-blank", command)
                self.assertEqual("react/no-this-in-sfc" in command, not react)
                self.assertEqual(command[-1], "input" + suffix)
                self.assertIn("no-eval", command)

    def test_isolated_config_and_fixed_arguments_for_every_supported_extension(self):
        source = "const café = 1;\r\n"
        for suffix in (".js", ".jsx", ".cjs", ".mjs", ".ts", ".tsx", ".cts", ".mts"):
            with self.subTest(suffix=suffix), patch.dict(os.environ, {"NODE_OPTIONS": "private setting"}):
                def inspect(command, expected="input" + suffix, jsx=suffix in (".jsx", ".tsx"), **kwargs):
                    folder = Path(kwargs["cwd"])
                    self.assertNotEqual(folder, Path.cwd())
                    self.assertEqual({p.name for p in folder.iterdir()}, {expected, "config.json"})
                    self.assertEqual((folder / expected).read_bytes(), source.encode("utf-8"))
                    self.assertEqual((folder / "config.json").read_bytes(), b"{}")
                    quiet = [] if jsx else ["-A", "react/no-this-in-sfc"]
                    self.assertEqual(command, [
                        "oxlint", "-c", "config.json", "--disable-nested-config", "--no-ignore", "-f", "json",
                        "-D", "correctness", "-D", "no-eval", "-D", "no-new-func", "-D", "no-script-url",
                        "--react-plugin", "-D", "react/no-danger", "-D", "react/jsx-no-target-blank",
                        "-D", "react/jsx-no-script-url", *quiet, expected,
                    ])
                    self.assertNotIn("NODE_OPTIONS", kwargs["env"])
                    self.assertEqual(kwargs["env"]["HOME"], str(folder))
                    self.assertEqual(kwargs["env"]["PATH"], os.environ.get("PATH", os.defpath))
                    self.assertFalse(kwargs.get("shell"))
                    self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
                    self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
                    self.assertEqual(kwargs["timeout"], 15)
                    return subprocess.CompletedProcess(command, 0, self.report())

                self.run.side_effect = inspect
                self.assertEqual(verify_js.check_js(source, suffix), [])
                self.assertFalse(Path(self.run.call_args.kwargs["cwd"]).exists())

    def test_one_location_per_diagnostic_without_messages_or_filenames(self):
        react = dict(self.issue, code="react(jsx-no-target-blank)")
        self.assertEqual(self.check(1, self.report(self.issue, react)), [
            {"rule": "eslint(no-unused-vars)", "name": "no-unused-vars", "line": 1, "column": 7},
            {"rule": "react(jsx-no-target-blank)", "name": "jsx-no-target-blank", "line": 1, "column": 7},
        ])

    def test_parser_error_has_no_code(self):
        syntax = dict(self.issue, message="Unexpected token")
        del syntax["code"]
        self.assertEqual(self.check(1, self.report(syntax)), [
            {"rule": "invalid-syntax", "name": "invalid-syntax", "line": 1, "column": 7},
        ])

    def test_incomplete_or_inconsistent_reports_never_pass(self):
        for status, output in (
            (0, ""), (0, "private text"), (0, "null"), (0, "{}"), (0, self.report(diagnostics={})),
            (0, self.report(self.issue)), (1, self.report()), (2, self.report(self.issue)), (-9, self.report()),
            (0, self.report(number_of_files=True)), (0, self.report(number_of_files=2)),
            (0, self.report(number_of_rules=False)), (0, self.report(number_of_rules=0)),
            (0, self.report(value=float("nan"))), (0, '{"diagnostics":[],' + self.report()[1:]),
            (1, "[" * 5000 + "]" * 5000),
        ):
            with self.subTest(status=status, output=output[:20]):
                with self.assertRaisesRegex(ValueError, r"^Oxlint returned an invalid report\.$"):
                    self.check(status, output)

    def test_malformed_finding_invalidates_the_entire_report(self):
        for bad in (None, {}, dict(self.issue, filename="other.tsx"), dict(self.issue, severity="warning"),
                    dict(self.issue, code=None), dict(self.issue, code="unexpected rule"),
                    dict(self.issue, code="eslint(" + "a" * 100 + ")"),
                    dict(self.issue, code="eslint(no-unused-vars)\nprivate"),
                    dict(self.issue, labels=[]), dict(self.issue, labels="private"),
                    dict(self.issue, labels=[None]), dict(self.issue, labels=[{"span": 0}]),
                    dict(self.issue, labels=[{"span": {"line": 0, "column": 1}}]),
                    dict(self.issue, labels=[{"span": {"line": 1, "column": True}}])):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, r"^Oxlint returned an invalid report\.$"):
                    self.check(1, self.report(self.issue, bad))

    def test_unsupported_suffix_rejected_before_launch(self):
        for suffix in (".json", "", ".tsx/other.js"):
            with self.assertRaisesRegex(ValueError, "Expected a JavaScript or TypeScript file"):
                verify_js.check_js("", suffix)
        self.run.assert_not_called()

    def test_tool_failures_propagate_after_temporary_files_are_removed(self):
        for error in (FileNotFoundError(), subprocess.TimeoutExpired("oxlint", 15)):
            self.run.side_effect = error
            with self.assertRaises(type(error)):
                verify_js.check_js("", ".ts")
            self.assertFalse(Path(self.run.call_args.kwargs["cwd"]).exists())


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class ConstructorEvidence(unittest.TestCase):
    guard = "if (!(this instanceof Cache)) return new Cache(v);"
    source = "export function Cache(v) {\n  " + guard + "\n  this.value = v;\n}"
    rule = "react(no-this-in-sfc)"

    def review(self, source, *sites):
        from scorer import verify
        findings = [dict(rule=self.rule, name="no-this-in-sfc", line=n, column=col) for n, col in sites]
        with patch.object(verify, "check_js", return_value=findings):
            report = verify.review_bytes("shop.jsx", source.encode())
        self.assertEqual(report["status"], "findings")
        self.assertEqual([(i["rule"], i["line"], i["column"]) for i in report["findings"]],
                         [(self.rule, n, col) for n, col in sites])
        self.assertNotIn("Cache", str(report))
        return report["findings"]

    def test_only_the_guarded_constructor_gets_context_in_a_mixed_file(self):
        src = (self.source + "\nexport function Badge() { return <i>{this.props.label}</i>; }\n"
               'export function Card() { return React.createElement("i", null, this.props.label); }')
        sites = [(line, s.index("this.") + 1) for line, s in enumerate(src.splitlines(), 1) if "this." in s]
        first, badge, card = self.review(src, *sites)
        self.assertIn("instanceof", first["problem"])
        self.assertIn("constructor", first["fix"])
        self.assertEqual(first["reference"], badge["reference"])
        for component in (badge, card):
            self.assertIn("function component", component["problem"])
            self.assertNotIn("instanceof", component["problem"])

    def test_uncertain_bindings_and_other_locations_keep_the_react_guidance(self):
        for source in (self.source.replace("new Cache", "new Other"),
                       self.source.replace("Cache(v)", "Cache(Cache)"),
                       self.source.replace("function", "async function"),
                       self.source.replace("this.value", "return this.value"),
                       self.source.replace(self.guard, "// " + self.guard),
                       self.source.replace("this.value = v;", "function Badge() { return this.value; }"),
                       self.source.replace("this.value = v;", "const nested = () => this.value;"),
                       self.source + "\nCache = Other;", self.source + "\nfunction Cache() {}",
                       self.source + "\nconst = ;", self.source + "\neval(name);",
                       self.source + "\r// mixed", self.source + " " * (128 * 1024)):
            with self.subTest(source=source[:120]):
                col = source.splitlines()[2].index("this.value") + 1
                issue, = self.review(source, (3, col))
                self.assertNotIn("instanceof", issue["problem"])
        other, = self.review(self.source, (3, 4))
        self.assertNotIn("instanceof", other["problem"])
        with patch("scorer.verify_js_constructor._constructor_sites", side_effect=ValueError):
            failed, = self.review(self.source, (3, 3))
            self.assertEqual(failed["problem"], other["problem"])
        with patch.dict(os.environ, ANTI_SLOP_AST="0"):
            ordinary, = self.review(self.source, (3, 3))
            self.assertEqual(ordinary["problem"], other["problem"])
