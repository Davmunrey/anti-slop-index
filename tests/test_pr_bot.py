# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the read and publish boundaries without credentials or network calls."""
import hashlib
import io
import json
import os
import secrets
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, call

from scorer import pr_bot as bot

SHA = "abcde" * 8
BODY = bot.MARKER + "\n### Anti-Slop review"
INFO = {"state": "open", "head": {"sha": SHA}}
REAL = {"id": 123, "body": BODY, "user": {"login": "github-actions[bot]"}}
OTHER = dict(REAL, id=1, user={"login": "someone"})
COMMENTS = "issues/42/comments"


@patch.dict(os.environ, GITHUB_REPOSITORY="owner/demo", GH_TOKEN=secrets.token_urlsafe(16), PR_NUMBER="42")
class Bot(unittest.TestCase):
    @patch("http.client.HTTPSConnection")
    def test_api_does_not_redirect_or_log_responses(self, https):
        connection = https.return_value
        reply = connection.getresponse.return_value
        reply.status = 201
        reply.getheader.return_value = None
        reply.read.return_value = b'{"ok":true}'
        self.assertEqual(bot.request(COMMENTS, "POST", BODY), {"ok": True})
        https.assert_called_once_with("api.github.com", timeout=20)
        method, url, data, headers = connection.request.call_args.args
        self.assertEqual((method, url), ("POST", "/repos/owner/demo/" + COMMENTS))
        self.assertEqual(json.loads(data), {"body": BODY})
        self.assertEqual(headers["Authorization"], "Bearer " + os.environ["GH_TOKEN"])
        for status, data, error in [(301, b"secret", OSError), (403, b"secret", OSError),
                                    (200, b"secret", ValueError), (200, b"x" * (bot.MAX_BYTES + 1), OverflowError)]:
            reply.status, reply.read.return_value = status, data
            with self.assertRaises(error) as failure:
                bot.request("pulls/42")
            self.assertNotIn("secret", str(failure.exception))
        self.assertEqual(connection.close.call_count, 5)
        with patch.dict(os.environ, GITHUB_REPOSITORY="../other/path"), self.assertRaises(ValueError):
            bot.request(COMMENTS)

    @patch("scorer.pr_bot.request")
    def test_create_ignores_forged_marker_and_other_bot_messages(self, api):
        api.side_effect = [[OTHER, dict(REAL, body=None)], INFO, {}]
        bot.publish(42, SHA, BODY)
        self.assertEqual(api.call_args_list, [call(COMMENTS + "?per_page=100&page=1"),
                                               call("pulls/42"), call(COMMENTS, "POST", BODY)])

    @patch("scorer.pr_bot.request")
    def test_update_one_comment_after_pagination(self, api):
        api.side_effect = [[OTHER] * 100, [REAL], INFO, {}]
        with patch.dict(os.environ, REVIEW=json.dumps({"sha": SHA, "body": BODY, "needs_review": False})):
            bot.main("publish")
        self.assertEqual(api.call_args_list[1], call(COMMENTS + "?per_page=100&page=2"))
        api.assert_called_with("issues/comments/123", "PATCH", BODY)

    @patch("scorer.pr_bot.request")
    def test_no_write_when_stale_ambiguous_closed_or_missing(self, api):
        for state in [dict(INFO, state="closed"), dict(INFO, head={"sha": "d" * 40})]:
            api.side_effect = [[], state]
            with self.assertRaisesRegex(ValueError, "stale"):
                bot.publish(42, SHA, BODY)
        api.side_effect = [[OTHER] * 100] * 10
        with self.assertRaisesRegex(ValueError, "duplicate"):
            bot.publish(42, SHA, BODY)
        for sha, content in [(SHA, ""), ("0", BODY)]:
            with self.assertRaises(ValueError):
                bot.publish(42, sha, content)
        for args in api.call_args_list:
            self.assertEqual(len(args.args), 1)

    @patch("scorer.pr_bot.scan")
    def test_only_a_comment_can_request_a_focused_answer(self, scan):
        scan.return_value = dict(sha=SHA, files=[], removed=0, unscanned=1)
        with tempfile.TemporaryDirectory() as folder:
            for event in ("issue_comment", "workflow_dispatch"):
                out = Path(folder) / event
                with patch.dict(os.environ, GITHUB_OUTPUT=str(out), GITHUB_EVENT_NAME=event, REVIEW_QUESTION="coverage"):
                    bot.main("scan")
                result = json.loads(out.read_text().split("=", 1)[1])
                self.assertEqual("What still needs manual review?" in result["body"], event == "issue_comment")
                self.assertTrue(result["needs_review"])
                self.assertEqual(result["sha"], SHA)

    @patch("scorer.pr_bot.scan")
    @patch.dict(os.environ, GITHUB_EVENT_NAME="issue_comment")
    def test_scan_writes_one_json_line_and_cannot_publish(self, scan):
        scan.return_value = dict(sha=SHA, files=[], removed=0, unscanned=1)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "output"
            with patch.dict(os.environ, GITHUB_OUTPUT=str(out)):
                bot.main("scan")
            line, = out.read_text(encoding="utf-8").splitlines()
            key, value = line.split("=", 1)
            self.assertEqual(key, "review")
            data = json.loads(value)
            self.assertEqual(data["sha"], SHA)
            self.assertTrue(data["body"].startswith(BODY))
            self.assertTrue(data["needs_review"])
            scan.assert_called_once()
            get, number = scan.call_args.args
            self.assertEqual(number, 42)
            self.assertIsInstance(get.__self__, bot.ReadBudget)
            self.assertEqual(scan.call_args.kwargs["read_large"], get.__self__.raw)
            self.assertEqual(scan.call_args.kwargs["read_many"], bot.read_texts)
        with self.assertRaises(ValueError):
            bot.main("unknown")
        with patch.dict(os.environ, PR_NUMBER="0"), self.assertRaises(ValueError):
            bot.main("publish")

    @patch("scorer.pr_bot.publish")
    def test_findings_or_missing_decision_fail_only_after_the_comment(self, publish):
        for result in (True, None, "false"):
            with patch.dict(os.environ, REVIEW=json.dumps(dict(sha=SHA, body=BODY, needs_review=result))):
                with self.assertRaisesRegex(SystemExit, "Review required"):
                    bot.main("publish")
            publish.assert_called_with(42, SHA, BODY)

    def test_decision_is_independent_of_the_display_limit(self):
        clean = dict(file="readme.md", tool="Markdown links", status="passed", findings=[])
        report = dict(sha=SHA, files=[clean] * 100, unscanned=0)
        self.assertFalse(bot.needs_review(report))
        self.assertTrue(bot.needs_review(dict(report, files=[])))
        self.assertTrue(bot.needs_review(dict(report, unscanned=1)))
        for extra in (dict(clean, status="incomplete"), dict(clean, findings=[{}])):
            self.assertTrue(bot.needs_review(dict(report, files=report["files"] + [extra])))
        removed = dict(clean, status="removed")
        self.assertFalse(bot.needs_review(dict(report, files=[removed])))
        report["files"].extend([dict(clean, file="@somebody|<br>\n" + "x" * 280), dict(clean, file="last.md")])
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "summary.md"
            with patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(out)):
                bot.write_summary(report)
            text = out.read_text(encoding="utf-8")
            self.assertEqual(text.count("readme.md"), 100)
            self.assertIn("last.md", text)
            self.assertNotIn("@somebody", text)
            self.assertNotIn("<br>", text)
        with patch.dict(os.environ, GITHUB_STEP_SUMMARY=""):
            bot.write_summary(report)

    @patch("scorer.pr_bot.time.sleep")
    @patch("http.client.HTTPSConnection")
    def test_raw_recovery_validates_the_size_and_retries_only_reads(self, https, sleep):
        connection = https.return_value
        reply = connection.getresponse.return_value
        retry = type("Retry", (), {"status": 503})()
        connection.getresponse.side_effect = [retry, reply, retry, reply, reply, reply]
        reply.status = 200
        reply.read.return_value = b"{}"
        headers = {"Content-Length": "2"}
        reply.getheader.side_effect = headers.get
        result = bot.read_raw("settings.json", SHA)
        self.assertEqual(result["status"], "passed")
        self.assertIn("raw+json", connection.request.call_args.args[3]["Accept"])
        with self.assertRaises(ConnectionError):
            bot.request(COMMENTS, "POST", BODY)
        sleep.assert_called_once_with(1)
        headers["Content-Length"] = "4"
        self.assertEqual(bot.read_raw("x.json", SHA)["status"], "incomplete")
        headers["Content-Length"] = str(bot.verify.LIMIT + 1)
        reply.read.side_effect = [b"raw", b""]
        result = bot.read_raw("large.txt", SHA)
        self.assertEqual(result["level"], "partial")
        self.assertFalse(result["read_complete"])
        headers["Content-Length"] = "-1"
        self.assertEqual(bot.read_raw("bad.txt", SHA)["status"], "incomplete")
        with self.assertRaises(ValueError):
            bot.read_raw("x.txt", "untrusted")

    @patch("http.client.HTTPSConnection")
    def test_partial_or_unexpected_get_responses_never_reach_a_checker(self, https):
        reply = https.return_value.getresponse.return_value
        for status, headers in ((206, {}), (204, {}), (200, {"Content-Range": "bytes 0-1/4"})):
            with self.subTest(status=status):
                reply.status = status
                reply.getheader.side_effect = headers.get
                with self.assertRaisesRegex(ValueError, "complete GitHub response"):
                    bot.request("pulls/42")
                self.assertEqual(bot.read_raw("sample.json", SHA)["status"], "incomplete")
                reply.read.assert_not_called()

    @patch("http.client.HTTPSConnection")
    def test_unknown_length_short_reads_still_get_full_checks_at_the_limit(self, https):
        reply = https.return_value.getresponse.return_value
        reply.status = 200
        reply.getheader.return_value = None
        reply.read.side_effect = [b"{", b"}", b""]
        with patch.object(bot.verify, "LIMIT", 2), patch.object(bot.verify, "review_bytes",
                                                               wraps=bot.verify.review_bytes) as full:
            result = bot.read_raw("settings.json", SHA)
        full.assert_called_once_with("settings.json", b"{}")
        self.assertEqual(result["status"], "passed")
        self.assertEqual(reply.read.call_args_list, [call(3), call(2), call(1)])

    @patch("http.client.HTTPSConnection")
    def test_large_unknown_length_replays_the_prefix_once_and_bounds_each_read(self, https):
        reply = https.return_value.getresponse.return_value
        reply.status = 200
        reply.getheader.return_value = None
        data = b"prefix" + b"a" * bot.verify.LIMIT + b"tail"
        reply.read.side_effect = io.BytesIO(data).read
        result = bot.read_raw("large.txt", SHA)
        self.assertEqual(result["level"], "partial")
        self.assertTrue(result["read_complete"])
        self.assertEqual(result["bytes_read"], len(data))
        self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())
        self.assertTrue(all(0 < c.args[0] <= bot.CHUNK_SIZE for c in reply.read.call_args_list))

    @patch("http.client.HTTPSConnection")
    def test_budget_keeps_final_check_and_avoids_retries_when_rate_limited(self, https):
        response = https.return_value.getresponse.return_value
        response.read.return_value = b"{}"
        for code, headers in [(200, {"X-RateLimit-Remaining": "8"}), (429, {}), (403, {"Retry-After": "30"})]:
            with self.subTest(code=code):
                session = bot.ReadBudget()
                https.reset_mock()
                response.status = code
                response.getheader.side_effect = headers.get
                if code == 200:
                    self.assertEqual(session.get("pulls/7"), {})
                else:
                    with self.assertRaises(OSError):
                        session.get("git/blobs/" + SHA)
                self.assertEqual(session.raw("demo.txt", SHA)["status"], "incomplete")
                with self.assertRaises(OSError):
                    session.get("pulls/7/files?per_page=100")
                self.assertEqual(https.call_count, 1)
                response.status = 200
                self.assertEqual(session.get("pulls/7"), {})
                self.assertEqual(https.call_count, 2)

    def test_actual_event_head_and_summary_guidance_for_late_files(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "event.json"
            with patch.dict(os.environ, GITHUB_EVENT_NAME="pull_request", GITHUB_EVENT_PATH=str(path)):
                path.write_text(json.dumps({"pull_request": INFO}))
                self.assertEqual(bot.event_head(), SHA)
                path.write_text(json.dumps({"pull_request": {"head": {"sha": "wrong"}}}))
                with self.assertRaises(ValueError):
                    bot.event_head()
            out = Path(folder) / "summary.md"
            with patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(out)):
                files = [bot.verify.unavailable(str(i), "Unreadable.", "Retry locally.") for i in range(101)]
                bot.write_summary(dict(sha=SHA, files=files, unscanned=0))
            summary = out.read_text()
            self.assertEqual(summary.count("Retry locally."), 1)
            self.assertIn("`100` | unreadable | incomplete (1)", summary)

    def test_summary_retains_diagnostic_locations_beyond_the_pr_preview(self):
        issues = [dict(line=i, column=7, rule="F821", scope="changed", problem="Unknown name.",
                       fix="Check the import.", message="private snippet") for i in range(1, 14)]
        issues.append(dict(line=14, column=3, rule="test|`", scope="context", problem="Review @user\n<details>",
                           fix="Fix | markup."))
        report = dict(sha=SHA, removed=0, unscanned=0, files=[
            dict(file="prices.py", tool="ruff", status="findings", findings=issues),
            dict(file="a|`@team.py", tool="ruff", status="findings", findings=issues[:1]),
        ])
        self.assertNotIn("prices.py:13:7", bot.render(report, 42))
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "summary.md"
            with patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(out)):
                bot.write_summary(report)
            summary = out.read_text(encoding="utf-8")
        self.assertIn(f"[`prices.py:13:7`](https://github.com/owner/demo/blob/{SHA}/prices.py#L13)", summary)
        self.assertIn("`F821` · Unknown name. **Fix** Check the import.", summary)
        self.assertIn("prices.py:14:3", summary)
        self.assertLess(summary.index("a%7C%60%40team.py:1:7"), summary.index("prices.py:14:3"))
        for raw in ("private snippet", "@team", "@user", "test|`", "Fix |", "Review @user\n<details>"):
            self.assertNotIn(raw, summary)

    def test_summary_keeps_change_details_beyond_the_comment_preview(self):
        files = [dict(file=f"source/{n}.py", tool="ruff", status="passed", findings=[],
                      change=dict(summary="Changed a function.", check=f"Verify input {n}.", line=n))
                 for n in range(1, 6)]
        files.append(dict(file="old\n@team.py", tool="deletion", status="removed", findings=[],
                          change=dict(summary="Removed.", check="Check remaining imports.\n@team <br>")))
        files.append(dict(file="legacy.md", tool="text", status="passed", findings=[]))
        report = dict(sha=SHA, removed=1, unscanned=0, files=files)
        self.assertNotIn("Verify input 5.", bot.render(report, 42))
        summary = "\n".join(bot._summary_rows(report))
        changes = summary.split("#### What changed")[1]
        self.assertEqual(changes.count("Suggested check"), 6)
        self.assertIn(f"/blob/{SHA}/source/5.py#L5", changes)
        self.assertIn("Verify input 5.", changes)
        self.assertIn("Check remaining imports.", changes)
        self.assertNotIn("@team", changes)
        self.assertNotIn("<br>", changes)

    def test_hunk_details_follow_all_file_summaries_and_show_the_limit(self):
        section = dict(old_start=1, new_start=1, added=1, removed=1, summary="A comparison changed.",
                       check="Test equality.")
        docs = dict(section, summary="Changed documentation.", check="Verify the link.")
        changes = [dict(summary="Changed code.", check="Review the edits.", hunks=3, sections_omitted=1,
                        sections=[section, dict(section, old_start=8, new_start=8, line=10, check="Check the fee.")]),
                   dict(docs, hunks=2, sections=[docs, dict(docs, old_start=10, new_start=10)])]
        files = [dict(file=name, tool="text", status="passed", findings=[], change=changes[i])
                 for i, name in enumerate(("tax.py", "docs.md"))]
        report = dict(sha=SHA, removed=0, unscanned=0, files=files)
        self.assertNotIn("Check the fee.", bot.render(report, 42))
        summary = "\n".join(bot._summary_rows(report))
        self.assertLess(summary.index("Verify the link."), summary.index("Hunk 1"))
        self.assertEqual(summary.count("#### Diff hunks"), 1)
        self.assertEqual(summary.count("Hunk 2"), 2)
        self.assertEqual(summary.count("Verify the link."), 1)
        for label in ("Hunk 2", "tax.py#L10", "Test equality.", "Check the fee.", "Showing 2 of 3 hunks"):
            self.assertIn(label, summary)

    def test_oversized_summary_preserves_all_paths_and_marks_truncated_details(self):
        issue = dict(line=1, column=2, rule="F821", problem="Undefined name.", fix="Check the spelling.")
        files = [dict(file="é" * 100 + f"/{i}.py", tool="ruff", status="findings", findings=[issue] * 100)
                 for i in range(3000)]
        report = dict(sha=SHA, files=files, unscanned=0)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "summary.md"
            with patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(out)):
                out.write_bytes(b"Earlier step output.\n" * 100)
                bot.write_summary(report)
                summary = out.read_text(encoding="utf-8")
                self.assertLess(out.stat().st_size, 1024 * 1024)
                self.assertIn("/2999.py` | ruff | findings | 100", summary)
                self.assertIn("Check the spelling.", summary)
                self.assertIn("Summary truncated.", summary)
                self.assertIn("slop-code verify", summary)
                out.write_bytes(b"x" * (1024 * 1024 - 5))
                bot.write_summary(report)
                self.assertEqual(out.stat().st_size, 1024 * 1024 - 5)
