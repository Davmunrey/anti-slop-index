# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Score JS and TS suggestions by cause and location. Treat all samples as text."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from scorer import verify

DIGESTS = {"cases.json": "85ae48e177609babac5fc5edc19c96a0a48de5a2b8bdd324161cd063a7ea3b92",
           "reserved.json": "9ea6a36842abf495a80df3a1e2f196740180c6072bfd1b2194f9387e7dbddef9"}
RULES = {"lookup": "JS-LOOKUP001", "callback": "JS-CALLBACK001", "async": "JS-ASYNC001"}


def review(ext, source):
    calls = verify.ReviewInputs()
    report = verify.check_input("example." + ext, source.encode(), calls)
    calls.finish([report])
    if (report["status"] == "incomplete" or report.get("calls_limited")
            or any(item["rule"] == "invalid-syntax" for item in report["findings"])):
        raise ValueError("Incomplete review")
    return {(r["rule"], r["line"]) for r in report.get("advice", ()) if r["rule"].startswith("JS-")}


def run(filename):
    data = (HERE / filename).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != DIGESTS[filename]:
        raise ValueError("Unexpected examples or labels")
    if not verify.inspect_types("sample.ts", "function sample() { return 1 }"):
        raise ValueError("Install ast-grep-py and set ANTI_SLOP_AST=1.")
    groups = {k: {"hits": [], "misses": [], "fixes": [], "controls": [], "other": [], "valid": 0}
              for k in RULES}
    for case in json.loads(data):
        name, group, ext = case["id"], case["group"], case["ext"]
        out = groups[group]
        original = review(ext, case["original"])
        if case["fix"] is None:
            out["valid"] += 1
            if original:
                out["controls"].append(name)
            continue
        corrected = review(ext, case["fix"])
        if corrected:
            out["fixes"].append(name)
        target = {(RULES[group], n) for n in case["lines"]}
        if original - target:
            out["other"].append(name)
        out["hits" if original & target and not corrected else "misses"].append(name)
    return groups


if __name__ == "__main__":
    print(json.dumps({name: run(name) for name in DIGESTS}, sort_keys=True))
