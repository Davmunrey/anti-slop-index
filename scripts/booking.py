# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Build the seat reservation demo with the same static checker as the CLI."""
from scorer import business, business_python

_CONDITIONS = ("sold", "held", "sold and held", "sold or held")
# State the policy independently of the four candidate conditions.
_CASES = ((False, False, 201), (False, True, 409), (True, False, 409), (True, True, 409))


def _case(source, sold, held, expected):
    example = {"file": "booking.py", "function": "reserve", "args": [sold, held], "expected": expected}
    actual, line, column = business_python.predict(source, example["function"], example["args"])
    report = {"status": "passed", "findings": []}
    outcomes = business.apply(report, source.encode("utf-8"), [(1, example)])
    hits = [(f["case"], f["rule"], f["line"], f["column"]) for f in report["findings"]]
    matches = actual == expected
    if (report.get("examples_checked") != 1 or report["status"] != ("passed" if matches else "findings")
            or outcomes != {1: "match" if matches else "mismatch"}
            or hits != ([] if matches else [(1, "LOGIC001", line, column)])):
        raise ValueError("The booking prediction and the business review disagree.")
    return {"sold": sold, "held": held, "expected": expected, "actual": actual, "line": line,
            "rule": report["findings"][0]["rule"] if hits else None}


def payload():
    """Compute every variant at build time. The browser only selects recorded results."""
    variants = []
    for condition in _CONDITIONS:
        source = f"def reserve(sold, held):\n    if {condition}:\n        return 409\n    return 201\n"
        cases = [_case(source, *case) for case in _CASES]
        variants.append({"condition": condition, "source": source, "cases": cases})
    return {"variants": variants}
