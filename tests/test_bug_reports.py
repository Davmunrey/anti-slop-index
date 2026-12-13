# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the daily bug digest without fetching live issue content."""
import http.client
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from scripts import bug_reports as bugs

NOW = datetime(2026, 12, 13, 12, tzinfo=timezone.utc)
WHEN = "2026-12-12T01:02:03Z"
SINCE = "2026-12-06T12:00:00Z"
RUFF = "astral-sh/ruff"


def issue(number, title="Bug: unexpected result", repo=bugs.PROJECT, **fields):
    api = f"https://api.github.com/repos/{repo}"
    return {
        "number": number, "state": "open", "html_url": f"https://github.com/{repo}/issues/{number}",
        "url": f"{api}/issues/{number}", "repository_url": api, "updated_at": WHEN, "title": title,
        "labels": [], "body": "contact@example.invalid", "user": {"login": "leak"}, **fields,
    }


def page(*items, total=None, partial=False):
    return {"items": list(items), "total_count": len(items) if total is None else total, "incomplete_results": partial}


class DigestTests(unittest.TestCase):
    def test_order_filters_and_privacy(self):
        project = page(
            issue(1), issue(2, "Task regression: @leak\n::error::[link](https://leak.invalid/)"),
            issue(3, "Question", labels=[{"name": "false-positive"}, {"name": "@leak"}]),
            issue(4, "Question"), issue(5, pull_request=None), issue(6, state="closed"),
            issue(7, updated_at="2026-12-06T11:59:59Z"), issue(8, updated_at="2026-12-13T12:00:01Z"),
            issue(9, "False negative", updated_at=SINCE), issue(1),
        )
        ruff = page(issue(1, "panic", RUFF, updated_at=SINCE), issue(2, "Crashes", RUFF))
        with patch.object(bugs, "_fetch", side_effect=[project, ruff, page(), page(), page()]):
            data = bugs.collect(NOW)
        self.assertFalse(data["incomplete"])
        self.assertEqual(data["since"], SINCE)
        self.assertEqual([(r["number"], r["signal"]) for r in data["reports"]], [
            (2, "Regression"), (9, "Missed diagnostic"), (3, "False alarm"), (1, "Reported bug"),
            (2, "Crash"), (1, "Crash")])
        text = bugs.markdown(data)
        self.assertIn("5. [astral-sh/ruff#2](https://github.com/astral-sh/ruff/issues/2)", text)
        for secret in ("leak", "::error", "contact@", "false-positive", "Question", "unexpected result", WHEN):
            self.assertNotIn(secret, text + json.dumps(data))

    def test_sample_and_display_caps_are_per_source(self):
        def fetch(repo, since):
            self.assertEqual(since, SINCE)
            return page(*(issue(n, repo=repo) for n in range(1, bugs.PAGE + 1)), total=100)

        with patch.object(bugs, "_fetch", side_effect=fetch):
            data = bugs.collect(NOW)
        self.assertFalse(data["incomplete"])
        self.assertEqual(len(data["reports"]), 5 * bugs.PER_SOURCE)
        self.assertEqual(len(data["remaining"]), 5 * (bugs.PAGE - bugs.PER_SOURCE))
        all_ids = {(r["repo"], r["number"]) for r in data["reports"] + data["remaining"]}
        self.assertEqual(len(all_ids), 5 * bugs.PAGE)
        self.assertIn("225 additional matches", bugs.markdown(data))
        self.assertNotIn("unexpected result", json.dumps(data))
        for source in data["sources"]:
            self.assertEqual(source["status"], "sampled")
            self.assertEqual(source["examined"], bugs.PAGE)

    def test_malformed_items_cannot_supply_links_or_dates(self):
        invalid = page(
            issue(1, html_url="https://leak.invalid/pull/1"), issue(2, repo=RUFF), issue(3, url="leak"),
            issue(4, repository_url="leak"), issue(True), issue(0), issue(2**31), issue(5, private=True),
            issue(6, updated_at="2026-12-9T00:00:00Z"), issue(7, updated_at="2026-11-31T00:00:00Z"),
            issue(8, labels={}), issue(9, title=None), None, {}, issue(10),
        )
        with patch.object(bugs, "_fetch", side_effect=[invalid, page(), page(), page(), page()]):
            data = bugs.collect(NOW)
        self.assertEqual(data["sources"][0]["status"], "incomplete")
        self.assertEqual([r["number"] for r in data["reports"]], [10])
        self.assertNotIn("leak", bugs.markdown(data) + json.dumps(data))

    def test_missing_sources_do_not_hide_good_reports(self):
        answers = [page(issue(1), partial=True), page(total=2), page(total=False),
                   OSError("leak"), http.client.HTTPException("leak")]
        with patch.object(bugs, "_fetch", side_effect=answers):
            data = bugs.collect(NOW)
        self.assertEqual([s["status"] for s in data["sources"]], ["incomplete"] * 2 + ["unavailable"] * 3)
        self.assertIn("Incomplete search", bugs.markdown(data))
        self.assertEqual(data["reports"][0]["number"], 1)
        self.assertNotIn("leak", bugs.markdown(data) + json.dumps(data))

    @patch.dict(os.environ, {"GITHUB_TOKEN": "leak", "GH_TOKEN": "leak"})
    @patch.object(http.client, "HTTPSConnection")
    def test_anonymous_bounded_get_no_redirects(self, client):
        conn = client.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.read.return_value = b"{}"
        self.assertEqual(bugs._fetch(RUFF, SINCE), {})
        client.assert_called_once_with("api.github.com", timeout=10)
        method, path = conn.request.call_args.args
        self.assertEqual((method, urlsplit(path).path), ("GET", "/search/issues"))
        self.assertEqual(parse_qs(urlsplit(path).query), {
            "q": [f"repo:{RUFF} is:public is:issue is:open updated:>={SINCE}"],
            "sort": ["updated"], "order": ["desc"], "per_page": [str(bugs.PAGE)],
        })
        self.assertEqual(set(conn.request.call_args.kwargs["headers"]), {"Accept", "User-Agent"})
        response.read.assert_called_once_with(bugs.MAX_BYTES + 1)
        for status, body in [(302, b"{}"), (403, b"{}"), (200, b"{} "), (200, b"x")]:
            response.status, response.read.return_value = status, body
            with patch.object(bugs, "MAX_BYTES", 2), self.assertRaises(ValueError):
                bugs._fetch(RUFF, SINCE)
        self.assertEqual(conn.close.call_count, 5)

    def test_cli_writes_both_formats_even_when_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(bugs, "_fetch") as fetch:
            output = Path(tmp) / "reports"
            for partial in (False, True):
                fetch.return_value = page(partial=partial)
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(bugs.main([str(output)]), int(partial))
                data = json.loads((output / "bug-reports.json").read_text(encoding="utf-8"))
                self.assertEqual(data["incomplete"], partial)
                text = (output / "bug-reports.md").read_text(encoding="utf-8")
                self.assertEqual(text, stdout.getvalue())
                self.assertIn("No matching reports", text)
            with redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(bugs.main([str(output / "bug-reports.md")]), 2)
            self.assertIn("Cannot write", stderr.getvalue())

    def test_feature_overlap_precedes_signal_and_preserves_counterexamples(self):
        ruff = page(issue(1, "panic in an unrelated E211 rule", RUFF),
                    issue(2, "bug with F821", RUFF), issue(3, "formatter crash", RUFF),
                    issue(4, "regression", RUFF))
        browser = "microsoft/playwright"
        oxc = "oxc-project/oxc"
        ast = "ast-grep/ast-grep"
        replies = [page(issue(1)), ruff,
                   page(issue(1, "False positive: explicit-module-boundary-types", oxc),
                        issue(2, "Oxlint regression", oxc)),
                   page(issue(1, "Python bindings bug", ast)),
                   page(issue(1, "Filechooser bug @private", browser), issue(2, "WebKit crash", browser),
                        issue(3, "Regression in Chromium and Firefox", browser))]
        with patch.object(bugs, "_fetch", side_effect=replies):
            data = bugs.collect(NOW)
        rows = data["reports"]
        self.assertEqual([r["scope"] for r in rows], ["Project"] + ["Related"] * 5 + ["Unclear"] + ["Other setup"] * 4)
        self.assertEqual([r["number"] for r in rows if r["repo"] == RUFF], [2, 4, 1, 3])
        self.assertIn("E9, F, B and S", bugs.markdown(data))
        self.assertNotIn("@private", json.dumps(data))
