# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Upload one slop-code compare --json report or proposal pair to your console."""
import argparse
import http.client
import json
import os
import re
import sys
from contextlib import closing
from pathlib import Path

from .ai_transport import TIMEOUT, _read, _valid_host, invalid_number, unique_fields

MAX_BYTES = 2 * 1024 * 1024
_ORIGIN = re.compile(r"(?i:(https?))://([A-Za-z0-9.-]+|\[[0-9A-Fa-f:.]+\])(?::([0-9]{1,5}))?")
_REPO = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?")
_ERRORS = (OSError, ValueError, OverflowError, RecursionError, http.client.HTTPException)


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally repeats unrecognized arguments, which may contain secrets.
        raise ValueError("Check the push arguments with --help.")


def _origin(url):
    match = _ORIGIN.fullmatch(url)
    if not match:
        raise ValueError
    scheme, host, port = match.groups()
    secure = scheme.lower() == "https"
    port = int(port or (443 if secure else 80))
    if (not _valid_host(host) or not 1 <= port <= 65535
            or not secure and host not in ("127.0.0.1", "[::1]")):
        raise ValueError
    return secure, host.strip("[]"), port


def _body(args):
    if (len(args.repo) > 160 or not _REPO.fullmatch(args.repo) or {".", ".."}.intersection(args.repo.split("/"))
            or not args.label.strip() or len(args.label) > 160 or not args.label.isprintable()):
        raise ValueError
    if args.file == "-":
        raw = getattr(sys.stdin, "buffer", sys.stdin).read(MAX_BYTES + 1)
        if isinstance(raw, str):
            raw = raw.encode()
    else:
        with Path(args.file).open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError
    report = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields, parse_constant=invalid_number)
    # Leave normalization to the server. Refuse to forward an unrelated JSON file.
    if not isinstance(report, dict) or not (
            isinstance(report.get("files"), list)
            or all(isinstance(report.get(side), dict) for side in ("left", "right"))):
        raise ValueError
    data = {"repo": args.repo, "label": args.label, "report": report}
    body = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    if len(body) > MAX_BYTES:
        raise ValueError
    return body


def _post(origin, key, body):
    secure, host, port = origin
    connect = http.client.HTTPSConnection if secure else http.client.HTTPConnection
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json", "Accept": "application/json"}
    # A direct connection ignores proxy environment variables and never follows redirects.
    with closing(connect(host, port, timeout=TIMEOUT)) as conn:
        conn.request("POST", "/api/import", body, headers)
        reply = conn.getresponse()
        if reply.status != 200:
            raise ValueError
        data = _read(reply)
    if (not isinstance(data, dict) or set(data) != {"id"} or type(data["id"]) is not int
            or not 1 <= data["id"] <= 2**63 - 1):
        raise ValueError
    return data["id"]


def main(argv=None):
    parser = _Parser(prog="slop-console push", description=__doc__, allow_abbrev=False,
                     epilog="Set ANTI_SLOP_CONSOLE_KEY in the environment. Input and request must each fit in 2 MiB.")
    parser.add_argument("--repo", required=True, help="Repository name or owner/name.")
    parser.add_argument("--label", required=True, help="Review label, such as PR 123.")
    parser.add_argument("--url", default=os.environ.get("ANTI_SLOP_URL", ""),
                        help="Console origin, default ANTI_SLOP_URL. HTTP is allowed only on 127.0.0.1 or [::1].")
    parser.add_argument("file", nargs="?", default="-", help="JSON file or - for standard input (default).")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code  # --help
    except ValueError:
        print("Check the push arguments with slop-console push --help.", file=sys.stderr)
        return 2
    key = os.environ.get("ANTI_SLOP_CONSOLE_KEY", "")
    if not re.fullmatch(r"asi_[A-Za-z0-9_-]{43}", key):
        print("Set ANTI_SLOP_CONSOLE_KEY to a valid console key.", file=sys.stderr)
        return 2
    try:
        origin = _origin(args.url)
    except ValueError:
        print("Use --url or ANTI_SLOP_URL with an HTTPS origin or a loopback HTTP origin.", file=sys.stderr)
        return 2
    try:
        body = _body(args)
        if key.encode() in body:
            raise ValueError
    except _ERRORS:
        print("Check the repository, label and UTF-8 comparison JSON. The upload limit is 2 MiB.", file=sys.stderr)
        return 2
    try:
        review = _post(origin, key, body)
    except _ERRORS:
        print("Could not confirm the import. Check the console before retrying.", file=sys.stderr)
        return 1
    print(f"Imported review {review}.")
    return 0
