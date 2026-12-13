# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Measure just the three Python suggestions on a fixed set of source pairs."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIGEST = "6af2247d7f09264203cfdf2ccf7b22ee0340aaafe6177a8da896ef317e5f0442"
RULES = {"precision": "PY-PRECISION001", "index": "PY-INDEX001", "zero": "PY-ZERO001"}
SIDES = ("before", "after")


def load_pairs(path=HERE / "pairs.json"):
    data = path.read_text(encoding="utf-8")
    if hashlib.sha256(data.encode()).hexdigest() != DIGEST:
        raise ValueError("The control cases changed.")
    return json.loads(data)["pairs"]


def observe(source):
    from scorer.verify_calls import PythonCalls
    from scorer.verify_edges import suggest

    report = {}
    PythonCalls().add("sample.py", source.encode(), on_tree=lambda tree, lines: suggest(tree, lines, report))
    if not report.get("edge_checks") or report.get("edge_checks_limited"):
        return None
    return {(item["rule"], item["line"]) for item in report.get("advice", []) if item["rule"] in RULES.values()}


def measure(pairs, review=observe):
    """Review both sides as plain source before using the labels to grade them."""
    reports = [[review(pair[side]["source"]) for side in SIDES] for pair in pairs]
    groups = {}
    for index, pair in enumerate(pairs):
        results = reports[index]
        cause = pair["cause"]
        totals = groups.setdefault(cause, {"pairs": 0, "before": 0, "after": 0, "other": 0, "incomplete": 0})
        totals["pairs"] += 1
        if None in results:
            totals["incomplete"] += 1
            continue
        for i, side in enumerate(SIDES):
            signals = results[i]
            targets = {(RULES[cause], line) for line in pair[side]["lines"]}
            totals[side] += int(bool(signals & targets))
            totals["other"] += len(signals - targets)
    return groups


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parents[2]))
    scores = measure(load_pairs())
    print(json.dumps(scores, indent=2, sort_keys=True))
    sys.exit(int(any(row["incomplete"] for row in scores.values())))
