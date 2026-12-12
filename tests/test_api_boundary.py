# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Offline checks for the GitHub metadata client."""
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import common  # noqa: E402


class ApiBoundary(unittest.TestCase):
    def test_follow_a_rename_only_within_the_github_api(self):
        handler = common.GitHubRedirects()
        origin = "https://api.github.com"
        request = urllib.request.Request(origin + "/repos/example/old")
        renamed = origin + "/repos/example/new"
        updated = handler.redirect_request(request, None, 301, "Moved", {}, renamed)
        self.assertEqual(updated.full_url, renamed)
        for url in ["https://example.org/new", "http://api.github.com/new"]:
            with self.subTest(url=url), self.assertRaises(urllib.error.URLError):
                handler.redirect_request(request, None, 301, "Moved", {}, url)

    def test_client_uses_the_restricted_opener(self):
        with patch.object(common, "_token", return_value=None), \
                patch.object(urllib.request, "build_opener") as build:
            build.return_value.open.return_value.__enter__.return_value.read.return_value = b"{}"
            self.assertEqual(common.github_get("repos/example/library"), {})
            self.assertIsInstance(build.call_args.args[0], common.GitHubRedirects)
            request = build.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url, "https://api.github.com/repos/example/library")
            self.assertFalse(request.has_header("Authorization"))
