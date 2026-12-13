# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Replay three small product trials offline. All example code stays data."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scorer import behavior_trace, business, console_reports, web  # noqa: E402

# Prices are integers in cents. These are the requirements for both implementations.
ORDERS = [(4, True, 0), (5, True, 0), (6, True, 900), (19, True, 900),
          (20, True, 900), (21, True, 1900), (21, False, 0)]
PRICES = {
    "regression": "active ? seats < 5 ? 0 : seats < 20 ? 900 : 1900 : 0",
    "control": "active ? seats > 20 ? 1900 : seats > 5 ? 900 : 0 : 0",
}
TEST = b"""from plans import paid

def test_plan():
    assert not paid(5, True)
    assert paid(6, True)
    assert paid(20, True) is True
    assert False == paid(21, False)
"""


def prices():
    for path, params in (("plans.js", "(seats, active)"), ("plans.ts", "(seats: number, active: boolean)")):
        cases = [dict(file=path, function="fee", args=[n, active], expected=cents)
                 for n, active, cents in ORDERS]
        grouped = business.parse(json.dumps(dict(version=1, cases=cases)).encode())
        for label, expression in PRICES.items():
            source = f"export const fee = {params} => {expression};".encode()
            report = dict(file=path, status="passed", findings=[])
            business.apply(report, source, grouped[path])
            issues = [(f["rule"], f["case"]) for f in report["findings"]]
            expected = [("LOGIC001", 2), ("LOGIC001", 5)] if label == "regression" else []
            count = report.get("examples_checked", 0)
            print(path, label, f"{count}/{len(cases)} checked", issues)
            yield count == len(cases) and issues == expected


def predicates():
    before = {"plans.py": b"def paid(n, active): return active and n > 5"}
    for label, condition in (("regression", "n >= 5"), ("control", "5 < n")):
        after = {"plans.py": f"def paid(n, active): return active and {condition}".encode()}
        report = dict(file="plans.py", status="passed", findings=[])
        count = behavior_trace.check_regressions([report], {"test_plans.py": TEST}, before, after)
        issues = [(f["rule"], f["test"]["line"]) for f in report["findings"]]
        print("plans.py", label, f"{count}/4 compared", issues)
        yield count == 4 and issues == ([("LOGIC002", 4)] if label == "regression" else [])


def handoff():
    pair = json.loads((ROOT / "examples/console/shipping.json").read_text(encoding="utf-8"))
    uploaded = console_reports.for_upload(pair)
    summary = console_reports.summarize(uploaded)
    left, right = summary["sides"]
    issue, = left["files"][0]["findings"]
    print("Shipping reference after upload", issue.get("case_origin"), issue.get("case"))
    return (summary == console_reports.summarize(pair) and not right["files"][0]["findings"]
            and issue == dict(rule="LOGIC001", line=5, case=3, case_origin="Base"))


def replay():
    with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
        code = web.code_main(["cases", "--check", "--json"])
    if code:
        print("Catalog replay unavailable or failed, exit", code)
        return False
    result = json.loads(out.getvalue())
    print("Catalog", result["matched"], "of", result["count"], "pairs matched")
    # Keep these original pairs covered when the offline catalog grows.
    names = "discount last-day minutes threshold stock packaging seats grace-period budget shipping batch race"
    required = {name + "-example" for name in names.split()}
    matched = {case["id"] for case in result["cases"] if case["check"]["status"] == "matched"}
    return (result["scope"] == "business-contracts" and required <= matched
            and result["matched"] == result["count"] == len(matched))


if __name__ == "__main__":
    # Run every trial even when comparing against a version missing an earlier feature.
    results = [*prices(), *predicates(), handoff(), replay()]
    raise SystemExit(0 if all(results) else 1)
