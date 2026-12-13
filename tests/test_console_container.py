# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the console image inputs without requiring Docker on developer machines."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE = (ROOT / "Dockerfile").read_text(encoding="utf-8")
COMPOSE = (ROOT / "compose.yaml").read_text(encoding="utf-8")


class ConsoleContainer(unittest.TestCase):
    def test_compose_limits_for_small_hosts(self):
        self.assertIn('    cpus: "${ANTI_SLOP_CPUS:-1.0}"', COMPOSE)
        self.assertIn('    mem_limit: "${ANTI_SLOP_MEMORY:-512m}"', COMPOSE)
        self.assertIn('    pids_limit: 64', COMPOSE)
        self.assertIn('      driver: local', COMPOSE)
        self.assertIn('        max-size: "5m"', COMPOSE)
        self.assertIn('        max-file: "3"', COMPOSE)

    def test_image_probe_requires_the_exact_local_health_response(self):
        class Health(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                self.send_response(self.server.code)
                self.send_header("Location", "/health")
                self.end_headers()
                self.wfile.write(self.server.body if self.path == "/health" else b"")

        self.assertIn("HEALTHCHECK --interval=30s", IMAGE)
        self.assertIn("--start-interval=2s", IMAGE)
        command = json.loads(re.search(r"^    CMD (.+)$", IMAGE, re.MULTILINE)[1])
        # Only run this reviewed program, never arbitrary instructions from a build file.
        probe = ("from http.client import HTTPConnection; from urllib.parse import urlsplit; "
                 "u=urlsplit('http://127.0.0.1:8787/health'); c=HTTPConnection(u.netloc,timeout=2); "
                 "c.request('GET',u.path); r=c.getresponse(); "
                 """raise SystemExit(0 if r.status==200 and r.read(12)==b'{"ok":true}' else 1)""")
        self.assertEqual(command, ["python", "-IS", "-c", probe])
        # Exercise the image command on an ephemeral port with a nonworking proxy.
        env = dict(os.environ, http_proxy="http://127.0.0.1:1", no_proxy="", NO_PROXY="")
        with HTTPServer(("127.0.0.1", 0), Health) as server:
            worker = threading.Thread(target=server.serve_forever, args=(.02,), daemon=True)
            script = probe.replace(":8787/", f":{server.server_port}/").encode()
            worker.start()
            try:
                ok = b'{"ok":true}'
                for code, body, expected in ((200, ok, 0), (200, ok + b"x", 1), (200, b"{}", 1),
                                             (302, ok, 1), (503, ok, 1)):
                    with self.subTest(code=code, body=body):
                        server.code, server.body = code, body
                        run = subprocess.run([sys.executable, "-IS", "-"], input=script,
                                             env=env, capture_output=True, timeout=10)
                        self.assertEqual(run.returncode, expected, run.stderr)
                        self.assertEqual(run.stderr, b"")
            finally:
                server.shutdown()
                worker.join(2)

    def test_only_publish_on_loopback_and_keep_data_outside_the_image(self):
        ports = re.findall(r"^    ports:\n((?:      - .+\n)+)", COMPOSE, re.MULTILINE)
        self.assertEqual(ports, ['      - "127.0.0.1:8787:8787"\n'])
        self.assertIn("read_only: true", COMPOSE)
        self.assertIn("cap_drop: [ALL]", COMPOSE)
        self.assertIn("no-new-privileges:true", COMPOSE)
        self.assertIn("- console-data:/data", COMPOSE)
        self.assertIn("ANTI_SLOP_DB=/data/console.sqlite3", IMAGE)
        self.assertIn("install -d -m 0700 -o 10001 -g 10001 /data", IMAGE)
        self.assertIn("USER 10001:10001", IMAGE)
        self.assertIn("http://127.0.0.1:8787/health", IMAGE)

    def test_initialize_then_recover_using_only_image_files_and_stdlib(self):
        patterns = (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
        self.assertEqual(patterns[0], "**")
        self.assertEqual(set(patterns[1:]), {
            "!LICENSE", "!LICENSE-CODE", "!NOTICE", "!scorer/*.py", "!scorer/rules/*.json",
            "!scorer/console/*.html", "!scorer/console/*.css", "!scorer/console/*.js", "!scorer/console/*.svg",
        })
        self.assertIn('ENTRYPOINT ["python", "-m", "scorer.console"]', IMAGE)
        self.assertIn('CMD ["serve", "--host", "0.0.0.0", "--port", "8787"]', IMAGE)
        with tempfile.TemporaryDirectory() as work:
            for pattern in patterns[1:]:
                for source in ROOT.glob(pattern[1:]):
                    dest = Path(work) / source.relative_to(ROOT)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, dest)
            db = Path(work) / "console.sqlite3"
            env = dict(os.environ, ANTI_SLOP_DB=str(db))
            # Ignore PYTHONPATH and site-packages so a local install cannot mask a missing image file.
            options = {"cwd": work, "env": env, "text": True, "capture_output": True, "timeout": 10}
            init = subprocess.run([sys.executable, "-ES", "-m", "scorer.console", "init", "Test team"],
                                  check=True, **options)
            self.assertTrue(db.is_file())
            recover = subprocess.run([sys.executable, "-ES", "-m", "scorer.console", "recover", "Test team"],
                                     check=True, **options)
            for run in (init, recover):
                self.assertTrue(re.fullmatch(r"asi_[A-Za-z0-9_-]{43}\n", run.stdout))
                self.assertFalse(run.stdout.strip() in run.stderr)
            self.assertFalse(init.stdout == recover.stdout)
