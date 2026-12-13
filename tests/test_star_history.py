# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Use dated fixtures and mocked public metadata. No clock, Git or network is required."""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from datetime import date, timedelta
import io
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import unittest
from unittest.mock import call, patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import star_history as stars  # noqa: E402

TODAY = date(2026, 12, 13)
A, B = "Team/Source", "Team/Another"


def ago(days):
    return (TODAY - timedelta(days=days)).isoformat()


def public(name, count):
    return {"full_name": name, "stargazers_count": count, "private": False}


class StarHistory(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.today = stack.enter_context(patch.object(stars, "_today", return_value=TODAY))
        self.get = stack.enter_context(patch.object(stars, "github_get"))
        stack.enter_context(patch.dict(os.environ, GH_TOKEN=secrets.token_urlsafe(16), GITHUB_TOKEN=""))
        self.logs = io.StringIO()
        stack.enter_context(redirect_stdout(self.logs))
        stack.enter_context(redirect_stderr(self.logs))

    def test_exact_deltas_including_zero_and_a_repository_absent_today(self):
        data = {ago(0): {A: 10, B: 0}, ago(1): {A.lower(): 11, B: 0},
                ago(7): {A: 4, B: 3}, ago(30): {A: 0, "Other/Repo": 7}}
        trends = stars.analytics(data)
        self.assertEqual(trends["date"], ago(0))
        self.assertEqual(trends["repos"][A], dict(stars=10, d1=-1, d7=6, d30=10))
        self.assertEqual(trends["repos"][B], dict(stars=0, d1=0, d7=-3, d30=None))
        self.assertEqual(trends["repos"]["Other/Repo"], dict(stars=None, d1=None, d7=None, d30=None))
        self.get.assert_not_called()

    def test_missing_days_and_per_repo_gaps_never_use_the_closest_date(self):
        data = {ago(n): {A: n} for n in (0, 2, 6, 8, 29, 31)}
        data[ago(7)] = {B: 10}
        trends = stars.analytics(data, [A])
        self.assertEqual(trends["repos"], {A: dict(stars=0, d1=None, d7=None, d30=None)})

    def test_two_folders_one_lookup_and_a_retry_keeps_the_first_valid_read(self):
        previous = {ago(60): {A: 1}, ago(59): {A: 2, "Old/Gone": 5}, ago(20): {"Old/Gone": 7},
                    ago(0): {B: 12, A: 8}}
        self.get.side_effect = [public(A.upper(), 15), None]
        result = stars.update(previous, [A, A.lower(), B])
        self.assertEqual(result, {ago(59): {A: 2}, ago(0): {A: 15, B: 12}})
        self.assertEqual(self.get.call_args_list, [call("repos/" + A), call("repos/" + B)])
        self.assertEqual(previous[ago(0)][A], 8)

    def test_private_redirected_and_unavailable_repositories_stay_absent(self):
        responses = [None, dict(public(B, 2), private=True), dict(public(B, 2), visibility="internal"),
                     public("Else/New", 5), public(B, False), public(B, -1), {"full_name": B},
                     HTTPError("private", 502, "private", {}, io.BytesIO()), TimeoutError("private")]
        for error in responses:
            with self.subTest(error=error):
                self.get.side_effect = [public(A, 0), error]
                result = stars.update({ago(1): {B: 9}}, [A, B])
                if isinstance(error, HTTPError):
                    self.assertTrue(error.closed)
                self.assertEqual(result[ago(0)], {A: 0})
                self.assertIsNone(stars.analytics(result)["repos"][B]["d1"])
        self.assertNotIn("private", self.logs.getvalue())

    def test_auth_failures_and_utc_rollover_abort_publication(self):
        old = {ago(1): {A: 9}}
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(ValueError):
            stars.update(old, [A])
        self.get.assert_not_called()
        for code in (401, 403, 429):
            error = HTTPError("private", code, "private", {}, io.BytesIO())
            self.get.side_effect = [public(A, 11), error]
            with self.assertRaisesRegex(ValueError, "denied"):
                stars.update(old, [A, B])
            self.assertTrue(error.closed)
        self.get.side_effect = [None, public(A, 9)]
        with self.assertRaisesRegex(ValueError, "No verifiable"):
            stars.update(old, [A])
        self.today.side_effect = [TODAY, TODAY + timedelta(days=1)]
        with self.assertRaisesRegex(ValueError, "midnight"):
            stars.update(old, [A])

    def test_reject_bad_history_and_malformed_catalog_before_network(self):
        for history in ([], {}, {ago(-1): {A: 1}}, {"2026-02-30": {A: 1}}, {"20261213": {A: 1}},
                        {"0001-01-01": {A: 1}}, {ago(0): {A: True}}, {ago(0): {A: 2**31}},
                        {ago(0): {A: 1, A.lower(): 2}}, {ago(0): []}, {ago(0): {"A/..": 10}}):
            with self.assertRaises(ValueError):
                stars.update(history, [A])
        for repos in ([], [A, "owner/name?token"], ["user/."]):
            with self.assertRaises(ValueError):
                stars.update({ago(1): {A: 1}}, repos)
        self.get.assert_not_called()

    def test_cli_writes_two_json_files_and_filters_web_entries(self):
        entries = [(None, {"repo": A}), (None, {"repo": A, "path": "lib"}), (None, {"url": "example"})]
        with tempfile.TemporaryDirectory() as root, patch.object(stars, "load_entries", return_value=entries):
            source, out = Path(root) / "old.json", Path(root) / "out"
            source.write_text(json.dumps({ago(1): {A: 7}}))
            self.get.return_value = public(A, 4)
            self.assertEqual(stars.main([str(source), str(out)]), 0)
            self.get.assert_called_once_with("repos/" + A)
            history = json.loads((out / "history.json").read_text())
            self.assertEqual(history, {ago(1): {A: 7}, ago(0): {A: 4}})
            self.assertEqual(json.loads((out / "trends.json").read_text()), stars.analytics(history))
            self.assertEqual(len((out / "history.json").read_text().splitlines()), 4)

    def test_no_outputs_when_previous_json_is_corrupt_or_either_history_exceeds_budget(self):
        with tempfile.TemporaryDirectory() as root, patch.object(stars, "MAX_BYTES", 60), \
                patch.object(stars, "load_entries", return_value=[(None, {"repo": A})]):
            source, out = Path(root) / "old.json", Path(root) / "out"
            self.get.return_value = public(A, 14)
            for text in ("private" * 10, '{"private":5,"private":7}', json.dumps({ago(1): {A: 1}})):
                source.write_text(text)
                self.assertEqual(stars.main([str(source), str(out)]), 1)
                self.assertFalse(out.exists())
            self.get.assert_called_once()
            self.assertNotIn("private", self.logs.getvalue())

    def test_publisher_does_not_run_repository_or_data_branch_code(self):
        workflow = (ROOT / ".github/workflows/stars.yml").read_text()
        collect, publish = workflow.split("\n  publish:\n")
        self.assertIn('cron: "41 3 * * *"', collect)
        self.assertIn("branches: [main]", collect)
        self.assertIn("contents: read", collect)
        self.assertNotIn("contents: write", collect)
        self.assertIn("contents: write", publish)
        self.assertIn("needs: collect", publish)
        self.assertNotIn("checkout", publish)
        self.assertNotIn("python", publish)
        self.assertIn('test "$(git rev-parse FETCH_HEAD)" = "$PREVIOUS"', publish)
        self.assertIn('git push origin "$commit:refs/heads/star-history"', publish)
        self.assertNotIn("--force", publish)
