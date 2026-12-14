# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check JavaScript or TypeScript text with the trusted Oxlint executable on PATH."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

_SUFFIXES = (".js", ".jsx", ".cjs", ".mjs", ".ts", ".tsx", ".cts", ".mts")
_RULE = re.compile(r"[a-z][a-z0-9_-]{0,40}\(([a-z][a-z0-9-]{0,90})\)")
_INVALID = "Oxlint returned an invalid report."


def _unique_fields(pairs: list) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError(_INVALID)
    return fields


def _invalid_constant(value: str):
    raise ValueError(_INVALID)


def _finding(item: dict, filename: str) -> dict:
    if not isinstance(item, dict) or item.get("filename") != filename or item.get("severity") != "error":
        raise ValueError(_INVALID)
    if "code" in item:
        code = item["code"]
        match = _RULE.fullmatch(code) if isinstance(code, str) else None
        if not match:
            raise ValueError(_INVALID)
        name = match[1]
    else:
        # Oxlint omits the rule code for parser errors.
        code = name = "invalid-syntax"
    labels = item.get("labels")
    if not isinstance(labels, list) or not labels:
        raise ValueError(_INVALID)
    for label in labels:
        if not isinstance(label, dict) or not isinstance(label.get("span"), dict):
            raise ValueError(_INVALID)
        if any(type(n) is not int or n < 1 for n in (label["span"].get("line"), label["span"].get("column"))):
            raise ValueError(_INVALID)
    # Secondary labels describe related locations for the same issue.
    first = labels[0]["span"]
    return {"rule": code, "name": name, "line": first["line"], "column": first["column"]}


_REACT = re.compile(r"""(?:\bfrom\s*|\brequire\s*\(\s*|\bimport\s*\(\s*|^\s*import\s+)["'](?:p?react(?:-dom)?)(?:/[^"']*)?["']"""
                    r"""|@jsx(?:ImportSource)?\b""", re.MULTILINE)


def uses_react(source: str, suffix: str) -> bool:
    """Treat JSX files and modules that load React as components."""
    return suffix in (".jsx", ".tsx") or bool(_REACT.search(source))


def check_js(source: str, suffix: str) -> list:
    """Check one private copy without loading project configuration or returning source text."""
    if suffix not in _SUFFIXES:
        raise ValueError("Expected a JavaScript or TypeScript file.")
    filename = "input" + suffix
    command = ["oxlint", "-c", "config.json", "--disable-nested-config", "--no-ignore", "-f", "json",
               "-D", "correctness", "-D", "no-eval", "-D", "no-new-func", "-D", "no-script-url",
               "--react-plugin", "-D", "react/no-danger", "-D", "react/jsx-no-target-blank",
               "-D", "react/jsx-no-script-url"]
    if not uses_react(source, suffix):
        # JSX in a .js file still gets the JSX rules. Only this one misreads ordinary functions that use `this`:
        # on 59 historical fixes, 199 of 262 whole-file warnings were react(no-this-in-sfc) on code that is not React.
        command += ["-A", "react/no-this-in-sfc"]
    command.append(filename)
    with tempfile.TemporaryDirectory() as folder:
        # Keep user configuration and Node startup options out of the tool process.
        env = {"PATH": os.environ.get("PATH", os.defpath), "HOME": folder, "XDG_CONFIG_HOME": folder}
        try:
            Path(folder, filename).write_bytes(source.encode("utf-8"))
            Path(folder, "config.json").write_bytes(b"{}")
            result = subprocess.run(command, cwd=folder, env=env, encoding="utf-8", timeout=15,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            report = json.loads(result.stdout, object_pairs_hook=_unique_fields,
                                parse_constant=_invalid_constant)
        except (ValueError, RecursionError, TypeError):
            raise ValueError(_INVALID) from None

    if not isinstance(report, dict) or not isinstance(report.get("diagnostics"), list):
        raise ValueError(_INVALID)
    files, rules = report.get("number_of_files"), report.get("number_of_rules")
    items = report["diagnostics"]
    if (type(files) is not int or files != 1 or type(rules) is not int or rules < 1
            or result.returncode != int(bool(items))):
        raise ValueError(_INVALID)
    return [_finding(item, filename) for item in items]
