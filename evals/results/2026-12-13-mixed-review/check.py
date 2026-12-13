# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review a reminder rollout offline. The snippets are data, never modules to load."""
import json
import os
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scorer import business, verify  # noqa: E402

# Days until renewal, reminders enabled, should send. Keep both boundaries and neighbors.
EXAMPLES = [(-1, True, False), (0, True, False), (1, True, True), (2, True, True),
            (3, True, True), (4, True, False), (2, False, False)]


class Pair(NamedTuple):
    path: str
    source: str
    wrong: str
    fix: str
    rule: str
    line: int
    case: int = 0


PAIRS = [
    Pair("worker.py", "def send(days, enabled):\n    return enabled and days >= 0 and days <= 3\n",
         ">= 0", ">= 1", "LOGIC001", 2, 2),
    Pair("preview.js", "export const send = (days, enabled) =>\n  enabled && days >= 1 && days < 3;",
         "< 3", "<= 3", "LOGIC001", 2, 5),
    Pair("queue.ts", "export function send(days: number, enabled: boolean): boolean {\n"
         "  if (days < 1 || days > 3) return false;\n  return true;\n}",
         "return true", "return enabled", "LOGIC001", 3, 7),
    Pair("Window.java", "class Window { boolean due(int days) {\n"
         "  if (days >= 1 || days <= 3) return true;\n  return false; } }",
         "||", "&&", "RANGE002", 2),
    Pair("Window.cs", "class Window { bool Due(int days) {\n"
         "  if (days < 1 && days > 3) return false;\n  return true; } }",
         "&&", "||", "RANGE001", 2),
    Pair("window.go", "package billing\nfunc Due(days int) bool {\n"
         "  if 1 <= days || days < 4 { return true }\n  return false\n}",
         "||", "&&", "RANGE002", 3),
    Pair("window.rs", "fn due(days: i32) -> bool {\n"
         "  if days <= 0 && days >= 4 { return false; }\n  true\n}",
         "&&", "||", "RANGE001", 2),
    Pair("window.php", "<?php function due(int $days): bool {\n"
         "  if ($days > 0 || $days <= 3) return true;\n  return false; }",
         "||", "&&", "RANGE002", 2),
    Pair("pending.sql", "SELECT id FROM subscriptions\nWHERE cancelled_at = NULL AND days_left BETWEEN 1 AND 3;",
         "= NULL", "IS NULL", "QUALITY006", 2),
    # This branch can run. Proving it excludes day three needs the policy.
    Pair("retry.go", "package billing\nfunc Retry(days int) bool {\n"
         "  if days >= 1 && days < 3 { return true }\n  return false\n}",
         "< 3", "<= 3", "", 3),
]


def inspect(pair, source):
    if pair.case:
        cases = [{"file": pair.path, "function": "send", "args": [days, enabled], "expected": expected}
                 for days, enabled, expected in EXAMPLES]
        groups = business.parse(json.dumps({"version": 1, "cases": cases}).encode())
        report = {"status": "passed", "findings": []}
        business.apply(report, source.encode(), groups[pair.path])
        if report.get("examples_checked") != len(cases):
            return None
    else:
        report = verify.review_bytes(pair.path, source.encode())
        if not pair.path.endswith(".sql") and not any("integer guards" in s for s in report.get("checks", [])):
            return None
    if report["status"] == "incomplete":
        return None
    return [(kind, item["rule"], item["line"], item.get("case", 0))
            for kind in ("findings", "advice") for item in report.get(kind, [])]


def grade(pair):
    original = inspect(pair, pair.source)
    corrected = inspect(pair, pair.source.replace(pair.wrong, pair.fix))
    if original is None or corrected is None:
        return "not checked"
    if corrected:
        return "signal on fix"
    if not pair.rule:
        return "inspect new signal" if original else "known gap"
    kind = "advice" if pair.rule == "QUALITY006" else "findings"
    if original != [(kind, pair.rule, pair.line, pair.case)]:
        return "unexpected result"
    return "matched"


def main():
    status = 0
    for pair in PAIRS:
        result = grade(pair)
        print(pair.path, pair.rule or "policy probe", result, sep=" | ")
        if result == "not checked":
            if pair.case or pair.path.endswith(".sql") or os.environ.get("ANTI_SLOP_AST") == "1":
                status = 2
        elif result not in ("matched", "known gap"):
            status = max(status, 1)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
