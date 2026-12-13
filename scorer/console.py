# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Run the team review console on your own machine."""
import argparse
import os
from pathlib import Path
import sqlite3
import sys

from . import console_http, console_push, console_store


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("Check the console arguments with slop-console --help.")


def _serve(args, path):
    console_http.listen_address(args.host)  # Validate before creating an owner key.
    first = args.command == "start" and not path.exists()
    if first:
        token = console_store.Store(path).create_team("Personal")
        print("Save this Personal team owner key now. Use it to sign in.", file=sys.stderr)
        print(token, flush=True)
    if args.host not in ("127.0.0.1", "localhost", "::1"):
        print("Network listener. Restrict it to a private network behind an HTTPS proxy.", file=sys.stderr)
    with console_http.make_server(args.host, args.port, path) as server:
        host = f"[{args.host}]" if ":" in args.host else args.host
        print(f"Review console at http://{host}:{server.server_port}/", file=sys.stderr, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["push"]:
        return console_push.main(argv[1:])
    parser = _Parser(prog="slop-console", description=__doc__,
                     epilog="Set ANTI_SLOP_DB to override ~/.anti-slop/console.sqlite3.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("init", "Create a team and print its first owner key."),
                            ("recover", "Print an additional owner key for an existing team.")):
        commands.add_parser(name, help=help_text).add_argument("team")
    for name, help_text in (("start", "Start locally. Create a personal team on first use."),
                            ("serve", "Serve an existing console without creating access keys.")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--host", default="127.0.0.1")
        command.add_argument("--port", type=int, default=8787)
    commands.add_parser("push", help="Send a comparison report to a console. See push --help.")
    try:
        args = parser.parse_args(argv)
        path = Path(os.environ.get("ANTI_SLOP_DB", "~/.anti-slop/console.sqlite3")).expanduser()
        if args.command in ("init", "start"):
            path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        if args.command in ("init", "recover"):
            store = console_store.Store(path, create=args.command == "init")
            print(store.create_team(args.team) if args.command == "init" else store.recover(args.team))
        else:
            if not 0 <= args.port <= 65535:
                raise ValueError("Choose a port from 0 to 65535.")
            _serve(args, path)
        return 0
    except ValueError as error:
        print(f"slop-console: {error}", file=sys.stderr)
    except (OSError, sqlite3.Error):
        print("slop-console: Check the database path, permissions and listen address.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
