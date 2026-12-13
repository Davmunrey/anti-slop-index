# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the public CLI and the arguments passed to each local reader."""
from contextlib import redirect_stdout
import io
import unittest
from unittest.mock import patch

from scorer.web import code_main


class ReviewCommands(unittest.TestCase):
    def test_public_help_lists_the_commands(self):
        for command in ([], ["graph"], ["generate-tests"]):
            with self.subTest(command=command), redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit) as exc:
                code_main(command + ["--help"])
            self.assertEqual(exc.exception.code, 0)
            for name in command or ["graph", "generate-tests"]:
                self.assertIn(name, out.getvalue())

    def test_delegate_arguments_and_propagate_incomplete_status(self):
        for name, module, args in [
            ("graph", "repo_graph", ["--repo", "app=./app", "--dependents", "app:prices.py"]),
            ("generate-tests", "generate_tests", ["pricing.py", "--contracts", "rules.json"]),
        ]:
            with self.subTest(command=name), patch(f"scorer.{module}.main", return_value=2) as run:
                self.assertEqual(code_main([name, *args]), 2)
                run.assert_called_once_with(args)
