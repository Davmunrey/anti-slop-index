# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the console over loopback with an isolated team and a temporary database."""
import http.client
import io
import json
import socket
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing, redirect_stderr
from pathlib import Path
from unittest.mock import Mock, patch

from console_stress import busy_counts
from scorer import console_http as httpd
from scorer.console_store import Store


class ConsoleHTTP(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.database = self.root / "private.sqlite3"
        self.key = Store(self.database).create_team("Personal")
        self.server = httpd.make_server("localhost", 0, self.database)
        self.addCleanup(self.server.server_close)
        worker = threading.Thread(target=self.server.serve_forever, args=(.02,), daemon=True)
        worker.start()
        self.addCleanup(worker.join, 2)
        self.addCleanup(self.server.shutdown)

    def request(self, path, status=200, *, method="POST", body=b"{}", auth=True,
                mime="application/json", headers=(), size=None):
        with closing(http.client.HTTPConnection(*self.server.server_address, timeout=5)) as conn:
            conn.putrequest(method, path)
            if method == "POST":
                if auth:
                    conn.putheader("Authorization", "Bearer " + self.key)
                conn.putheader("Content-Type", mime)
                conn.putheader("Content-Length", str(len(body) if size is None else size))
            for name, value in headers:
                conn.putheader(name, value)
            conn.endheaders(body if method == "POST" else None)
            with conn.getresponse() as reply:
                data = reply.read()
                self.assertEqual(reply.status, status)
                self.assertEqual(reply.getheader("X-Content-Type-Options"), "nosniff")
                self.assertEqual(reply.getheader("Cache-Control"), "no-store")
                self.assertEqual(reply.getheader("Referrer-Policy"), "no-referrer")
                self.assertEqual(reply.getheader("X-Frame-Options"), "DENY")
                for header in ("Set-Cookie", "Access-Control-Allow-Origin", "Server"):
                    self.assertIsNone(reply.getheader(header))
                csp = reply.getheader("Content-Security-Policy")
                for part in ("default-src 'none'", "script-src 'self'", "style-src 'self'", "frame-ancestors 'none'"):
                    self.assertIn(part, csp)
                self.assertNotIn("unsafe", csp)
                self.assertNotIn(self.key.encode(), data)
                self.assertNotIn(b"private", data)
                if method == "HEAD":
                    self.assertEqual(data, b"")
                    return
                self.assertEqual(len(data), int(reply.getheader("Content-Length")))
                if reply.headers.get_content_type() != "application/json":
                    return reply.headers.get_content_type(), data
                value = json.loads(data)
                if status >= 400:
                    self.assertEqual(set(value), {"error"})
                    self.assertIsInstance(value["error"], str)
                if status == 503:
                    self.assertEqual(reply.getheader("Retry-After"), "1")
                if status == 401:
                    self.assertEqual(reply.getheader("WWW-Authenticate"), "Bearer")
                return value

    def test_exact_static_routes_and_health(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertEqual(self.request("/health", method="GET"), {"ok": True})
        with patch.object(httpd, "ASSETS", self.root):
            self.request("/", 500, method="GET")
            for route, (name, mime) in httpd._FILES.items():
                (self.root / name).write_bytes(name.encode())
                self.assertEqual(self.request(route, method="GET"), (mime, name.encode()))
            for route in ("/health?token=private", "/../private.sqlite3", "/index.html", "/api/state", "/%2f"):
                self.request(route, 404, method="GET")
        self.request("/api/state", 501, method="OPTIONS")
        self.request("/", 501, method="HEAD")
        self.request("//console.js", 400, method="GET")

    def test_real_state_and_import_store_only_a_summary(self):
        report = {"base": "1" * 40, "head": "2" * 40, "status": "unchanged", "limited": False,
                  "files": [], "context": {"limited": False, "examples": 0, "removed_examples": 0},
                  "removed": 0, "finding_count": 0, "unscanned": 0, "incomplete_count": 0,
                  "source": "private input", "extra": 0.25}
        body = json.dumps({"repo": "demo/app", "label": "PR 12", "report": report}).encode()
        receipt = self.request("/api/import", body=body, mime="application/json; charset=utf-8")
        state = self.request("/api/state")
        self.assertEqual((state["team"], state["role"]), ("Personal", "owner"))
        row, = state["reviews"]
        self.assertEqual(receipt, {"id": row["id"]})
        self.assertEqual(row["report"], httpd.console_reports.summarize(report))
        self.assertNotIn(b"private input", self.database.read_bytes())
        self.request("/api/import", 400)
        self.request("/api/import", 400, body=b'{"report":{}}')
        self.request("/api/delete", 400)

    def test_no_ambient_auth_and_no_request_logging(self):
        with redirect_stderr(io.StringIO()) as logs:
            handler = object.__new__(httpd._Handler)
            handler.log_message("private")
            self.request("/api/state?token=" + self.key, 404)
            self.request("/api/state", 401, auth=False, headers=[("Cookie", "key=" + self.key)])
            self.request("/api/state", 401, headers=[("Authorization", "Bearer " + self.key)])
            self.request("/api/state", 401, auth=False, headers=[("Authorization", "Bearer asi_" + "Z" * 43)])
            self.request("/api/private", 400)
            for error in (sqlite3.Error("private"), RuntimeError(self.key)):
                with patch.object(Store, "request", side_effect=error):
                    self.request("/api/state", 500)
            self.assertEqual(logs.getvalue(), "")

    def test_report_normalization_runs_only_after_membership_and_role_checks(self):
        store = Store(self.database)
        viewer = store.request(self.key, "key", {"label": "Read only", "role": "viewer"})["key"]
        body = b'{"repo":"team/app","label":"Review","report":{}}'
        with patch.object(httpd.console_reports, "summarize", side_effect=ValueError) as normalize:
            for token in (viewer, "asi_" + "Z" * 43):
                self.request("/api/import", 401, auth=False, body=body,
                             headers=[("Authorization", "Bearer " + token)])
            normalize.assert_not_called()
            self.request("/api/import", 400, body=body)
            normalize.assert_called_once_with({})
        self.assertEqual(self.request("/api/state")["reviews"], [])

    def test_server_reuses_the_initialized_store_and_respects_revocation(self):
        store = Store(self.database)
        viewer = store.request(self.key, "key", {"label": "Viewer", "role": "viewer"})["key"]
        auth = [("Authorization", "Bearer " + viewer)]
        with patch.object(Store, "__init__", side_effect=AssertionError):
            self.assertEqual(self.request("/api/state", auth=False, headers=auth)["role"], "viewer")
            key = next(row for row in self.request("/api/state")["keys"] if row["role"] == "viewer")
            store.request(self.key, "revoke", {"id": key["id"]})
            self.request("/api/state", 401, auth=False, headers=auth)

    def test_only_exact_validation_hints_are_public(self):
        quota = "Team review storage is full. Ask an owner to delete older reviews."
        with patch.object(Store, "request", side_effect=[ValueError(quota), ValueError(quota + " private")]):
            self.assertEqual(self.request("/api/state", 400)["error"], quota)
            self.assertNotIn(quota, self.request("/api/state", 400)["error"])

    def test_ipv6_family_selected_before_socket_creation(self):
        def verify(server, address, handler):
            self.assertEqual(server.address_family, socket.AF_INET6)
            self.assertEqual(address, ("::1", 0))

        with patch.object(httpd.ThreadingHTTPServer, "__init__", verify):
            httpd.make_server("::1", 0, self.database)

    def test_reject_ambiguous_or_invalid_bodies_before_storage(self):
        with patch.object(Store, "request") as store:
            for header, status in (("Content-Type", 415), ("Content-Length", 400),
                                   ("Transfer-Encoding", 400), ("Content-Encoding", 400)):
                self.request("/api/state", status, headers=[(header, "identity")])
            self.request("/api/state", 415, mime="text/plain")
            self.request("/api/state", 413, size=httpd.MAX_BODY + 1)
            self.request("/api/state", 400, size="-1")
            for raw in (b"[]", b"\xff", b"not-json", b'{"a":1,"a":2}', b'{"a":Infinity}', b'{"a":1e999}',
                        b'{"a":' + b"9" * 129 + b"}"):
                self.request("/api/state", 400, body=raw)
            store.assert_not_called()
        self.request("/api/state", body=b"{}" + b" " * (httpd.MAX_BODY - 2))

    def test_both_idle_and_total_deadlines_reject_a_truncated_valid_body(self):
        with patch.object(Store, "request") as store:
            with patch.object(httpd._Handler, "timeout", .15):
                self.request("/api/state", 408, size=3)
            with patch.object(httpd, "READ_DEADLINE", .15):
                self.request("/api/state", 400, size=3)
            store.assert_not_called()
        self.request("/api/state")

    def test_admission_waits_out_a_short_pause_but_limits_repeated_waits(self):
        # Simulate the time until a free worker. No scheduler timing in this test.
        delays = iter((.15, .30, .15, .05, .15))

        def available(*, timeout):
            return next(delays) <= timeout

        requests = [Mock() for _ in range(5)]
        with patch.object(self.server.slots, "acquire", side_effect=available) as waits, \
                patch.object(httpd.ThreadingHTTPServer, "process_request") as start, \
                patch.object(httpd, "_BusyHandler") as busy:
            for request in requests:
                self.server.process_request(request, ())

        # Wait through the first pause, shed excess work after a timeout,
        # then restore the normal wait as soon as one request gets a worker.
        self.assertEqual([c.args[0] for c in start.call_args_list], [requests[i] for i in (0, 3, 4)])
        self.assertEqual([c.args[0] for c in busy.call_args_list], requests[1:3])
        self.assertEqual([c.kwargs["timeout"] for c in waits.call_args_list], [.25, .25, .10, .10, .25])
        for i, request in enumerate(requests):
            self.assertEqual(request.close.call_count, int(i in (1, 2)))

    def test_saturated_console_replies_and_recovers_without_processing_the_request(self):
        for _ in range(httpd.MAX_ACTIVE):
            self.assertTrue(self.server.slots.acquire(False))
        try:
            with patch.object(Store, "request") as store:
                self.assertEqual(self.request("/api/state", 503), {"error": httpd._BUSY})
                self.request("/health", 503, method="GET")
                store.assert_not_called()
        finally:
            for _ in range(httpd.MAX_ACTIVE):
                self.server.slots.release()
        self.assertEqual(self.request("/api/state")["team"], "Personal")

    def test_busy_database_does_not_block_health_or_replay_a_write(self):
        with self.server.store_slot, patch.object(httpd, "STORE_WAIT", .01), patch.object(Store, "request") as store:
            self.request("/api/key", 503, body=b'{"label":"QA","role":"viewer"}')
            self.assertEqual(self.request("/health", method="GET"), {"ok": True})
            store.assert_not_called()
        with patch.object(Store, "request", side_effect=sqlite3.OperationalError("database is locked")):
            self.request("/api/state", 503)
        with patch.object(Store, "request", side_effect=sqlite3.OperationalError("private")):
            self.request("/api/state", 500)
        self.assertEqual(len(self.request("/api/state")["keys"]), 1)

    def test_load_test_distinguishes_busy_replies_and_resets_each_phase(self):
        original = httpd._Handler._error
        with busy_counts() as counts:
            with patch.object(self.server.slots, "acquire", return_value=False):
                self.request("/health", 503, method="GET")
            self.assertEqual(counts, {"admission": 1})
            with self.server.store_slot, patch.object(httpd, "STORE_WAIT", 0):
                self.request("/api/state", 503)
            self.assertEqual(counts, {"admission": 1, "store_slot": 1})
            with patch.object(Store, "request", side_effect=sqlite3.OperationalError("database is locked")):
                self.request("/api/state", 503)
            self.request("/api/state", 401, auth=False)
            self.request("/health", method="GET")
            self.assertEqual(counts, {"admission": 1, "store_slot": 1, "sqlite": 1})
        self.assertIs(httpd._Handler._error, original)
        with busy_counts() as next_phase:
            self.assertEqual(next_phase, {})

    def test_capacity_limits_and_failure_to_start_a_worker(self):
        with httpd.make_server(None, 0, self.database) as server:
            client = Mock()
            for _ in range(httpd.MAX_ACTIVE):
                self.assertTrue(server.slots.acquire(False))
            server.process_request(client, ())
            client.close.assert_called_once()
            server.slots.release()
            with patch.object(threading.Thread, "start", side_effect=RuntimeError), self.assertRaises(RuntimeError):
                server.process_request(client, ())
            self.assertTrue(server.slots.acquire(False))
            with redirect_stderr(io.StringIO()) as errors:
                server.handle_error(client, ())
                self.assertEqual(errors.getvalue(), "")
        with self.assertRaises(ValueError):
            httpd.make_server("", 0, self.database)

    def test_reject_malformed_http_without_echoing_input(self):
        with socket.create_connection(self.server.server_address, timeout=5) as conn:
            conn.sendall(b"GET /private BADVERSION\r\n\r\n")
            response = http.client.HTTPResponse(conn)
            response.begin()
            self.assertEqual(response.status, 400)
            self.assertNotIn(b"private", response.read())
