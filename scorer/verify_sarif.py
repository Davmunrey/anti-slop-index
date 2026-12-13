# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Import advisory locations from local SARIF 2.1.0 without trusting the producer."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
from urllib.parse import unquote

_REPORT_BYTES = 8 * 1024 * 1024
_SOURCE_BYTES = 2 * 1024 * 1024
_MAX_LOCATIONS = 4096
_INVALID = "Supply complete local SARIF 2.1.0 reports with project-relative source locations."
_STALE = "A SARIF location or digest does not match the selected source. Regenerate the reports."
_TOOLS = {s.lower(): s for s in ("Clang", "GCC", "rustc", "TypeScript", "CodeQL", "Semgrep",
                                 "Gitleaks", "jscpd", "Ruff", "ESLint", "Oxlint", "golangci-lint")}
_DEFAULT = "Inspect the original diagnostic privately and rerun the tool on this revision."
_FIXES = {
    "Gitleaks": "Review the possible credential privately. Rotate it if real and remove it from source.",
    "jscpd": "Compare the reported blocks and extract shared code if they should change together.",
}


def _read(path, limit):
    path = Path(path)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError
    return data


def _unique(items):
    values = dict(items)
    if len(items) != len(values):
        raise ValueError
    return values


def _integer(raw):
    if len(raw) > 20:
        raise ValueError
    return int(raw)


def _path(location, run):
    """Treat the URI as a lookup key only. Never fetch, resolve or open it."""
    raw = location["uri"]
    if len(raw) > 4096 or re.search(r"%(?![0-9a-fA-F]{2})", raw):
        raise ValueError
    # GCC describes its working directory. Ruff emits absolute file URIs.
    # Convert only the exact current root to a relative lookup key.
    base = location.get("uriBaseId", "%SRCROOT%")
    root = Path.cwd().as_uri().rstrip("/") + "/"
    if base == "PWD":
        if run["originalUriBaseIds"]["PWD"] != {"uri": root}:
            raise ValueError
    elif base != "%SRCROOT%":
        raise ValueError
    if raw.startswith(root) and "uriBaseId" not in location:
        raw = raw[len(root):]
    name = unquote(raw, errors="strict").removeprefix("./")
    if (re.search(r"[\\:?#%\x00-\x1f\ud800-\udfff]", name)
            or any(part in ("", ".", "..") for part in name.split("/"))):
        raise ValueError
    return name


def _active(item):
    if item.get("kind", "fail") not in ("fail", "open", "review", "pass", "notApplicable", "informational"):
        raise ValueError
    return (item.get("kind") not in ("pass", "notApplicable", "informational")
            and item.get("baselineState") != "absent"
            and not any(s.get("status", "accepted") == "accepted" for s in item.get("suppressions", [])))


def _locations(run):
    driver = run["tool"]["driver"]["name"]
    results = run["results"]
    columns = run.get("columnKind", "utf16CodeUnits")
    if (not isinstance(driver, str) or not driver.strip() or not isinstance(results, list)
            or columns not in ("unicodeCodePoints", "utf16CodeUnits") or run.get("externalPropertyFileReferences")
            or any(item["executionSuccessful"] is not True for item in run.get("invocations", []))):
        raise ValueError
    tool = _TOOLS.get(driver.lower(), "An external tool")
    if re.fullmatch(r"GNU C(?:\+\+)?[0-9]{0,2}", driver):
        tool = "GCC"
    artifacts = run.get("artifacts", [])
    if not isinstance(artifacts, list):
        raise ValueError
    for result in results:
        if not _active(result):
            continue
        locations = result["locations"]
        if not isinstance(locations, list) or not locations:
            raise ValueError
        for location in locations:
            physical = location["physicalLocation"]
            artifact = physical["artifactLocation"]
            digest = None
            if "index" in artifact:
                index = artifact["index"]
                if type(index) is not int or not 0 <= index < len(artifacts):
                    raise ValueError
                entry = artifacts[index]
                path = _path(entry["location"], run)
                if "uri" in artifact and _path(artifact, run) != path:
                    raise ValueError
                digest = entry.get("hashes", {}).get("sha-256")
            else:
                path = _path(artifact, run)
            region = physical["region"]
            line, column = region["startLine"], region.get("startColumn", 1)
            if any(type(n) is not int or n < 1 for n in (line, column)):
                raise ValueError
            yield path, line, column, tool, columns, digest


def _load(paths, selected):
    if len(paths) > 16:
        raise ValueError
    remaining = _REPORT_BYTES
    pending = {}
    count = 0
    for path in paths:
        raw = _read(path, remaining)
        remaining -= len(raw)
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique,
                          parse_constant=_integer, parse_int=_integer)
        runs = data["runs"]
        if data["version"] != "2.1.0" or not isinstance(runs, list) or not runs:
            raise ValueError
        for run in runs:
            for name, line, column, tool, columns, digest in _locations(run):
                if name in selected:
                    count += 1
                    if count > _MAX_LOCATIONS:
                        raise ValueError
                    pending.setdefault(name, []).append((line, column, tool, columns, digest))
    return pending


def _validate(pending, selected):
    remaining = 32 * 1024 * 1024
    advice = {}
    for name, rows in pending.items():
        # Only the user's explicit source argument authorizes this local read.
        data = _read(selected[name]["file"], min(remaining, _SOURCE_BYTES))
        remaining -= len(data)
        actual = hashlib.sha256(data).hexdigest()
        source = data.decode("utf-8-sig")
        if "\0" in source:
            raise ValueError
        wanted = {r[0] for r in rows}
        lengths = {}
        for n, text in enumerate(io.StringIO(source, newline=None), 1):
            if n in wanted:
                text = text.rstrip("\n")
                lengths[n] = {"unicodeCodePoints": len(text), "utf16CodeUnits": len(text.encode("utf-16-le")) // 2}
        for line, column, tool, columns, digest in rows:
            if (digest is not None and digest != actual) or line not in lengths or column > lengths[line][columns] + 1:
                raise ValueError
            advice[name, line, column, tool] = dict(
                rule="SARIF001", name="external-sarif", line=line, column=column, external=True,
                problem=f"{tool} flagged this location in an unverified SARIF report.",
                fix=_FIXES.get(tool, _DEFAULT), reference=None)
    return advice


def apply(paths: list[str], reports: list[dict]) -> int:
    """Attach unique advisory locations atomically. No message, rule ID or snippet is copied."""
    if not paths:
        return 0
    try:
        selected = {}
        for report in reports:
            key = os.path.relpath(report["file"]).replace(os.sep, "/")
            if key in selected:
                raise ValueError
            selected[key] = report
        pending = _load(paths, selected)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        raise ValueError(_INVALID) from None
    try:
        advice = _validate(pending, selected)
    except (OSError, ValueError):
        raise ValueError(_STALE) from None
    for (name, *_), item in advice.items():
        selected[name].setdefault("advice", []).append(item)
    return len(advice)
