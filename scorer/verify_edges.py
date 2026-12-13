# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest Python boundary tests from the syntax tree already used for calls."""
from .verify_denominators import inspect_denominators
from .verify_first_item import inspect_first_item
from .verify_precision import inspect_precision

MAX_SUGGESTIONS = 10
CHECKS = (
    (inspect_precision, "PY-PRECISION001", "integer-division-precision",
     "True division can round an integer quotient.",
     "Try a large exact multiple. Use // only if the quotient must stay integral."),
    (inspect_denominators, "PY-ZERO001", "zero-denominator",
     "The progress calculation may divide by zero.",
     "Test the initial state and an empty workload. Decide what to return before any work completes."),
    (inspect_first_item, "PY-INDEX001", "empty-sequence",
     "The first item may be absent.",
     "Test an empty input. Check the precondition before reading the first item."),
)


def suggest(tree, lines, report):
    """Keep the original file order and never expose the source in a suggestion."""
    notes = []
    try:
        for inspect, rule, name, problem, fix in CHECKS:
            for index, node in enumerate(inspect(tree)):
                line = lines[node.lineno - 1]
                column = len(line.encode("utf-8")[:node.col_offset].decode("utf-8")) + 1
                notes.append(dict(rule=rule, name=name, line=node.lineno, column=column,
                                  problem=problem, fix=fix, reference=None))
                if index >= MAX_SUGGESTIONS:
                    break
    except (RecursionError, OverflowError, ValueError):
        report["edge_checks_limited"] = True
        return
    report["edge_checks"] = True
    if len(notes) > MAX_SUGGESTIONS:
        report["edge_checks_limited"] = True
    if notes:
        notes.sort(key=lambda item: (item["line"], item["column"], item["rule"]))
        report.setdefault("advice", []).extend(notes[:MAX_SUGGESTIONS])
