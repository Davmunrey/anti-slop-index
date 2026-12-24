#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Run the offline site checks with an installed Firefox or Chromium browser.

    python3 scripts/check_site_browser.py firefox
    python3 scripts/check_site_browser.py google-chrome
"""
import argparse
from contextlib import contextmanager
import errno
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
PAGES = {f"/docs/{area}": ROOT / "docs" / area / "index.html"
         for area in ("", "directory/", "skills/", "review/", "compare/", "bench/", "setup/")}
PAGES["/tests/browser.html"] = ROOT / "tests" / "browser.html"


class Handler(BaseHTTPRequestHandler):
    """Serve only test inputs, including the original editor with its own CSP."""

    def do_GET(self):
        path = PAGES.get(self.path)
        if path is None:
            self.send_error(404)
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        size = int(self.headers.get("Content-Length", "0"))
        if self.path != "/result" or not 0 < size <= 4096:
            self.send_error(400)
            return
        result = json.loads(self.rfile.read(size))
        self.send_response(204)
        self.end_headers()
        self.server.result = result

    def log_message(self, *args):
        pass


@contextmanager
def temporary_profile():
    """Chrome helpers can finish flushing files after the main process exits."""
    folder = tempfile.TemporaryDirectory()
    try:
        yield folder.name
    finally:
        for attempt in range(6):
            try:
                folder.cleanup()
                break
            except OSError as exc:
                if exc.errno != errno.ENOTEMPTY or attempt == 5:
                    raise
                time.sleep(.1 * (attempt + 1))


def check(browser):
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server, temporary_profile() as profile:
        server.timeout = .25
        server.result = None
        url = f"http://127.0.0.1:{server.server_port}/tests/browser.html#report"
        args = (["-headless", "-no-remote", "-profile", profile] if "firefox" in Path(browser).name
                else ["--headless", "--no-first-run", "--user-data-dir=" + profile])
        with subprocess.Popen([browser, *args, url]) as process:
            try:
                limit = time.monotonic() + 60
                while server.result is None:
                    if process.poll() is not None:
                        raise SystemExit(f"{browser} exited without a result")
                    if time.monotonic() > limit:
                        raise SystemExit(f"{browser} did not report within 60 seconds")
                    server.handle_request()
            finally:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
        print(browser, server.result)
        return 0 if server.result.get("ok") is True else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("browser", help="browser executable, such as firefox or chromium")
    raise SystemExit(check(parser.parse_args().browser))
