# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest Python boundary tests from the syntax tree already used for calls."""
from heapq import nsmallest
from itertools import islice

from .verify_denominators import inspect_denominators
from .verify_dtype import inspect_dtype
from .verify_first_item import inspect_first_item
from .verify_precision import inspect_precision
from .verify_progress import inspect_progress
from . import verify_recursion

MAX_SUGGESTIONS = 10
CHECKS = (
    (inspect_dtype, "PY-DTYPE001", "estimator-input-dtype",
     "Training requests floating-point input. This validation can leave integer input unchanged.",
     "Compare results for the same values as integers and floats. Check for truncated scores."),
    (inspect_progress, "PY-PROGRESS001", "loop-progress",
     "A loop update can leave the exit condition unchanged.",
     "Test small inputs and verify that each iteration makes progress toward the exit."),
    (inspect_precision, "PY-PRECISION001", "integer-division-precision",
     "Binary floating point can change an integer decision.",
     "Test a large integer and a rounding boundary. Compare with exact arithmetic."),
    (inspect_denominators, "PY-ZERO001", "zero-denominator",
     "The divisor may be zero.",
     "Test an empty batch or zero total. Decide what to return before dividing."),
    (inspect_first_item, "PY-INDEX001", "empty-sequence",
     "The sequence may be empty.",
     "Test an empty input. Check the sequence after filtering and before indexing it."),
)


def _locations(tree, preferred):
    for node, values in verify_recursion.inspect_recursion(tree):
        yield (node.lineno, node.col_offset, "RECURSE001", "recursive-fixed-point",
               verify_recursion.PROBLEM, verify_recursion.suggestion(values))
    for inspect, rule, name, problem, fix in CHECKS:
        matches = inspect(tree)
        if not preferred:
            matches = islice(matches, MAX_SUGGESTIONS + 1)
        for node in matches:
            yield node.lineno, node.col_offset, rule, name, problem, fix


def suggest(tree, lines, report, select_added=None):
    """Prefer changed sites before truncation. Never retain the source in a suggestion."""
    try:
        preferred = (select_added(range(1, len(lines) + 1)) if select_added else None) or ()

        def priority(site):
            return (site[0] not in preferred, *site[:3])

        # One extra location signals truncation. Keep only the best candidates
        # while scanning the bounded tree, even if the only change comes last.
        selected = nsmallest(MAX_SUGGESTIONS + 1, _locations(tree, preferred), key=priority)
        notes = []
        for number, offset, rule, name, problem, fix in sorted(selected[:MAX_SUGGESTIONS]):
            column = len(lines[number - 1].encode("utf-8")[:offset].decode("utf-8")) + 1
            notes.append(dict(rule=rule, name=name, line=number, column=column,
                              problem=problem, fix=fix, reference=None))
    except (RecursionError, OverflowError, ValueError):
        report["edge_checks_limited"] = True
        return
    report["edge_checks"] = True
    if len(selected) > MAX_SUGGESTIONS:
        report["edge_checks_limited"] = True
    if notes:
        report.setdefault("advice", []).extend(notes)
