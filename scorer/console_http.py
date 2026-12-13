# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Serve a private console from fixed package assets and a bearer-authenticated JSON API."""
import ipaddress
import json
import math
import re
import socket
import sqlite3
import threading
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import console_reports, console_store
from .ai_transport import unique_fields

MAX_BODY = 2 * 1024 * 1024
MAX_ACTIVE = 8
ADMISSION_WAIT = 0.25
BUSY_WAIT = 0.1
STORE_WAIT = 2
_BUSY = "Console busy. Wait a moment and check the current state before retrying."
READ_DEADLINE = 30
ASSETS = Path(__file__).with_name("console")
_FILES = {"/": ("index.html", "text/html"), "/console.js": ("console.js", "text/javascript"),
          "/console.css": ("console.css", "text/css"), "/mark.svg": ("mark.svg", "image/svg+xml")}
_CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
        "connect-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
# Only fixed, actionable validation hints may cross the HTTP boundary.
_HINTS = frozenset({
    "Team review storage is full. Ask an owner to delete older reviews.",
    "Choose a report under 1 MiB without dashboard keys.",
    "Invalid or inconsistent local comparison report.",
    "Revoke an unused key before creating another.",
    "Cannot revoke the current key.",
    "Use a repository name or owner/name.",
    "Use a short, plain label without credentials.",
    "Use a model ID without a URL or credentials.",
    "Unknown provider or language.",
    "Item unavailable for this team.",
})


def _number(text):
    if len(text) > 128 or not math.isfinite(float(text)):
        raise ValueError
    return float(text) if any(c in text for c in ".eE") else int(text)


class _Handler(BaseHTTPRequestHandler):
    timeout = 10
    default_request_version = "HTTP/1.0"

    def log_message(self, *args):
        pass  # The default logger includes the raw request target.

    def parse_request(self):
        if not super().parse_request():
            return False
        # The standard handler silently normalizes a leading double slash.
        parts = self.requestline.split()
        if len(parts) != 3 or parts[1] != self.path:
            self.send_error(400)
            return False
        return True

    def _reply(self, status, data, mime="application/json"):
        self.close_connection = True
        self.send_response_only(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.send_header("Content-Security-Policy", _CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        if status == 503:
            self.send_header("Retry-After", "1")
        if status == 401:
            self.send_header("WWW-Authenticate", "Bearer")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _error(self, status, message):
        self._reply(status, json.dumps({"error": message}).encode())

    def send_error(self, code, message=None, explain=None):
        # Never echo HTTP parser diagnostics, including invalid method names.
        self._error(code, "Invalid HTTP request.")

    def do_GET(self):
        if self.path == "/health":
            return self._reply(200, b'{"ok":true}')
        if self.path not in _FILES:
            return self._error(404, "Unknown path.")
        name, mime = _FILES[self.path]
        try:
            data = (ASSETS / name).read_bytes()
        except OSError:
            return self._error(500, "Console asset unavailable.")
        self._reply(200, data, mime)

    def _one(self, header):
        values = self.headers.get_all(header, [])
        return values[0] if len(values) == 1 else ""

    def do_POST(self):
        route = re.fullmatch(r"/api/([a-z][a-z0-9_-]{0,47})", self.path)
        if not route:
            return self._error(404, "Unknown path.")
        bearer = re.fullmatch(r"(?i:Bearer) (asi_[a-zA-Z0-9_-]{43})", self._one("Authorization"))
        if not bearer:
            return self._error(401, "A valid bearer token is required.")
        if not re.fullmatch(r'application/json(?:\s*;\s*charset=(?:utf-8|"utf-8"))?',
                            self._one("Content-Type"), re.IGNORECASE | re.ASCII):
            return self._error(415, "Send UTF-8 application/json.")
        size = self._one("Content-Length")
        if ("Transfer-Encoding" in self.headers or "Content-Encoding" in self.headers
                or not re.fullmatch("[0-9]{1,10}", size)):
            return self._error(400, "Send one unencoded body with a content length.")
        length = int(size)
        if length > MAX_BODY:
            return self._error(413, "Request exceeds 2 MiB.")
        try:
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError
            data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                              parse_constant=_number, parse_int=_number, parse_float=_number)
            if not isinstance(data, dict):
                return self._error(400, "Send a JSON object.")
            # Store transactions all take a write lock. Queue here instead of making
            # every worker compete in SQLite's busy handler. Other processes still
            # coordinate through BEGIN IMMEDIATE and the membership check.
            if not self.server.store_slot.acquire(timeout=STORE_WAIT):
                return self._error(503, _BUSY)
            try:
                result = self.server.store.request(bearer[1], route[1], data, normalize_report=console_reports.summarize)
            finally:
                self.server.store_slot.release()
            payload = json.dumps(result, allow_nan=False).encode()
        except PermissionError:
            return self._error(401, "A valid bearer token is required.")
        except (ValueError, RecursionError) as error:
            hint = str(error)
            return self._error(400, hint if hint in _HINTS else "Check the action, JSON fields and values.")
        except socket.timeout:
            return self._error(408, "Request timed out.")
        except sqlite3.OperationalError as error:
            # sqlite_errorname was added in Python 3.11. Older drivers only give a message.
            if (getattr(error, "sqlite_errorname", "").startswith(("SQLITE_BUSY", "SQLITE_LOCKED"))
                    or str(error) in ("database is locked", "database table is locked")):
                return self._error(503, _BUSY)
            self._error(500, "The console could not complete this request.")
            raise
        except Exception:
            # Send a generic response, then let the server handle the failed worker.
            self._error(500, "The console could not complete this request.")
            raise
        self._reply(200, payload)


def _stop_reading(connection):
    with suppress(OSError):
        connection.shutdown(socket.SHUT_RD)


class _BusyHandler(_Handler):
    """Reply without reading a queued request or starting another worker."""
    timeout = 0.1

    def handle(self):
        self.command = None
        self.request_version = self.default_request_version
        self._error(503, _BUSY)


class _Server(ThreadingHTTPServer):
    # Absorb brief bursts in the socket backlog, keeping the worker limit fixed.
    request_queue_size = 4 * MAX_ACTIVE

    def __init__(self, address, port, path):
        self.address_family = socket.AF_INET6 if address.version == 6 else socket.AF_INET
        self.store = console_store.Store(path, create=False)
        self.store_slot = threading.Lock()
        self.slots = threading.BoundedSemaphore(MAX_ACTIVE)
        self._admission_wait = ADMISSION_WAIT
        super().__init__((str(address), port), _Handler)

    def handle_error(self, request, client_address):
        pass  # Tracebacks can include request data. Also covers disconnected clients.

    def process_request(self, request, client_address):
        # Only the listener changes this timeout. Allow a short pause, then
        # limit how long each queued connection delays the next during overload.
        if not self.slots.acquire(timeout=self._admission_wait):
            self._admission_wait = BUSY_WAIT
            with suppress(OSError):
                _BusyHandler(request, client_address, self)
            return self.shutdown_request(request)
        self._admission_wait = ADMISSION_WAIT
        try:
            super().process_request(request, client_address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        # An idle timeout alone lets a slow trickle hold a worker indefinitely.
        deadline = threading.Timer(READ_DEADLINE, _stop_reading, args=(request,))
        try:
            deadline.start()
            super().process_request_thread(request, client_address)
        finally:
            deadline.cancel()
            self.slots.release()


def listen_address(host):
    """Keep invalid host arguments out of diagnostics and terminal output."""
    try:
        if host is not None and "%" in host:
            raise ValueError
        return ipaddress.ip_address("127.0.0.1" if host in (None, "localhost") else host)
    except ValueError:
        raise ValueError("Choose localhost or a literal IPv4 or IPv6 address.") from None


def make_server(host, port, path):
    """Bind a literal address. Keep explicit non-loopback listeners behind a trusted TLS proxy."""
    return _Server(listen_address(host), port, path)
