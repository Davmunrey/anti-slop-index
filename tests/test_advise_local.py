# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review real Git hunks through a disposable loopback Chat Completions server."""
import io
import json
import os
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from scorer import slop_score, web


class LocalModel(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.requests.append((self.path, self.headers, body))
        reviews = [
            {"id": 1, "change": "Includes the threshold.", "impact": "More orders qualify.",
             "test": "Check the exact boundary."},
            {"id": 2, "change": "Subtracts the discount.", "impact": "The price falls.",
             "test": "Check a nonzero discount."},
            {"id": 3, "change": "Raises the fee.", "impact": "Shipping costs more.",
             "test": "Check the fee on the invoice."},
        ]
        message = {"role": "assistant", "content": json.dumps({"reviews": reviews})}
        response = json.dumps({"choices": [{"finish_reason": "stop", "message": message}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


class LocalAdvice(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        # Keep the temporary history independent of the user's Git settings and provider keys.
        clean = {"PATH": os.environ["PATH"], "HOME": folder.name, "GIT_CONFIG_NOSYSTEM": "1",
                 "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TEMPLATE_DIR": "", "OPENAI_API_KEY": "dummy-cloud"}
        environment = patch.dict(os.environ, clean, clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        self.hooks = Path.cwd() / "empty-hooks"
        self.hooks.mkdir()
        self.git("init", "-q")
        server = HTTPServer(("127.0.0.1", 0), LocalModel)
        self.addCleanup(server.server_close)
        self.requests = server.requests = []
        worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .05}, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 2)
        self.addCleanup(server.shutdown)
        self.endpoint = f"http://127.0.0.1:{server.server_port}/v1/chat/completions"

    def git(self, *args):
        return slop_score._git(["-c", f"core.hooksPath={self.hooks}", "-c", "user.name=ci",
                                "-c", "user.email=ci@example.invalid", *args], Path.cwd()).strip()

    def commit(self, threshold, operator, fee):
        gap = "".join(f"# row {i}\n" for i in range(12))
        Path("checkout.py").write_text(f"free = cents {threshold} 5000\n{gap}due = cents {operator} discount\n")
        Path("fees.ts").write_text(f"export const fee = {fee};\n")
        Path("internal.py").write_text("unchanged_private_context = True\n")
        self.git("add", "checkout.py", "fees.ts", "internal.py")
        self.git("commit", "-qm", "order totals")
        return self.git("rev-parse", "HEAD")

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = web.code_main(["advise", "--provider", "custom", "--endpoint", self.endpoint,
                                  "--model", "sample", "--json", *args])
        self.assertEqual(code, 0, err.getvalue() + out.getvalue())
        return json.loads(out.getvalue())

    def test_preview_then_send_only_the_approved_git_hunks(self):
        old = self.commit(">", "+", 99)
        new = self.commit(">=", "-", 125)
        Path("fees.ts").write_text("uncommitted_private_edit\n")
        refs = ["--base", old, "--head", new]
        preview = self.cli(*refs, "--show-request")
        self.assertEqual(self.requests, [])
        self.assertEqual(preview["status"], "preview")
        self.assertEqual(preview["files"], ["checkout.py", "fees.ts"])
        self.assertEqual(preview["items"], 3)
        result = self.cli(*refs, "--send", preview["preview_id"])
        self.assertEqual(len(self.requests), 1)
        route, headers, raw = self.requests[0]
        self.assertEqual(route, "/v1/chat/completions")
        self.assertEqual(headers["Content-Type"], "application/json")
        for field in ("Authorization", "x-api-key", "x-goog-api-key", "Cookie"):
            self.assertNotIn(field, headers)
        for marker in (b"dummy-cloud", b"uncommitted_private_edit", b"unchanged_private_context", b"# row 6"):
            self.assertNotIn(marker, raw)
        body = json.loads(raw)
        self.assertEqual(body, preview["request"])
        self.assertEqual(len(raw), preview["request_bytes"])
        self.assertEqual(body["model"], "sample")
        items = json.loads(body["messages"][1]["content"])["items"]
        expected = [(1, "checkout.py"), (2, "checkout.py"), (3, "fees.ts")]
        self.assertEqual([(i["id"], i["file"]) for i in items], expected)
        lines = ("+free = cents >= 5000", "+due = cents - discount", "+export const fee = 125;")
        ranges = ["@@ -1,4 +1,4 @@", "@@ -11,4 +11,4 @@", "@@ -1 +1 @@"]
        for index, item in enumerate(items):
            self.assertEqual(set(item), {"id", "file", "patch"})
            hunks = [line for line in item["patch"].splitlines() if line.startswith("@@ ")]
            self.assertEqual(hunks, [ranges[index]])
            self.assertIn(lines[index], item["patch"])
        self.assertEqual(result["status"], "unverified")
        self.assertEqual([(r["id"], r["file"]) for r in result["reviews"]], expected)
        self.assertEqual([r["range"] for r in result["reviews"]], ranges)
        self.assertEqual(result["reviews"][0]["change"], "Includes the threshold.")
        self.assertEqual(result["reviews"][1]["impact"], "The price falls.")
        self.assertEqual(result["reviews"][2]["test"], "Check the fee on the invoice.")
        self.assertEqual(Path("fees.ts").read_text(), "uncommitted_private_edit\n")
