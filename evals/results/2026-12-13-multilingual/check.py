# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Measure a small return-type regression set. Never execute the snippets."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scorer.verify import review_bytes  # noqa: E402

# A pair differs by the two quotes around 99. The given line must get TYPE001.
DIRECT = {
    "py": (2, 'def cost() -> int:\n    return "99"\n'),
    "go": (2, 'package checkout\nfunc Cost() int { return "99" }\n'),
    "c": (1, 'double cost(void) { return "99"; }\n'),
    "cpp": (1, 'double cost() { return "99"; }\n'),
    "ts": (1, 'export function cost(): number { return "99"; }\n'),
    "java": (2, 'class Order {\n  int cost() { return "99"; }\n}\n'),
    "cs": (2, 'class Order {\n  int Cost() { return "99"; }\n}\n'),
    "rs": (1, 'pub fn cost() -> i32 { return "99"; }\n'),
}

# An intermediate binding makes the return expression itself a name.
INDIRECT = {
    "py": (3, 'def cost() -> int:\n    value = "99"\n    return value\n'),
    "go": (4, 'package checkout\nfunc Cost() int {\n    value := "99"\n    return value\n}\n'),
    "cpp": (3, 'double cost() {\n    auto value = "99";\n    return value;\n}\n'),
    "ts": (3, 'export function cost(): number {\n  const value = "99";\n  return value;\n}\n'),
}

# Explore a separate limit. The declared function calls a helper instead.
HELPER = {
    "py": (5, 'def label():\n    return "99"\n\n\ndef cost() -> int:\n    return label()\n'),
    "cpp": (2, 'auto label() { return "99"; }\ndouble cost() { return label(); }\n'),
    "ts": (2, 'function label() { return "99"; }\nexport function cost(): number { return label(); }\n'),
}

CLEAN = {
    "py": 'def cost() -> int:\n    def label() -> str:\n        return "99"\n    return int(label())\n',
    "go": 'package checkout\nfunc Cost() int {\n  label := func() string { return "99" }\n  return len(label())\n}\n',
    "c": 'const char *cost(void) { return "99"; }\n',
    "cpp": 'double cost() { auto label = []() { return "99"; }; return label()[0] - \'0\'; }\n',
    "ts": 'export function cost(): number | string { return "99"; }\n',
    "java": 'class Order { int cost() { /* return "99"; */ return 99; } }\n',
    "cs": 'class Order { string Cost() { return "99"; } }\n',
    "rs": 'pub fn cost() -> i32 { let label = || { return "99"; }; return label().len() as i32; }\n',
}


def inspect(ext, source, baseline):
    report = review_bytes("checkout." + ext, source.encode())
    if report["status"] == "incomplete":
        raise SystemExit(f"{ext} incomplete. Check your linter installation.")
    if not baseline and not any("literal returns" in check for check in report.get("checks", [])):
        raise SystemExit(f"Missing literal return check for {ext}. Check the parser installation.")
    return [(issue["rule"], issue["line"]) for issue in report["findings"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true", help="Expect the v0.11.0 result.")
    args = parser.parse_args()
    failures = []
    matches = {"direct": 0, "indirect": 0, "helper": 0}
    false_alarms = 0
    for group, pairs in (("direct", DIRECT), ("indirect", INDIRECT), ("helper", HELPER)):
        for ext, (line, source) in pairs.items():
            issues = inspect(ext, source, args.baseline)
            fixed = inspect(ext, source.replace('"99"', '99'), args.baseline)
            hit = issues == [("TYPE001", line)]
            matches[group] += hit
            false_alarms += bool(fixed)
            print(f"{group} {ext}  original {issues}  corrected {fixed}")
            if fixed or (issues and not hit) or (args.baseline and hit):
                failures.append(f"{group} {ext} unexpected findings")
            elif group != "helper" and not args.baseline and not hit:
                failures.append(f"{ext} missed {group} mismatch")
    for ext, source in CLEAN.items():
        issues = inspect(ext, source, args.baseline)
        false_alarms += bool(issues)
        if issues:
            failures.append(f"{ext} clean control flagged {issues}")
    total = len(DIRECT) + len(INDIRECT) + len(HELPER) + len(CLEAN)
    print(f"Direct {matches['direct']}/{len(DIRECT)}, indirect {matches['indirect']}/{len(INDIRECT)}, "
          f"helper {matches['helper']}/{len(HELPER)}, clean cases flagged {false_alarms}/{total}.")
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
