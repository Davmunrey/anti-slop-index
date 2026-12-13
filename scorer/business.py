# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare bounded static predictions with independently supplied examples."""
import json
import os
import re
import stat
from pathlib import Path

from . import business_js, business_python

MANIFEST = "anti-slop.contracts.json"
LIMIT = 64 * 1024
SUFFIXES = (".py", ".js", ".ts")
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,95}")
_INVALID = "Use version 1 and 1 to 64 numeric examples with project-relative file paths."


def _unique(items):
    if len(dict(items)) != len(items):
        raise ValueError
    return dict(items)


def _valid(case):
    keys = {"file", "function", "args", "expected"}
    if not isinstance(case, dict) or set(case) not in (keys, keys | {"kwargs"}):
        return False
    name, fn = case["file"], case["function"]
    if (not isinstance(name, str) or not name.endswith(SUFFIXES) or len(name) > 512
            or any(part in ("", ".", "..") for part in name.split("/"))
            or re.search(r"[\\:\x00-\x1f\x7f\ud800-\udfff]", name)
            or not isinstance(fn, str) or not _IDENTIFIER.fullmatch(fn)):
        return False
    args, kwargs = case["args"], case.get("kwargs", {})
    if (not isinstance(args, list) or not isinstance(kwargs, dict) or len(args) + len(kwargs) > 32
            or ("kwargs" in case and not name.endswith(".py")) or any(not _IDENTIFIER.fullmatch(k) for k in kwargs)
            or any(type(a) not in (int, bool) or abs(a) > 10**9 for a in [*args, *kwargs.values()])):
        return False
    expected = case["expected"]
    if isinstance(expected, list):
        return (name.endswith(".py") and len(expected) <= 1024
                and all(type(v) is int and abs(v) <= 10**15 for v in expected))
    return type(expected) in (bool, int) and abs(expected) <= 10**15


def input_key(case):
    """Keep Boolean and integer inputs distinct even when Python equates them."""
    return json.dumps([case["file"], case["function"], case["args"], case.get("kwargs", {})],
                      sort_keys=True)


def parse(data):
    """Reject duplicate keys, unknown fields and empty manifests."""
    if len(data) > LIMIT:
        raise ValueError("The business example file exceeds 64 KiB.")
    try:
        config = json.loads(data.decode("utf-8-sig"), object_pairs_hook=_unique)
        if (not isinstance(config, dict) or set(config) != {"version", "cases"}
                or type(config["version"]) is not int or config["version"] != 1
                or not isinstance(config["cases"], list) or not 1 <= len(config["cases"]) <= 64
                or not all(_valid(case) for case in config["cases"])):
            raise ValueError
    except (ValueError, RecursionError):
        raise ValueError(_INVALID) from None
    grouped, seen = {}, set()
    for number, case in enumerate(config["cases"], 1):
        # A conflicting pair of answers would fail every implementation.
        inputs = input_key(case)
        if inputs in seen:
            raise ValueError("Provide one expected result per distinct business example input.")
        seen.add(inputs)
        grouped.setdefault(case["file"], []).append((number, case))
    return grouped


def read_local(path, filenames):
    """Only explicit CLI arguments authorize a local file read."""
    manifest = Path(path)
    try:
        if not stat.S_ISREG(manifest.lstat().st_mode):
            raise OSError
        with manifest.open("rb") as stream:
            grouped = parse(stream.read(LIMIT + 1))
    except OSError:
        raise ValueError("Pass a readable, regular business example file.") from None
    selected, matched = {}, []
    for name in filenames:
        relative = os.path.relpath(name).replace(os.sep, "/")
        selected[name] = grouped.get(relative)
        if relative in grouped:
            matched.append(relative)
    if sorted(matched) != sorted(grouped):
        raise ValueError("Pass each file named in the examples once, relative to the project root.")
    return selected


def _difference(value, expected):
    if isinstance(expected, list) and isinstance(value, list):
        if len(value) != len(expected):
            return "returns the wrong number of items"
        return None if value == expected else "returns different items"
    if type(expected) is int and type(value) in (int, float):
        if value == expected:
            return None
        return "returns too much" if value > expected else "returns too little"
    if type(expected) is bool and type(value) is bool:
        return None if value == expected else "returns the opposite Boolean result"
    return "returns the wrong result type"


def apply(report, data, cases, *, origin="Business", target=None, predictor=None):
    """Never include the function, arguments, or return values in shared output."""
    try:
        source = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        source = None
    outcomes = {}
    for number, case in cases:
        outcomes[number] = "unknown"
        try:
            related = {}
            if predictor is not None:
                value, line, column, related = predictor(case)
            elif case["file"].endswith(".py"):
                value, line, column = business_python.predict(source, case["function"], case["args"],
                                                              case.get("kwargs", {}))
            else:
                value, line, column = business_js.predict(source, case["function"], case["args"],
                                                          typed=case["file"].endswith(".ts"))
        except ValueError:
            if report["status"] != "incomplete":
                report.update(status="incomplete", reason=f"{origin} example {number} could not be evaluated.",
                              next_step="Check the target, arguments and expression. Run a trusted behavior test.")
            continue
        report["examples_checked"] = report.get("examples_checked", 0) + 1
        difference = _difference(value, case["expected"])
        outcomes[number] = "mismatch" if difference else "match"
        if not difference:
            continue
        finding = {"rule": "LOGIC001", "name": "business-example", "line": line, "column": column,
                   "problem": f"{origin} example {number} {difference}.",
                   "fix": "Compare the expression with the expected result and test both sides of the boundary.",
                   "reference": None, "case": number, **related}
        if target:
            # When only the manifest changed, keep the finding on that path and
            # link the expression in the unchanged file at the reviewed revision.
            finding.update(line=1, column=1, definition={"file": target, "line": line, "column": column})
        report["findings"].append(finding)
        if report["status"] == "passed":
            report["status"] = "findings"
    return outcomes


def base_results(context):
    """Only explicit outcomes can populate a comparison. Counts never imply a match."""
    rows = context.get("base_examples", [])
    if not isinstance(rows, list) or len(rows) > 64:
        raise ValueError
    results = {}
    for row in rows:
        number, result = row["case"], row["result"]
        if (type(number) is not int or not 1 <= number <= 64 or number in results
                or result not in ("match", "mismatch", "unknown")):
            raise ValueError
        results[number] = result
    return results


def paired_results(left, right):
    a, b = [base_results(side.get("context", {})) for side in (left, right)]
    return [(number, a.get(number, "not checked"), b.get(number, "not checked"))
            for number in sorted(a.keys() | b.keys())]
