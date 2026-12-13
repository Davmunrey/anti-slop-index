# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the console upload command without credentials or an external server."""
import http.client
import io
import json
import os
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scorer import console_http, console_push, console_store

KEY = "asi_" + "A" * 41 + "-_"
ORIGIN = "https://private.example:8443"
OPTIONS = ["--repo", "owner/project", "--label", "PR 123"]
REPORT = {"base": "a" * 40, "head": "b" * 40, "files": [], "status": "unchanged", "limited": False,
          "context": {"limited": False, "examples": 0, "removed_examples": 0}, "unscanned": 0,
          "removed": 0, "finding_count": 0, "incomplete_count": 0}
RAW = json.dumps(REPORT).encode()


def invoke(args, raw=RAW):
    out, err = io.StringIO(), io.StringIO()
    source = io.StringIO(raw) if isinstance(raw, str) else io.TextIOWrapper(io.BytesIO(raw))
    with source, patch("sys.stdin", source), redirect_stdout(out), redirect_stderr(err):
        code = console_push.main(args)
    return code, out.getvalue(), err.getvalue()


class Push(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, ANTI_SLOP_URL=ORIGIN, ANTI_SLOP_CONSOLE_KEY=KEY)
        secure = patch("http.client.HTTPSConnection")
        local = patch("http.client.HTTPConnection")
        env.start()
        self.https, self.http = secure.start(), local.start()
        self.addCleanup(env.stop)
        self.addCleanup(secure.stop)
        self.addCleanup(local.stop)
        self.conn = self.https.return_value
        self.reply = self.conn.getresponse.return_value
        self.http.return_value.getresponse.return_value = self.reply
        self.reply.status = 200
        self.reply.getheader.return_value = None
        self.reply.read.return_value = b'{"id":42}'

    def rejected(self, args=OPTIONS, raw=RAW, expected=2):
        code, out, err = invoke(args, raw)
        self.assertEqual((code, out), (expected, ""))
        self.assertTrue(err)
        for marker in (KEY, "private", "owner/project", "PR 123", REPORT["head"]):
            self.assertNotIn(marker, err)
        if expected == 2:
            self.https.assert_not_called()
            self.http.assert_not_called()

    def test_https_upload_has_one_fixed_path_and_only_a_receipt_on_stdout(self):
        self.assertEqual(invoke(OPTIONS), (0, "Imported review 42.\n", ""))
        self.https.assert_called_once_with("private.example", 8443, timeout=30)
        self.conn.set_debuglevel.assert_called_once_with(0)
        self.assertEqual(self.conn.method_calls[0][0], "set_debuglevel")
        self.conn.request.assert_called_once()
        method, path, body, headers = self.conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/api/import"))
        self.assertEqual(json.loads(body), {"repo": "owner/project", "label": "PR 123", "report": REPORT})
        self.assertEqual(headers, {"Authorization": "Bearer " + KEY, "Content-Type": "application/json",
                                   "Accept": "application/json"})
        self.conn.close.assert_called_once()
        self.http.assert_not_called()

    def test_file_pair_and_url_override(self):
        pair = {"base": REPORT["base"], "left": REPORT, "right": REPORT, "status": "unchanged",
                "identical_heads": True, "limited": False, "paths": {
                    "shared_different": [], "shared_same": [], "left_only": [], "right_only": [], "unknown": []}}
        with tempfile.TemporaryDirectory() as folder:
            filename = Path(folder) / "private.json"
            filename.write_text(json.dumps(pair), encoding="utf-8")
            self.assertEqual(invoke(["--repo", "project", "--label", "Verificación", "--url",
                                     "https://reviews.example", str(filename)], b"")[0], 0)
        self.https.assert_called_once_with("reviews.example", 443, timeout=30)
        self.assertEqual(json.loads(self.conn.request.call_args.args[2]),
                         {"repo": "project", "label": "Verificación", "report": pair})

    def test_only_validated_fields_leave_the_cli(self):
        finding = dict(rule="LOGIC001", line=3, message="private diagnostic", fix="private hint")
        change = dict(status="modified", summary="private code", check="private text", line=3)
        file = dict(file="price.py", status="findings", change=change, findings=[finding], examples_checked=1,
                    source="private input", calls_limited=True)
        context = dict(REPORT["context"], examples=1, error="private error", typescript={"limited": True})
        report = dict(REPORT, files=[file], context=context, status="incomplete", limited=True, finding_count=1,
                      extra="private metadata")
        self.assertEqual(invoke(OPTIONS, json.dumps(report))[0], 0)
        uploaded = self.conn.request.call_args.args[2]
        self.assertNotIn(b"private", uploaded)
        sent = json.loads(uploaded)["report"]
        summarize = console_push.console_reports.summarize
        self.assertEqual(summarize(sent), summarize(report))
        self.assertEqual(sent["files"][0]["findings"], [{"rule": "LOGIC001", "line": 3}])
        finding.update(case=12, problem="Proposed example 12 returns too much.", args=["private input"])
        self.assertEqual(invoke(OPTIONS, json.dumps(report))[0], 0)
        uploaded = self.conn.request.call_args.args[2]
        self.assertNotIn(b"private", uploaded)
        sent = json.loads(uploaded)["report"]
        self.assertEqual(summarize(sent), summarize(report))
        self.assertEqual(sent["files"][0]["findings"],
                         [dict(rule="LOGIC001", line=3, case=12, case_origin="Proposed")])

    def test_reject_invalid_reports_and_untrusted_metadata_locally(self):
        for label in (" spaced ", "<note>", "asi_" + "Z" * 43):
            self.rejected(["--repo", "team/app", "--label", label])
        for report in ({"files": []}, dict(REPORT, finding_count=1), dict(REPORT, limited=True)):
            self.rejected(raw=json.dumps(report))
        with patch.object(console_push, "MAX_BYTES", len(RAW)):
            self.rejected()
        with patch.object(console_push.console_reports, "for_upload", return_value={"key": KEY}):
            self.rejected()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            path.write_bytes(RAW)
            alias = path.with_name("alias.json")
            os.link(path, alias)
            self.rejected([*OPTIONS, str(alias)])
            self.rejected([*OPTIONS, folder])

    def test_shipping_pair_carries_only_the_explicit_case_results(self):
        path = Path(__file__).resolve().parents[1] / "examples/console/shipping.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data["left"]["context"]["base_examples"]
        rows[1]["result"] = "match"
        self.rejected(raw=json.dumps(data))
        rows[1]["result"] = "mismatch"
        self.assertEqual(invoke(OPTIONS, json.dumps(data))[0], 0)
        uploaded = json.loads(self.conn.request.call_args.args[2])["report"]
        for key in ("left", "right"):
            self.assertEqual(uploaded[key]["context"]["base_examples"], data[key]["context"]["base_examples"])
        self.assertNotIn("problem", str(uploaded))
        summarize = console_push.console_reports.summarize
        self.assertEqual(summarize(uploaded), summarize(data))

    def test_loopback_and_ipv6_origins(self):
        for origin, host, port in (("http://[::1]:8080", "::1", 8080), ("http://127.0.0.1", "127.0.0.1", 80)):
            self.assertEqual(invoke([*OPTIONS, "--url", origin, "-"], RAW.decode())[0], 0)
            self.http.assert_called_once_with(host, port, timeout=30)
            self.http.reset_mock()
        self.https.assert_not_called()

    def test_no_default_destination_and_no_paths_or_credentials(self):
        del os.environ["ANTI_SLOP_URL"]
        self.rejected()
        for url in ("", " " + ORIGIN, ORIGIN + "\n", ORIGIN + "/", ORIGIN + "/api/import", ORIGIN + "?",
                    ORIGIN + "#", ORIGIN + "?private", "https://user:private@example.com", "https://a..b",
                    "https://private:65536", "https://[::fffff]", "https://private:0", "http://localhost",
                    "http://127.0.0.1.example:8765", "http://[::2]", "http://private.example:8080"):
            self.rejected([*OPTIONS, "--url", url])

    def test_bad_arguments_cannot_echo_values(self):
        self.assertEqual(invoke(["--help"])[0], 0)
        for args in ([], [*OPTIONS, "--unknown=private"], [*OPTIONS, "--url"], ["--repo", "private"]):
            self.rejected(args)
        for repo, label in (("a/b/c", "x"), (".", "x"), ("owner/..", "x"), ("x" * 161, "x"),
                            ("owner/project", " "), ("project", "x" * 161), ("project", "private\nline")):
            self.rejected(["--repo", repo, "--label", label])
        del os.environ["ANTI_SLOP_CONSOLE_KEY"]
        self.rejected()
        for value in (KEY + "x", KEY[:-1], KEY[:-1] + "=", KEY[:-1] + "\n", "bad_" + "a" * 43):
            os.environ["ANTI_SLOP_CONSOLE_KEY"] = value
            self.rejected()

    def test_reject_unreadable_invalid_or_unrelated_input_before_upload(self):
        with tempfile.TemporaryDirectory() as folder:
            self.rejected([*OPTIONS, str(Path(folder) / "private.json")])
        for bad in (b"", b"\xff", b"private", b"[]", b"{}", b'{"left":{}}', b'{"files":[],"files":[]}',
                    b'{"files":[],"private":NaN}', b'{"files":[],"private":1e999}', b"[" * 3000,
                    json.dumps({**REPORT, "note": KEY}), b'{"files":[],"private":"\\ud800"}'):
            self.rejected(raw=bad)

    def test_file_and_envelope_have_independent_size_limits(self):
        limit = console_push.MAX_BYTES
        self.assertEqual(limit, 2 * 1024 * 1024)
        padded = RAW.ljust(limit)
        self.rejected(raw=padded + b" ")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "private.json"
            path.write_bytes(padded + b" ")
            self.rejected([*OPTIONS, str(path)])
        over = b'{"files":[],"pad":"' + b"x" * (limit - 30) + b'"}'
        self.assertLess(len(over), limit)
        self.rejected(raw=over)
        self.assertEqual(invoke(OPTIONS, padded)[0], 0)

    def test_busy_console_never_replays_a_write_or_echoes_a_remote_error(self):
        self.reply.status = 503
        self.reply.read.return_value = KEY.encode()
        code, stdout, stderr = invoke(OPTIONS)
        self.assertEqual((code, stdout), (1, ""))
        self.assertIn("Console busy", stderr)
        self.assertNotIn(KEY, stderr)
        self.conn.request.assert_called_once()
        self.reply.read.assert_not_called()
        self.conn.close.assert_called_once()

    def test_non_success_status_never_redirects_or_reads_body(self):
        for status in (201, 301, 302, 307, 308, 401, 403, 413, 429, 500):
            self.reply.status = status
            self.rejected(expected=1)
            self.https.assert_called_once()
            self.conn.request.assert_called_once()
            self.reply.read.assert_not_called()
            self.conn.close.assert_called_once()
            self.https.reset_mock()

    def test_invalid_receipts_and_transport_errors_never_expose_data(self):
        for raw in (b'{"id":true}', b'{"id":0}', b'{"id":"private"}', b'{"id":5,"id":6}', b"[]",
                    b'{"id":9,"detail":"private"}', b"private", b'{"id":9}' + b" " * (256 * 1024)):
            self.reply.read.return_value = raw
            self.rejected(expected=1)
        for exc in (OSError("private"), http.client.BadStatusLine(KEY), TimeoutError("private")):
            self.conn.getresponse.side_effect = exc
            self.rejected(expected=1)


class PushIntegration(unittest.TestCase):
    def test_ingest_key_uploads_to_console_directly_despite_proxy_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "reviews.sqlite3"
            store = console_store.Store(path)
            owner = store.create_team("Example")
            ingest = store.request(owner, "key", {"label": "CI", "role": "ingest"})["key"]
            with console_http.make_server("127.0.0.1", 0, path) as server:
                worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .05}, daemon=True)
                worker.start()
                url = f"http://127.0.0.1:{server.server_port}"
                try:
                    with patch.dict(os.environ, ANTI_SLOP_CONSOLE_KEY=ingest,
                                    http_proxy="http://127.0.0.1:1", no_proxy=""):
                        for _ in range(2):
                            self.assertEqual(invoke([*OPTIONS, "--url", url]), (0, "Imported review 1.\n", ""))
                finally:
                    server.shutdown()
                    worker.join(2)
            reviews = store.request(owner, "state", {})["reviews"]
            self.assertEqual(len(reviews), 1)
            self.assertEqual(reviews[0]["label"], "PR 123")
            self.assertEqual(reviews[0]["repo"], "owner/project")
            self.assertEqual(reviews[0]["report"]["sides"][0]["head"], REPORT["head"])
