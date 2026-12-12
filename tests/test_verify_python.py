# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The Python checker's process and diagnostic contract, without requiring Ruff."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scorer"))
import verify_python  # noqa: E402


class VerifyPython(unittest.TestCase):
    def setUp(self):
        process = patch.object(verify_python.subprocess, "run")
        self.run = process.start()
        self.addCleanup(process.stop)
        self.issue = {"code": "F821", "name": "undefined-name", "location": {"row": 1, "column": 7},
                      "filename": "/private/file.py", "message": "Undefined name: example",
                      "fix": {"message": "private suggestion"}}

    def check(self, status, output):
        self.run.return_value = subprocess.CompletedProcess(["ruff"], status, output)
        return verify_python.check_python("print(example)\n", ".py")

    def test_only_stdin_carries_source_in_an_empty_temporary_directory(self):
        source = "café = 1\n"
        for suffix in (".py", ".pyi"):
            with self.subTest(suffix=suffix):
                def inspect(command, expected_suffix=suffix, **kwargs):
                    folder = Path(kwargs["cwd"])
                    self.assertNotEqual(folder, Path.cwd())
                    self.assertEqual(list(folder.iterdir()), [])
                    self.assertEqual(command, [
                        "ruff", "check", "--isolated", "--no-cache", "--ignore-noqa",
                        "--select", "E9,F,B,S", "--output-format", "json", "--stdin-filename",
                        "input" + expected_suffix, "-",
                    ])
                    self.assertEqual(kwargs["input"], source)
                    self.assertEqual(kwargs["encoding"], "utf-8")
                    self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
                    self.assertFalse(kwargs.get("shell"))
                    self.assertNotIn("GH_TOKEN", kwargs["env"])
                    self.assertTrue(0 < kwargs["timeout"] <= 30)
                    return subprocess.CompletedProcess(command, 0, "[]")

                self.run.side_effect = inspect
                self.assertEqual(verify_python.check_python(source, suffix), [])
                self.assertFalse(Path(self.run.call_args.kwargs["cwd"]).exists())

    def test_only_rule_id_slug_and_location_leave_the_checker(self):
        rules = [("F821", "undefined-name"), ("S101", "assert"), ("B006", "mutable-parameter-default"),
                 ("E902", "io-error"), ("invalid-syntax", "invalid-syntax")]
        items = [dict(self.issue, code=code, name=name) for code, name in rules]
        self.assertEqual(self.check(1, json.dumps(items)), [
            {"rule": code, "name": name, "line": 1, "column": 7} for code, name in rules
        ])

    def test_parser_error_with_legacy_null_code_or_explicit_name(self):
        items = [{"code": None, "location": self.issue["location"]},
                 {"name": "invalid-syntax", "location": self.issue["location"]},
                 {"code": "invalid-syntax", "location": self.issue["location"]}]
        expected = {"rule": "invalid-syntax", "name": "invalid-syntax", "line": 1, "column": 7}
        self.assertEqual(self.check(1, json.dumps(items)), [expected] * 3)

    def test_missing_or_invalid_rule_name_is_incomplete(self):
        missing = dict(self.issue)
        del missing["name"]
        names = (None, 42, "", "0-name", "Unused", "two words", "a" * 92, "../path", "name\n")
        for bad in [missing] + [dict(self.issue, name=name) for name in names]:
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, r"^Ruff returned an invalid report\.$"):
                    self.check(1, json.dumps([bad]))

    def test_errors_and_inconsistent_status_never_count_as_clean(self):
        report = json.dumps([self.issue])
        for status, output in ((0, ""), (0, "private text"), (0, "null"), (0, "{}"),
                               (0, report), (1, "[]"), (2, "[]"), (-9, report),
                               (1, "[" * 5000 + "]" * 5000)):
            with self.subTest(status=status, output=output[:10]):
                with self.assertRaisesRegex(ValueError, r"^Ruff returned an invalid report\.$"):
                    self.check(status, output)

    def test_rejects_ambiguous_or_non_json_diagnostics(self):
        for fields in ('"code":"F821","code":"F401"', '"code":"F821","value":NaN'):
            report = '[{' + fields + ',"name":"undefined-name","location":{"row":1,"column":7}}]'
            with self.assertRaisesRegex(ValueError, r"^Ruff returned an invalid report\.$"):
                self.check(1, report)

    def test_a_single_malformed_finding_invalidates_the_whole_report(self):
        for bad in (None, {}, {"location": self.issue["location"]}, dict(self.issue, location=[]),
                    dict(self.issue, code=None, name="undefined-name"), dict(self.issue, code=1),
                    dict(self.issue, code="F821\nprivate"), dict(self.issue, code="invalid"),
                    dict(self.issue, location={"row": 1}), dict(self.issue, location={"row": True, "column": 4}),
                    dict(self.issue, location={"row": 1, "column": 0})):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, r"^Ruff returned an invalid report\.$"):
                    self.check(1, json.dumps([self.issue, bad]))

    def test_rejects_an_unrecognized_suffix_before_invoking_ruff(self):
        with self.assertRaisesRegex(ValueError, "^Expected a Python file or stub"):
            verify_python.check_python("", ".txt")
        self.run.assert_not_called()

    def test_missing_tool_and_timeout_reach_the_caller(self):
        for error in (FileNotFoundError(), subprocess.TimeoutExpired("ruff", 15)):
            with self.subTest(error=type(error)):
                self.run.side_effect = error
                with self.assertRaises(type(error)):
                    verify_python.check_python("", ".py")
                self.assertFalse(Path(self.run.call_args.kwargs["cwd"]).exists())
