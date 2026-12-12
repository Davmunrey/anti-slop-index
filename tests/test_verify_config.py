# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Config reports must be useful without disclosing keys, values or parser messages."""
import json
import unittest
from unittest.mock import patch

from scorer import verify_config as config


class ConfigChecks(unittest.TestCase):
    def inspect(self, source, suffix, expected):
        tool, findings = config.inspect_config(source, suffix)
        self.assertEqual(tool, expected)
        self.assertNotIn("private", json.dumps(findings))
        for item in findings:
            self.assertEqual(set(item), {"name", "rule", "line", "column", "problem", "fix", "reference"})
            self.assertIsNone(item["reference"])
            self.assertRegex(item["name"], r"^[a-z][a-z-]+$")
            self.assertTrue(item["problem"] and item["fix"])
        return [(item["rule"], item["line"], item["column"]) for item in findings]

    def test_unknown_suffix_and_json_scalar(self):
        self.assertIsNone(config.inspect_config("{}", ".jsonc"))
        for source in ("false", "-2.3e-4", "0", "9" * 5000, '"NaN"', "null"):
            self.assertEqual(self.inspect(source, ".JSON", "json"), [])

    def test_duplicate_keys_are_decoded_and_scoped_to_their_object(self):
        source = r'[{"private": 2, "nested":{"private": "{: \" }"}}, {"private": 3}]'
        self.assertEqual(self.inspect(source, ".json", "json"), [])
        source = '{"private": 1,\n  "priva\\u0074e": 2}'
        self.assertEqual(self.inspect(source, ".json", "json"), [("json-duplicate-key", 2, 3)])

    def test_nonfinite_numbers_exclude_matching_text_in_strings(self):
        for number in ("NaN", "Infinity", "-Infinity", "-1e9999"):
            with self.subTest(number=number):
                source = '["private Infinity",\n ' + number + ']'
                self.assertEqual(self.inspect(source, ".json", "json"), [("json-nonfinite-number", 2, 2)])

    def test_syntax_and_recursion_do_not_disclose_the_input(self):
        self.assertEqual(self.inspect('{"private":\n}', ".json", "json"), [("json-invalid-syntax", 2, 1)])
        with patch.object(config.json, "loads", side_effect=RecursionError("private")):
            self.assertEqual(self.inspect("[]", ".json", "json"), [("json-nesting", 1, 1)])

    def test_one_value_per_line_including_unicode_line_separators_in_strings(self):
        text = '"private\u2028text"\r\n{"x":0}\n\n{} {}\n  NaN\n[1]\n'
        for suffix in (".ndjson", ".jsonl"):
            self.assertEqual(self.inspect(text, suffix, "json-lines"), [
                ("json-invalid-syntax", 3, 1), ("json-invalid-syntax", 4, 4), ("json-nonfinite-number", 5, 3)])

    def test_diagnostics_are_bounded(self):
        for suffix, tool, line in ((".jsonl", "json-lines", "bad"), (".yml", "yaml-basic", "\tbad")):
            errors = self.inspect((line + "\n") * 120, suffix, tool)
            self.assertEqual(len(errors), 100)
            self.assertEqual(errors[-1][1:], (100, 1))

    @unittest.skipUnless(config.tomllib, "TOML parser requires Python 3.11")
    def test_toml_parse_and_coordinates(self):
        self.assertEqual(self.inspect('[table]\nprivate = "ok"', ".toml", "tomllib"), [])
        self.assertEqual(self.inspect('private = [\n bad 3]', ".toml", "tomllib"), [
            ("toml-invalid-syntax", 2, 2)])
        self.assertEqual(self.inspect('private = [', ".toml", "tomllib"), [("toml-invalid-syntax", 1, 12)])
        for error, rule in ((RecursionError, "toml-nesting"), (ValueError, "toml-value-limit")):
            with patch.object(config.tomllib, "loads", side_effect=error("private")):
                self.assertEqual(self.inspect("", ".toml", "tomllib"), [(rule, 1, 1)])

    @patch.object(config, "tomllib", None)
    def test_toml_fallback_reports_its_limited_scope_and_skips_multiline_content(self):
        text = 's = """\nprivate =\n[missing\n"""\nval = """ok"""\n[unfinished\nname = # private\n'
        self.assertEqual(self.inspect(text, ".toml", "toml-basic"), [
            ("toml-table-header", 6, 1), ("toml-missing-value", 7, 7)])
        self.assertEqual(self.inspect("arr = [\n [\n 1\n ]\n]\n", ".toml", "toml-basic"), [])

    def test_yaml_ignores_scalar_data_and_flags_only_structural_lines(self):
        text = ("run: |2- # private\n  \tcode\n  name: value: text\n\n# private\n"
                "message: >\n  skip: a: b\n \tbad: private\n  - item: text: private")
        for suffix in (".yaml", ".yml", ".cff"):
            self.assertEqual(self.inspect(text, suffix, "yaml-basic"), [
                ("yaml-tab-indent", 8, 2), ("yaml-extra-colon", 9, 15)])

    def test_yaml_keeps_quoted_and_flow_values_and_urls(self):
        text = ('name: "value: text"\nlink: https://example.org\n'
                'object: {key: value}\npath: value # extra: data\n')
        self.assertEqual(self.inspect(text, ".yml", "yaml-basic"), [])
