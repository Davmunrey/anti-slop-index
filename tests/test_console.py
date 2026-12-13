# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Run the same commands with a fresh private data directory."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

from scorer import console, console_store


class ConsoleCommands(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "nested" / "test.sqlite3"
        database = patch.dict(os.environ, ANTI_SLOP_DB=str(self.path))
        database.start()
        self.addCleanup(database.stop)

    def invoke(self, *args, status=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(console.main(list(args)), status)
        self.last = err.getvalue()
        return out.getvalue().strip()

    def test_owner_keys_and_failures(self):
        token = self.invoke("init", "Payments")
        self.assertEqual(self.invoke("init", "PAYMENTS", status=2), "")
        other = self.invoke("recover", "payments")
        self.assertNotEqual(token, other)
        for key in [other, token]:
            self.assertEqual(console_store.Store(self.path).request(key, "state", {})["team"], "Payments")
        with patch.object(console_store.Store, "recover", side_effect=OSError):
            self.invoke("recover", "Payments", status=2)
        self.assertIn("permissions", self.last)
        self.invoke("serve", "--port", "-1", status=2)
        self.assertIn("65535", self.last)

    def test_bad_arguments_never_print_secrets_or_issue_owner_keys(self):
        for args in (("start", "--host", "private"), ("start", "--host", "::1%private"),
                     ("start", "--port", "private"), ("unknown-private",)):
            self.assertEqual(self.invoke(*args, status=2), "")
            self.assertNotIn("private", self.last)
            self.assertFalse(self.path.exists())

    @patch.object(console.console_http._Server, "serve_forever")
    def test_existing_database_commands_never_create_files_or_directories(self, serve):
        for args in (("serve", "--port", "0"), ("recover", "Payments")):
            self.assertEqual(self.invoke(*args, status=2), "")
            self.assertFalse(self.path.parent.exists())

        self.path.parent.mkdir()
        console_store.Store(self.path)
        self.assertEqual(self.invoke("serve", "--port", "0", status=2), "")
        self.assertIn("Initialize a team", self.last)
        serve.assert_not_called()

    def test_start_creates_one_team_and_never_reissues_its_secret(self):
        with patch.object(console.console_http, "make_server") as make:
            server = make.return_value.__enter__.return_value
            server.server_port = 3210
            server.serve_forever.side_effect = KeyboardInterrupt
            token = self.invoke("start")
            make.assert_called_once_with("127.0.0.1", 8787, self.path)
            self.assertNotIn(token, self.last)
            self.assertIn("127.0.0.1:3210", self.last)
            self.assertEqual(console_store.Store(self.path).request(token, "state", {})["team"], "Personal")
            self.assertEqual(self.invoke("start", "--host", "::1"), "")
            self.assertIn("[::1]", self.last)
            server.serve_forever.side_effect = None
            self.assertEqual(self.invoke("serve", "--host", "192.0.2.1"), "")
            self.assertIn("HTTPS", self.last)

    def test_module_and_push_delegate(self):
        with patch.object(console.console_push, "main", return_value=2) as push:
            self.invoke("push", "--label", "Test", status=2)
            push.assert_called_once_with(["--label", "Test"])
        with patch.object(sys, "argv", ["slop-console", "init", "Example"]), redirect_stdout(StringIO()) as out, \
                patch.dict(sys.modules), self.assertRaises(SystemExit) as done:
            del sys.modules["scorer.console"]
            runpy.run_module("scorer.console", run_name="__main__")
        self.assertEqual(done.exception.code, 0)
        self.assertTrue(out.getvalue().startswith("asi_"))
