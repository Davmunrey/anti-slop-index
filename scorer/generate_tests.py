# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Render one runnable test suite from a contract. Never load the target during generation."""
import argparse
import json
from pathlib import Path
import re
import stat
import sys

from . import business, web


def _regular(path):
    if any(parent.is_symlink() for parent in path.parents):
        raise ValueError
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError
    return info


def _python(filename, cases):
    lines = [
        "# Save in the project root. Running these tests executes the selected module.",
        "from pathlib import Path",
        "from runpy import run_path",
        "import unittest",
        "",
        "",
        "class ContractTests(unittest.TestCase):",
        "    @classmethod",
        "    def setUpClass(cls):",
        f"        path = Path(__file__).resolve().parent / {filename!r}",
        "        cls.subject = run_path(str(path))",
    ]
    for number, case in cases:
        args = case["args"]
        kwargs = dict(sorted(case.get("kwargs", {}).items()))
        expected = case["expected"]
        lines.extend((
            "",
            f"    def test_case_{number:02d}(self):",
            f"        actual = self.subject[{case['function']!r}](*{args!r}, **{kwargs!r})",
        ))
        if type(expected) is bool:
            lines.append(f"        self.assertIs(actual, {expected!r})")
            continue
        if isinstance(expected, list):
            lines.append("        self.assertIs(type(actual), list)")
            lines.append("        self.assertTrue(all(type(item) is int for item in actual))")
        else:
            # Like business._difference, accept an equal float but never a Boolean.
            lines.append("        self.assertIn(type(actual), (int, float))")
        lines.append(f"        self.assertEqual(actual, {expected!r})")
    lines.extend(("", "", 'if __name__ == "__main__":', "    unittest.main()", ""))
    return "\n".join(lines)


def _node(filename, cases):
    lines = [
        "// Save in the project root. Running these tests executes the selected module.",
        'import { strictEqual } from "node:assert";',
        'import { test } from "node:test";',
        f'import * as subject from {json.dumps("./" + filename)};',
    ]
    for number, case in cases:
        lines.extend((
            "",
            f'test("Contract case {number}", () => {{',
            f'  const fn = subject[{json.dumps(case["function"])}];',
            f'  const actual = fn(...{json.dumps(case["args"])});',
            # JavaScript can produce -0. Contracts compare it equal to 0.
            f'  strictEqual(actual === 0 ? 0 : actual, {json.dumps(case["expected"])});',
            "});",
        ))
    return "\n".join(lines) + "\n"


def generate(filename, contracts=business.MANIFEST):
    """Select by exact project path. Only read data from the explicit manifest."""
    path = Path(filename)
    # A filename also becomes a module specifier. Exclude URL escapes, query
    # strings, dot segments, drive prefixes and path aliases on either platform.
    if (not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_./-]{0,511}", filename)
            or path.as_posix() != filename or ".." in path.parts
            or any(part.startswith(".") or part.endswith(".") for part in path.parts)):
        raise ValueError
    manifest = Path(contracts)
    info = _regular(manifest)
    with web.existing_file(manifest, info, "rb") as stream:
        cases = business.parse(stream.read(business.LIMIT + 1))[filename]
    _regular(path)
    return _python(filename, cases) if filename.endswith(".py") else _node(filename, cases)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="slop-code generate-tests",
        description="Print tests with the contract inputs and answers. Run only on trusted code.")
    parser.add_argument("file", help="One project-relative .py, .js or .ts file in the contract.")
    parser.add_argument("--contracts", default=business.MANIFEST, help="Defaults to anti-slop.contracts.json.")
    args = parser.parse_args(argv)
    try:
        suite = generate(args.file, args.contracts)
    except (OSError, KeyError, ValueError):
        print("Cannot generate tests. Check the manifest, exact target path and file types.", file=sys.stderr)
        return 2
    sys.stdout.write(suite)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
