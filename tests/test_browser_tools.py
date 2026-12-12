# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the browser checkers without a socket, browser, or Node installation."""
import errno
import io
import json
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, call, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_site_browser as site  # noqa: E402
import check_web_rules as web  # noqa: E402


class BrowserCommands(unittest.TestCase):
    def test_missing_browser_prints_usage_before_starting_a_server(self):
        with patch.object(sys, "argv", ["check_site_browser.py"]), \
                patch("http.server.ThreadingHTTPServer") as server, \
                redirect_stderr(io.StringIO()) as errors, self.assertRaises(SystemExit) as exit_code:
            runpy.run_path(site.__file__, run_name="__main__")
        self.assertEqual(exit_code.exception.code, 2)
        self.assertIn("check_site_browser.py", errors.getvalue())
        self.assertRegex(errors.getvalue().splitlines()[-1], r"\bbrowser\b")
        server.assert_not_called()

    def test_web_help_explains_archive_flag_without_running_node(self):
        with patch.object(sys, "argv", ["check_web_rules.py", "--help"]), \
                patch.object(subprocess, "run") as node, \
                redirect_stdout(io.StringIO()) as help_text, self.assertRaises(SystemExit) as exit_code:
            runpy.run_path(web.__file__, run_name="__main__")
        self.assertEqual(exit_code.exception.code, 0)
        self.assertIn("--evals", help_text.getvalue())
        self.assertIn("archived", help_text.getvalue())
        node.assert_not_called()


class BrowserHandler(unittest.TestCase):
    def request(self, method, path, body=b""):
        headers = f"{method} {path} HTTP/1.0\r\nContent-Length: {len(body)}\r\n\r\n"
        sock, server = Mock(), Mock(result=None)
        sock.makefile.return_value = io.BytesIO(headers.encode() + body)
        response = io.BytesIO()
        sock.sendall.side_effect = response.write
        site.Handler(sock, ("127.0.0.1", 1234), server)
        head, data = response.getvalue().split(b"\r\n\r\n", 1)
        return head, data, server.result

    def test_only_serves_listed_files_and_preserves_page_bytes(self):
        head, data, _ = self.request("GET", "/tests/browser.html")
        self.assertIn(b"200 OK", head)
        self.assertIn(b"Content-Type: text/html; charset=utf-8", head)
        self.assertIn(f"Content-Length: {len(data)}\r\n".encode(), head + b"\r\n")
        self.assertEqual(data, (ROOT / "tests/browser.html").read_bytes())
        self.assertIn(b"404", self.request("GET", "/README.md")[0])

    def test_only_accepts_bounded_results_at_the_report_endpoint(self):
        body = b'{"ok":true}'.ljust(4096)
        head, data, result = self.request("POST", "/result", body)
        self.assertIn(b"204", head)
        self.assertEqual((data, result), (b"", {"ok": True}))
        for path, invalid in (("/result", b""), ("/result", body + b" "), ("/docs/", body)):
            with self.subTest(path=path, size=len(invalid)):
                head, _, result = self.request("POST", path, invalid)
                self.assertIn(b"400", head)
                self.assertIsNone(result)


class BrowserRunner(unittest.TestCase):
    def setUp(self):
        def replace(module, name):
            change = patch.object(module, name)
            self.addCleanup(change.stop)
            return change.start()

        self.folder = replace(site.tempfile, "TemporaryDirectory").return_value
        self.folder.name = "/isolated/profile"
        self.http = replace(site, "ThreadingHTTPServer")
        self.server = self.http.return_value.__enter__.return_value
        self.server.server_port = 1234
        self.launch = replace(site.subprocess, "Popen")
        self.process = self.launch.return_value.__enter__.return_value
        self.process.poll.return_value = None

    def test_browsers_use_fresh_profiles_and_propagate_results(self):
        for browser, flags, ok, code in (
            ("/tools/firefox", ["-headless", "-no-remote", "-profile", self.folder.name], True, 0),
            ("chromium", ["--headless", "--no-first-run", "--user-data-dir=" + self.folder.name], False, 1),
        ):
            with self.subTest(browser=browser), redirect_stdout(io.StringIO()) as output:
                self.server.handle_request.side_effect = lambda: setattr(self.server, "result", {"ok": ok})
                self.assertEqual(site.check(browser), code)
                self.assertIn(browser, output.getvalue())
                self.http.assert_called_with(("127.0.0.1", 0), site.Handler)
                self.launch.assert_called_with([browser, *flags, "http://127.0.0.1:1234/tests/browser.html#report"])
        self.assertEqual(self.folder.cleanup.call_count, 2)
        self.assertEqual(self.process.terminate.call_count, 2)
        self.process.kill.assert_not_called()

    def test_early_exit_and_timeout_still_clean_up_the_browser(self):
        self.process.poll.return_value = 1
        with self.assertRaisesRegex(SystemExit, "exited without a result"):
            site.check("firefox")
        self.process.poll.return_value = None
        self.process.wait.side_effect = subprocess.TimeoutExpired("chromium", 5)
        with patch.object(site.time, "monotonic", side_effect=[10, 71]):
            with self.assertRaisesRegex(SystemExit, "did not report within 60 seconds"):
                site.check("chromium")
        self.process.wait.assert_called_with(timeout=5)
        self.process.kill.assert_called_once_with()
        self.assertEqual(self.folder.cleanup.call_count, 2)

    @patch.object(site.time, "sleep")
    def test_profile_cleanup_retries_only_busy_directories_and_stops(self, sleep):
        busy = OSError(errno.ENOTEMPTY, "busy")
        self.folder.cleanup.side_effect = [busy, busy, None]
        with site.temporary_profile() as profile:
            self.assertEqual(profile, self.folder.name)
        self.assertEqual(sleep.call_args_list, [call(.1), call(.2)])
        for error, attempts in ((PermissionError("denied"), 1), (busy, 6)):
            self.folder.cleanup.reset_mock()
            self.folder.cleanup.side_effect = error
            with self.assertRaises(OSError) as caught, site.temporary_profile():
                pass
            self.assertIs(caught.exception, error)
            self.assertEqual(self.folder.cleanup.call_count, attempts)


class WebRuleParity(unittest.TestCase):
    def test_archived_outputs_are_opt_in_and_limited_to_known_domains(self):
        rules = {"writing": {"rules": [{"id": "W", "should_match": ["a", "b"], "should_not_match": ["c"]}]}}
        with tempfile.TemporaryDirectory() as folder, patch.object(web, "ROOT", Path(folder)):
            archive = web.ROOT / "evals/results/run"
            for domain in ("writing", "other"):
                (archive / domain).mkdir(parents=True)
                (archive / domain / "example.py").write_text("sample", encoding="utf-8")
            default = list(web.cases(rules, False))
            self.assertEqual(default[:3], [("W should_match 1", "writing", "a"),
                                           ("W should_match 2", "writing", "b"),
                                           ("W should_not_match 1", "writing", "c")])
            file = Path("evals/results/run/writing/example.py")
            self.assertEqual(list(web.cases(rules, True)), default + [(str(file), "writing", "sample")])

    def test_web_examples_use_utf16_offsets_after_normalization_and_keep_redactions(self):
        rules = {"rules": [
            {"id": "W", "title": "Accent", "_re": re.compile("café")},
            {"id": "P003", "title": "Private", "_re": re.compile("sample"), "scored": False},
        ]}
        report = web.expected("🚲 cafe\u0301 sample\n" * 24, "writing", rules)
        matches = report["findings"][0]["examples"]
        self.assertEqual(len(matches), 20)
        self.assertEqual(matches[0], {"text": "café", "line": 1, "start": 3, "end": 7})
        self.assertEqual(matches[-1], {"text": "café", "line": 20, "start": 288, "end": 292})
        private = report["notices"][0]["examples"]
        self.assertEqual([m["text"] for m in private], ["[redacted]"] * 20)

    def compare(self, items, results):
        output = "\n".join(json.dumps(report) for report in results) + "\n"
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["check_web_rules.py", "--evals"]), \
                patch.object(web.slop_score, "available_domains", return_value=["writing"]), \
                patch.object(web.slop_score, "load_rules", return_value={"rules": []}), \
                patch.object(web.web_rules, "bundle", return_value={"writing": {}}), \
                patch.object(web, "cases", return_value=items) as cases, \
                patch.object(web.subprocess, "run") as node, redirect_stdout(stdout), redirect_stderr(stderr):
            node.return_value.stdout = output
            code = web.main()
        cases.assert_called_once_with({"writing": {"rules": []}}, True)
        payload = json.loads(node.call_args.kwargs["input"])
        self.assertEqual(payload["cases"], [[domain, text] for _, domain, text in items])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_comparison_detects_missing_reports_and_limits_diagnostics(self):
        items = [(f"sample-{n}", "writing", "") for n in range(12)]
        report = web.expected("", "writing", {"rules": []})
        with self.assertRaisesRegex(SystemExit, "Expected 12 reports, got 1"):
            self.compare(items, [report])
        self.assertEqual(self.compare(items, [report] * 12), (0, "12 browser scores checked, 0 differences\n", ""))
        code, output, error = self.compare(items, [dict(report, score=1)] * 12)
        self.assertEqual(code, 1)
        self.assertIn("12 differences", output)
        self.assertEqual(error.count("score: Python 0.0, browser 1"), 10)
        self.assertNotIn("sample-10", error)
