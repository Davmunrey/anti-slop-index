# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check static predictions against Node and a separate CRM export policy."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scorer import business  # noqa: E402


def review(source, path, batch, expected, violations):
    cases = [dict(file=path, function="canExport", args=args, expected=expected[i])
             for i, args in enumerate(batch)]
    contract = business.parse(json.dumps(dict(version=1, cases=cases)).encode())[path]
    report = {"status": "passed", "findings": []}
    results = business.apply(report, source.encode(), contract)
    if (report.get("examples_checked") != len(batch)
            or report["status"] != ("findings" if violations else "passed")
            or results != {i: "mismatch" if i in violations else "match" for i in range(1, len(batch) + 1)}
            or [(row["case"], row["rule"]) for row in report["findings"]] != [(i, "LOGIC001") for i in violations]):
        raise ValueError(f"{path} differs from Node or the CRM policy. Expected violations {violations}.")


def compare(data):
    inputs = data["inputs"]
    policy = [pro or rows <= cap for rows, pro, cap in inputs]
    violations = 0
    predictions = 0
    for func in data["functions"]:
        actual = func["answers"]
        if len(actual) != len(inputs) or any(type(answer) is not bool for answer in actual):
            raise ValueError("Missing or non-Boolean answer from Node.")
        broken = func["name"] in ("offByOne", "brokenGuard", "strictGuard")
        for language in ("js", "ts"):
            path = f'{func["name"]}.{language}'
            source = func[language]
            for offset in range(0, len(inputs), 64):
                block = slice(offset, offset + 64)
                errors = [i for i, (rows, pro, cap) in enumerate(inputs[block], 1)
                          if broken and not pro and rows == cap]
                # Check the precise result even if the implementation violates the policy.
                review(source, path, inputs[block], actual[block], [])
                review(source, path, inputs[block], policy[block], errors)
                predictions += len(inputs[block])
                violations += len(errors)
    return dict(python=sys.version.split()[0], predictions=predictions, findings=violations)


if __name__ == "__main__":
    print(json.dumps(compare(json.load(sys.stdin))))
