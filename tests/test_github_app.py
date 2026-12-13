# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the private app with loopback HTTP, fake API responses and a real offline scan."""
import base64
import hmac
import http.client
import importlib.util
import io
import json
import secrets
import sys
import tempfile
import threading
import unittest
import uuid
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

FILE = Path(__file__).resolve().parents[1] / "integrations/github-app/app.py"
SPEC = importlib.util.spec_from_file_location("review_app", FILE)
app = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(app)
RAW = FILE.with_name("event.json").read_bytes()
REPO = "example/checkout"
PR = json.loads(RAW)["pull_request"]
BODY = app.MARKER + "\n### Anti-Slop review"
BOT = {"id": 85, "user": {"type": "Bot", "login": "our-app[bot]"}, "body": BODY + " old"}


class App(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.config = dict(repo=REPO, id=1, key=str(self.root / "private.pem"), slug="our-app",
                           webhook_secret=secrets.token_urlsafe(32), revision="c" * 40)
        self.job = self.event(RAW)

    def signature(self, data):
        return "sha256=" + hmac.new(self.config["webhook_secret"].encode(), data, "sha256").hexdigest()

    def event(self, data):
        return app.event(data, self.signature(data), "pull_request", self.config["webhook_secret"].encode(), REPO)

    def test_signed_context_and_offline_fixture(self):
        for action in app.ACTIONS:
            self.assertEqual(self.event(RAW.replace(b"opened", action.encode())), self.job)
        self.assertIsNone(self.event(RAW.replace(b"opened", b"closed")))
        self.assertIsNone(self.event(RAW.replace(b"example/", b"other/")))
        for raw in (RAW.replace(b'"number": 7', b'"number": true'), RAW.replace(b"aaaa", b"xxxx"),
                    RAW.replace(b'"id": 42', b'"id": 20', 1), RAW.replace(b"open\"", b"closed\"")):
            with self.assertRaises(ValueError):
                self.event(raw)
        with patch("socket.socket", side_effect=AssertionError), patch.object(sys, "argv", ["app", "demo"]), \
                redirect_stdout(io.StringIO()) as out:
            app.main()
        self.assertIn("json-duplicate-key", out.getvalue())
        self.assertIn("PR #7", out.getvalue())
        self.assertNotIn("github-actions", out.getvalue())
        self.assertNotIn("Automated check blocked", out.getvalue())
        self.assertNotIn("block this check", out.getvalue())
        self.assertIn("**Why this result**", out.getvalue())
        self.assertIn("**Why it matters**", out.getvalue())
        self.assertIn("discard an earlier value", out.getvalue())
        with self.assertRaises(app.StaleReview):
            app.inspect(self.job, {"pulls/7": dict(PR, head={"sha": "c" * 40})})

    def test_preview_notices_point_to_local_checks_only_when_the_app_omits_rows(self):
        from scorer import change_explain, pr_bot
        path = "fees.py"
        change = change_explain.explain(path, "modified", "@@ -1 +1 @@\n-return n > 10\n+return n >= 10")
        for extra in (0, 1):
            with self.subTest(extra=extra):
                advice = [dict(line=n + 1, column=1, rule="QUALITY002", problem="Repeated logic.",
                               fix="Check the other branch.") for n in range(4 + extra)]
                files = [dict(file=path, status="passed", tool="ruff", findings=[], advice=advice, change=change)]
                files.extend(dict(file=f"fee{i}.py", status="passed", tool="ruff", findings=[], change=change)
                             for i in range(40 if extra else 2))
                traces = [[dict(file=path), dict(file=f"cart{i}.py", line=1)] for i in range(3 + extra)]
                graph = dict(roots=[path], scanned=len(traces), eligible=len(traces),
                             traces=traces, omitted=0, limited=False)
                report = dict(sha=self.job["head"], base=self.job["base"], files=files,
                              removed=0, unscanned=0, impact=graph)
                actions = pr_bot.render(report, 7, REPO)
                with patch.object(pr_bot, "scan", return_value=report):
                    body = app.inspect(self.job, {})["body"]
                self.assertEqual(actions.count("Actions summary"), 4 if extra else 0)
                self.assertNotIn("Actions summary", body)
                self.assertNotIn("Review required", body)
                self.assertEqual(body.count("**Why it matters**"), 3)
                self.assertEqual(body.count("QUALITY002"), 4)
                self.assertEqual(body.count("→"), 3)
                for text in ("Showing 4 of 5 suggestions", "Showing 3 of 4 import paths",
                             "Showing 40 of 41 paths", "remaining changes in the PR diff",
                             "slop-code compare", "--impact", "slop-code verify"):
                    self.assertEqual(text in body, bool(extra), text)

    def test_notice_like_filename_preserves_its_inventory_label(self):
        from scorer import pr_bot
        name = "See the Actions summary for the full list.py"
        file = dict(file=name, status="passed", tool="ruff", findings=[])
        report = dict(sha=self.job["head"], base=self.job["base"], files=[file], removed=0, unscanned=0)
        with patch.object(pr_bot, "scan", return_value=report):
            self.assertIn(f"`{name}`", app.inspect(self.job, {})["body"])

    def loopback(self, handler):
        server = app.HTTPServer(("127.0.0.1", 0), handler)
        self.addCleanup(server.server_close)
        return server

    def send(self, server, method, path, body=b"", headers=None):
        thread = threading.Thread(target=server.handle_request, daemon=True)
        thread.start()
        connection = http.client.HTTPConnection(*server.server_address, timeout=3)
        try:
            connection.request(method, path, body, headers or {})
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()
            thread.join(3)

    def test_loopback_receiver_rejection_and_deduplication(self):
        server = self.loopback(app.Receiver)
        server.config = self.config
        server.db = app.queue(self.root / "events.db")
        self.addCleanup(server.db.close)
        # Each receiver thread needs its own SQLite handle.
        def deliver():
            return app.queue(self.root / "events.db")
        headers = {"Content-Type": "application/json", "X-GitHub-Delivery": str(uuid.uuid4()),
                   "X-Hub-Signature-256": self.signature(RAW), "X-GitHub-Event": "pull_request"}
        enqueue = app.enqueue
        def submit(db, *args):
            local = deliver()
            try:
                return enqueue(local, *args)
            finally:
                local.close()
        with patch.object(app, "enqueue", side_effect=submit):
            for path, data, changes, status in (
                    ("/", RAW, {}, 404), (app.HOOK, RAW, {"Content-Type": "text/plain"}, 400),
                    (app.HOOK, RAW, {"Content-Length": str(app.LIMIT + 1)}, 413),
                    (app.HOOK, RAW, {"X-GitHub-Delivery": "bad"}, 400),
                    (app.HOOK, RAW, {"X-GitHub-Event": "ping"}, 204),
                    (app.HOOK, RAW + b" ", {}, 403), (app.HOOK, RAW, {"X-Hub-Signature-256": ""}, 403),
                    (app.HOOK, b"{", {"X-Hub-Signature-256": self.signature(b"{")}, 400),
                    (app.HOOK, RAW, {}, 202), (app.HOOK, RAW, {}, 204),
                    (app.HOOK, RAW, {"X-GitHub-Delivery": str(uuid.uuid4())}, 204)):
                self.assertEqual(self.send(server, "POST", path, data, headers | changes), (status, b""))
        with patch.object(app, "enqueue", side_effect=app.sqlite3.OperationalError):
            self.assertEqual(self.send(server, "POST", app.HOOK, RAW, headers), (503, b""))
        row, = server.db.execute("SELECT payload FROM jobs")
        self.assertEqual(json.loads(row[0]), self.job)

    def test_queue_bounds_restart_and_redelivery_after_failure(self):
        path = self.root / "pending.db"
        db = app.queue(path)
        for i in range(32):
            self.assertEqual(app.enqueue(db, str(i), str(i).encode(), self.job), 202)
        self.assertEqual(app.enqueue(db, "full", b"full", self.job), 503)
        db.close()
        db = app.queue(path)
        self.addCleanup(db.close)
        with patch.object(app, "process", side_effect=ValueError("private")), redirect_stderr(io.StringIO()) as err:
            self.assertTrue(app.consume(db, self.config))
            self.assertNotIn("private", err.getvalue())
        self.assertEqual(app.enqueue(db, "0", b"0", self.job), 202)
        with patch.object(app, "process") as do:
            for _ in range(32):
                self.assertTrue(app.consume(db, self.config))
            self.assertFalse(app.consume(db, self.config))
            self.assertEqual(do.call_count, 32)
        self.assertEqual(app.enqueue(db, "0", b"0", self.job), 204)

    def test_only_the_app_comment_is_edited_after_both_revisions_are_checked(self):
        other = dict(BOT, user={"login": "github-actions[bot]", "type": "Bot"})
        with patch.object(app, "installation_token", return_value=secrets.token_hex(16)), \
                patch.object(app, "api") as api:
            for pr in (dict(PR, state="closed"), dict(PR, base=dict(PR["base"], sha="d" * 40)),
                       dict(PR, head={"sha": "e" * 40}), dict(PR, base=dict(PR["base"], repo={"id": 71}))):
                api.reset_mock()
                api.side_effect = [[BOT], pr]
                app.publish(self.config, self.job, BODY)
                self.assertEqual(api.call_count, 2)
            api.side_effect = [[other], PR, {}]
            app.publish(self.config, self.job, BODY)
            self.assertEqual(api.call_args.args[:2], ("/repos/example/checkout/issues/7/comments", "POST"))
            api.side_effect = [[other] * 100, [BOT], PR, {}]
            app.publish(self.config, self.job, BODY)
            self.assertEqual(api.call_args.args[:2], ("/repos/example/checkout/issues/comments/85", "PATCH"))
            api.side_effect = [[dict(BOT, body=BODY)], PR]
            app.publish(self.config, self.job, BODY)
            api.side_effect = [[other] * 100] * 10
            with self.assertRaises(ValueError):
                app.publish(self.config, self.job, BODY)

    def test_isolated_scan_and_late_publisher(self):
        report = {"base": self.job["base"], "head": self.job["head"], "body": BODY}
        reader = secrets.token_urlsafe()
        with patch.object(app, "run_tool") as run, patch.object(app, "installation_token", return_value=reader), \
                patch.object(app, "publish") as publish:
            with self.assertRaises(ValueError):
                app.pinned("main")
            run.return_value = b"wrong revision"
            with self.assertRaises(ValueError):
                app.process(self.config, self.job)
            run.side_effect = [self.config["revision"].encode(), b"", json.dumps({"stale": True})]
            app.process(self.config, self.job)
            publish.assert_not_called()
            for change in ({"head": "f" * 40}, {"base": "e" * 40}, {"body": "unsigned"}):
                run.side_effect = [self.config["revision"].encode(), b"", json.dumps(report | change)]
                with self.assertRaises(ValueError):
                    app.process(self.config, self.job)
                publish.assert_not_called()
            run.side_effect = [self.config["revision"].encode(), b"", json.dumps(report)]
            app.process(self.config, self.job)
            self.assertEqual(json.loads(run.call_args.args[1]), [self.job, reader])
            publish.assert_called_once_with(self.config, self.job, BODY)

    def test_reader_and_publisher_installation_scopes(self):
        with patch.object(app, "run_tool", return_value=b"signature"), patch.object(app, "api") as api:
            for write, perms in ((False, {"contents": "read", "pull_requests": "read"}),
                                 (True, {"pull_requests": "write"})):
                expected = secrets.token_hex(16)
                api.return_value = {"token": expected}
                self.assertEqual(app.installation_token(self.config, self.job, write), expected)
                path, method, jwt, request = api.call_args.args
                self.assertEqual((path, method), ("/app/installations/41/access_tokens", "POST"))
                self.assertEqual(request, {"repository_ids": [42], "permissions": perms})
                claims = json.loads(base64.urlsafe_b64decode(jwt.split(".")[1] + "=="))
                self.assertEqual((claims["iss"], claims["exp"] - claims["iat"]), ("1", 540))
            api.return_value = {"token": "\n"}
            with self.assertRaises(ValueError):
                app.installation_token(self.config, self.job, False)

    def test_no_redirect_or_retry(self):
        with patch("http.client.HTTPSConnection") as https:
            reply = https.return_value.getresponse.return_value
            reply.status = 302
            with self.assertRaises(OSError):
                app.api("/endpoint", "POST", secrets.token_hex())
            https.assert_called_once_with("api.github.com", timeout=15)
            self.assertEqual(https.return_value.request.call_count, 1)
            reply.status = 201
            reply.read.return_value = b'{"ok":true}'
            self.assertTrue(app.api("/endpoint")["ok"])
            reply.read.return_value = b"x" * (8 * 1024 * 1024 + 1)
            with self.assertRaises(ValueError):
                app.api("/endpoint")

    def test_private_registration_requires_the_matching_state(self):
        info = app.manifest("https://review.example.org", 1234)
        self.assertEqual(info["default_events"], ["pull_request"])
        self.assertEqual(info["default_permissions"], {"contents": "read", "pull_requests": "write"})
        self.assertFalse(info["public"])
        self.assertEqual(info["hook_attributes"]["url"], "https://review.example.org/github/events")
        with self.assertRaises(ValueError):
            app.manifest("http://insecure.example", 1234)
        server = self.loopback(app.Registration)
        server.state = secrets.token_urlsafe()
        server.directory = self.root / "credentials"
        server.form = "Register"
        self.assertEqual(self.send(server, "GET", "/start/" + server.state), (200, b"Register"))
        self.assertEqual(self.send(server, "GET", "/", headers={"Host": "invalid"})[0], 403)
        with patch.object(app, "api", return_value=self.config | {"pem": "invented"}) as api:
            self.assertEqual(self.send(server, "GET", "/complete?code=one&state=wrong")[0], 400)
            api.assert_not_called()
            status, body = self.send(server, "GET", "/complete?code=one&state=" + server.state)
            self.assertEqual(status, 200)
            self.assertNotIn(self.config["webhook_secret"].encode(), body)
            api.assert_called_once_with("/app-manifests/one/conversions", "POST")
        for filename in ("app.json", "private.pem"):
            self.assertEqual((server.directory / filename).stat().st_mode & 0o777, 0o600)

    def test_subprocess_arguments_and_time_limit(self):
        from unittest.mock import AsyncMock, Mock
        child = Mock(returncode=0)
        child.communicate = AsyncMock(return_value=(b"result", None))
        child.wait = AsyncMock()
        with patch("asyncio.create_subprocess_exec", new_callable=AsyncMock) as create:
            create.return_value = child
            self.assertEqual(app.run_tool("scan", RAW), b"result")
            self.assertEqual(create.call_args.args, (sys.executable, "-I", "-B", str(FILE), "_scan"))
            self.assertEqual(list(create.call_args.kwargs["env"]), ["PATH"])
            child.communicate.assert_awaited_once_with(RAW)
            child.returncode = 1
            with self.assertRaises(OSError):
                app.run_tool("revision")
            child.returncode = None
            child.communicate.side_effect = TimeoutError
            with self.assertRaises(TimeoutError):
                app.run_tool("sign", b"example", key=self.config["key"])
            child.kill.assert_called_once()
            child.wait.assert_awaited_once()

    def test_command_routes_and_one_shot_registration(self):
        path = self.root / "private"
        argv = ["app", "register", "--origin", "https://review.example.org", "--config", str(path)]
        with patch.object(app, "HTTPServer") as make, patch.object(app.os, "umask"), \
                patch.object(sys, "argv", [*argv, "--org", "team"]), redirect_stdout(io.StringIO()):
            server = make.return_value.__enter__.return_value
            server.server_port = 1234
            server.handle_request.side_effect = lambda: setattr(server, "done", True)
            app.main()
            make.assert_called_once_with(("127.0.0.1", 0), app.Registration)
            self.assertIn("https://github.com/organizations/team/apps/new?state=", server.form)
            self.assertIn("https://review.example.org/github/events", server.form)
            self.assertNotIn("webhook_secret", server.form)
            with patch.object(app.time, "monotonic", side_effect=[0, 3601]), self.assertRaises(TimeoutError):
                app.main()
            path.mkdir()
            with self.assertRaises(ValueError):
                app.main()
            with patch.object(sys, "argv", [*argv[:-1], str(app.ROOT)]), self.assertRaises(ValueError):
                app.main()

    def test_server_boot_and_worker(self):
        path = self.root / "private"
        path.mkdir()
        config = path / "app.json"
        config.write_text(json.dumps(self.config))
        argv = ["app", "serve", "--repo", REPO, "--revision", self.config["revision"],
                "--config", str(path), "--db", str(self.root / "jobs.db")]
        with patch.object(app, "HTTPServer") as make, patch.object(app.os, "umask"), \
                patch.object(sys, "argv", argv), patch.object(app, "pinned"), patch.object(app.threading, "Thread") as make_thread:
            with self.assertRaises(ValueError):
                app.main()
            (path / "private.pem").touch()
            make_thread.return_value.is_alive.side_effect = [True, False]
            with self.assertRaises(RuntimeError):
                app.main()
            server = make.return_value.__enter__.return_value
            server.db.close()
            make.assert_called_once_with(("127.0.0.1", 8790), app.Receiver)
            server.handle_request.assert_called_once()
            config.write_text(json.dumps(self.config | {"webhook_secret": ""}))
            with self.assertRaises(ValueError):
                app.main()
        with patch.object(app, "queue"), patch.object(app, "consume", side_effect=[True, False]), \
                patch.object(app.time, "sleep", side_effect=InterruptedError), self.assertRaises(InterruptedError):
            app.worker(self.root / "jobs.db", self.config)
