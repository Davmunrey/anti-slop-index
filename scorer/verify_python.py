# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check Python text with the trusted Ruff executable on PATH."""
import json
import os
import re
import subprocess
import tempfile

_RULE = re.compile(r"E9[0-9]{2}|[FBS][0-9]{3}|invalid-syntax")
_NAME = re.compile(r"[a-z][a-z0-9-]{0,90}")
_INVALID = "Ruff returned an invalid report."


def _unique_fields(pairs: list) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError(_INVALID)
    return fields


def _invalid_constant(value: str):
    # The standard decoder otherwise accepts NaN and Infinity outside the JSON grammar.
    raise ValueError(_INVALID)


def _finding(item: dict) -> dict:
    if not isinstance(item, dict) or not isinstance(item.get("location"), dict):
        raise ValueError(_INVALID)
    code = item.get("code")
    name = item.get("name")
    # Earlier Ruff versions used a null code for parser errors.
    if code is None and (name == "invalid-syntax" or ("code" in item and name is None)):
        code = "invalid-syntax"
    if not isinstance(code, str) or not _RULE.fullmatch(code):
        raise ValueError(_INVALID)
    if name is None and code == "invalid-syntax":
        name = "invalid-syntax"
    if not isinstance(name, str) or not _NAME.fullmatch(name):
        raise ValueError(_INVALID)
    line = item["location"].get("row")
    column = item["location"].get("column")
    if any(type(n) is not int or n < 1 for n in (line, column)):
        raise ValueError(_INVALID)
    return {"rule": code, "name": name, "line": line, "column": column}


def check_python(source: str, suffix: str) -> list:
    """Return rule IDs, names and locations. A clean run requires both status zero and an empty JSON array."""
    if suffix not in (".py", ".pyi"):
        raise ValueError("Expected a Python file or stub.")
    command = ["ruff", "check", "--isolated", "--no-cache", "--ignore-noqa",
               "--select", "E9,F,B,S", "--output-format", "json", "--stdin-filename", "input" + suffix, "-"]
    with tempfile.TemporaryDirectory() as folder:
        try:
            # The executable comes from trusted PATH. Only stdin carries project text.
            result = subprocess.run(command, cwd=folder, input=source, encoding="utf-8",
                                    env={"PATH": os.environ.get("PATH", os.defpath), "HOME": folder},
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15)
            items = json.loads(result.stdout, object_pairs_hook=_unique_fields,
                               parse_constant=_invalid_constant)
        except (ValueError, RecursionError, TypeError):
            # Decoding errors can include the source or part of the tool's output.
            raise ValueError(_INVALID) from None
    if not isinstance(items, list) or result.returncode != int(bool(items)):
        raise ValueError(_INVALID)
    return [_finding(item) for item in items]
