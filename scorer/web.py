# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Install or check bundled agent instructions without rewriting project text."""
from __future__ import annotations

import argparse
import os
import re
import stat
import sys
from pathlib import Path

TARGETS = {"agents": "AGENTS.md", "claude": "CLAUDE.md", "copilot": ".github/copilot-instructions.md"}


def existing_file(path: Path, info: os.stat_result, mode: str):
    """Open the same regular file we inspected. Never create it in append mode."""
    def opener(name, flags):
        flags = (flags & ~os.O_CREAT) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        return os.open(name, flags)

    stream = open(path, mode, opener=opener)
    current = os.fstat(stream.fileno())
    if (not os.path.samestat(info, current) or current.st_size != info.st_size
            or current.st_mtime_ns != info.st_mtime_ns or current.st_nlink != 1):
        stream.close()
        raise ValueError("File changed during inspection. Retry after reviewing the file.")
    return stream


def manage(root: Path, target: str, install: bool, instructions: str, prog: str, topic: str) -> int:
    path = root / TARGETS[target]
    label = repr(str(path))
    for parent in reversed(path.parents):
        if parent.is_symlink():
            raise ValueError(f"Refusing a symbolic link at {str(parent)!r}.")
    if not root.is_dir():
        raise ValueError(f"Expected an existing project directory at {str(root)!r}.")

    try:
        info = path.lstat()
    except FileNotFoundError:
        info = None
        raw = b""
    else:
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError(f"Expected a regular file without links at {label}.")
        with existing_file(path, info, "rb") as stream:
            raw = stream.read()

    if b"\0" in raw:
        raise ValueError(f"Expected UTF-8 text at {label}.")
    text = raw.decode("utf-8-sig").replace("\r\n", "\n")
    body = instructions.removesuffix("\n")
    block = f"<!-- {prog}:begin -->\n{body}\n<!-- {prog}:end -->\n"
    markers = re.findall(rf"<!--\s*{prog}\b", text, re.IGNORECASE)
    copies = text.count(body)
    if len(markers) == 2 and copies == 1 and "\n" + block in "\n" + text + "\n":
        print(f"{topic.capitalize()} instructions are current in {label}.")
        return 0
    if markers or copies:
        print(f"{prog}: Changed or ambiguous {topic} instructions in {label}. "
              f"Compare with '{prog} show' and review the block manually.", file=sys.stderr)
        return 1
    if not install:
        print(f"{prog}: Missing {topic} instructions in {label}.", file=sys.stderr)
        return 1

    # Only the new bytes are encoded. Keep a BOM, custom text and file permissions intact.
    separator = "" if not text or text.endswith("\n\n") else "\n" if text.endswith("\n") else "\n\n"
    newline = "\r\n" if b"\r\n" in raw else "\n"
    addition = (separator + block).replace("\n", newline).encode("utf-8")
    if info is None:
        path.parent.mkdir(exist_ok=True)
        with path.open("xb") as stream:
            stream.write(addition)
    else:
        with existing_file(path, info, "ab") as stream:
            stream.write(addition)
    print(f"Added {topic} instructions to {label}.")
    return 0


def run(prog: str, topic: str, argv: list[str] | None) -> int:
    parser = argparse.ArgumentParser(
        prog=prog, description=f"Install or check {topic} instructions without rewriting project text.",
        epilog="Instruction commands exit with 0 on success, 1 for missing or changed instructions, "
               "or 2 for a usage, path or file error.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show", help="Print the bundled instructions.")
    for name, help_text in (("init", "Add instructions without replacing existing text."),
                            ("check", "Check the instructions without writing files.")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--root", type=Path, default=Path("."), help="Existing project directory (default: .).")
        command.add_argument("--target", choices=TARGETS, default="agents",
                             help="Choose AGENTS.md (default), CLAUDE.md or .github/copilot-instructions.md.")
    if prog == "slop-code":
        commands.add_parser("cases", help="Explore rule examples, missed bugs and controls offline.")
        commands.add_parser("advisories", help="Preview public tool versions or check published advisories.")
        commands.add_parser("graph", help="Find static importers across named local Git checkouts.")
        commands.add_parser("generate-tests", help="Print tests for a file from its business examples.")
        commands.add_parser("repair", help="Preview a boundary fix or apply a reviewed edit by its hash.")
        commands.add_parser("verify", help="Check files with slop-code verify [--json] FILE ...")
        commands.add_parser("advise", help="Preview optional model advice with --list-providers or --provider.")
        commands.add_parser("compare", help="Review two local commits with --base REV --head REV.")
        commands.add_parser("bench", help="Score reviewers on known defects with TRUTH FINDINGS ...")
        commands.add_parser("coverage", help="Review changed Python lines with --base REF coverage.json.")
    args = parser.parse_args(argv)
    try:
        instructions = Path(__file__).with_name(f"{topic}.md").read_text(encoding="utf-8")
        if args.command == "show":
            sys.stdout.write(instructions)
            return 0
        return manage(args.root, args.target, args.command == "init", instructions, prog, topic)
    except (OSError, ValueError) as error:
        print(f"{prog}: {error}", file=sys.stderr)
        return 2


def main(argv: list[str] | None = None) -> int:
    return run("slop-web", "website", argv)


def code_main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if argv and argv[0] == "cases":
        from .review_cases import main as cases_main
        return cases_main(argv[1:])
    if argv and argv[0] == "advisories":
        from .advisories import main as advisories_main
        return advisories_main(argv[1:])
    if argv and argv[0] == "graph":
        from .repo_graph import main as graph_main
        return graph_main(argv[1:])
    if argv and argv[0] == "generate-tests":
        from .generate_tests import main as generate_main
        return generate_main(argv[1:])
    if argv and argv[0] == "repair":
        from .repair import main as repair_main
        return repair_main(argv[1:])
    if argv and argv[0] == "verify":
        from .verify import main as verify_main
        return verify_main(argv[1:])
    if argv and argv[0] == "advise":
        from .advise import main as advise_main
        return advise_main(argv[1:])
    if argv and argv[0] == "bench":
        from .review_bench import main as bench_main
        return bench_main(argv[1:])
    if argv and argv[0] == "compare":
        from .verify_compare import main as compare_main
        return compare_main(argv[1:])
    if argv and argv[0] == "coverage":
        from .patch_coverage import main as coverage_main
        return coverage_main(argv[1:])
    return run("slop-code", "coding", argv)


if __name__ == "__main__":
    sys.exit(main())
