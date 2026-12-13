# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Explain why a compiler baseline with a JS suffix can contain TypeScript."""
import re
from pathlib import PurePath

from .verify_calls import MAX_MODULE

_CASE = re.compile(r"//// \[tests/cases/(compiler|conformance)/(?:[\w-]+/)*([\w-]+)\.tsx?\] ////")
_BASELINE = re.compile(r"([\w-]+)(?:\([\w-]+=[\w-]+\))?\.js")
_SECTION = re.compile(r"//// \[([\w-]+)\.(tsx?|d\.ts|js)\]")


def _typescript_lines(lines):
    """Require a TypeScript input followed by a matching JS or declaration output."""
    inputs, locations = set(), set()
    paired = False
    name = suffix = None
    for number, line in enumerate(lines[2:], 3):
        if line.startswith("//// ["):
            marker = _SECTION.fullmatch(line)
            if not marker:
                return set()
            name, suffix = marker.groups()
        elif line.strip():
            if suffix in ("ts", "tsx"):
                inputs.add(name)
            elif name in inputs:
                paired = True
            if suffix != "js":
                locations.add(number)
    return locations if paired else set()


def explain_snapshot(filename, source, findings):
    """Keep the original diagnostic, reference and status. Never include fixture text."""
    parts = PurePath(filename).parts
    if (parts[-4:-2] != ("baselines", "reference") or len(source) > MAX_MODULE
            or not any(item["rule"] == "invalid-syntax" for item in findings)):
        return
    source = source.replace("\r\n", "\n")
    if any(char in source for char in "\r\u2028\u2029"):
        return
    lines = source.split("\n")
    header = _CASE.fullmatch(lines[0])
    baseline = _BASELINE.fullmatch(parts[-1])
    if (not header or not baseline or header[1] != parts[-2] or header[2] != baseline[1]
            or len(lines) < 3 or lines[1] or not _SECTION.fullmatch(lines[2])):
        return
    locations = _typescript_lines(lines)
    for issue in findings:
        if issue["rule"] == "invalid-syntax" and issue["line"] in locations:
            issue["problem"] = ("Oxlint parsed a TypeScript section of a compiler test snapshot as JavaScript. "
                                "The syntax may be intentional. Later checks may miss errors.")
            issue["fix"] = ("Compare the test input with the expected output. "
                            "Check each section in its own language before editing the snapshot.")
