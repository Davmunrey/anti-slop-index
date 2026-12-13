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

# The helper returns one literal. Report the call site in the declared function.
HELPER = {
    "py": (6, 'def label():\n    return "99"\n\n\ndef cost() -> int:\n    return label()\n'),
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

# Keep these new controls separate so the original denominators stay comparable.
AMBIGUOUS = {
    "py": ('from typing import Callable\n\ndef label():\n    return "99"\n\n'
           'def cost(label: Callable[[], int]) -> int:\n    return label()\n'),
    "ts": ('export function label() { return "99"; }\n'
           'export function cost(label: () => number): number { return label(); }\n'),
    "cpp": ('auto label() { return "99"; }\nnamespace offers {\n'
            '  int label() { return 99; }\n  double cost() { return label(); }\n}\n'),
}

# An extra challenge outside the original set. The call returns another callable.
FACTORY = 'auto selectLabel() { return [] { return "99"; }; }\ndouble cost() { return selectLabel()(); }\n'


def inspect(ext, source, baseline, *, helper=False):
    report = review_bytes("checkout." + ext, source.encode())
    if report["status"] == "incomplete":
        raise SystemExit(f"{ext} incomplete. Check your linter installation.")
    if not baseline and not any("literal returns" in check for check in report.get("checks", [])):
        raise SystemExit(f"Missing literal return check for {ext}. Check the parser installation.")
    if helper and not baseline:
        for issue in report["findings"]:
            location = issue.get("definition", {})
            if location.get("file") != "checkout." + ext or location.get("line") != 1:
                raise SystemExit(f"{ext} expected a link to the helper definition on line 1.")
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
            issues = inspect(ext, source, args.baseline, helper=group == "helper")
            fixed = inspect(ext, source.replace('"99"', '99'), args.baseline)
            hit = issues == [("TYPE001", line)]
            matches[group] += hit
            false_alarms += bool(fixed)
            print(f"{group} {ext}  original {issues}  corrected {fixed}")
            if fixed or (issues and not hit) or (args.baseline and hit):
                failures.append(f"{group} {ext} unexpected findings")
            elif not args.baseline and not hit:
                failures.append(f"{ext} missed {group} mismatch")
    for ext, source in CLEAN.items():
        issues = inspect(ext, source, args.baseline)
        false_alarms += bool(issues)
        if issues:
            failures.append(f"{ext} clean control flagged {issues}")
    total = len(DIRECT) + len(INDIRECT) + len(HELPER) + len(CLEAN)
    print(f"Original set {sum(matches.values())}/{len(DIRECT) + len(INDIRECT) + len(HELPER)}. "
          f"Direct {matches['direct']}/{len(DIRECT)}, indirect {matches['indirect']}/{len(INDIRECT)}, "
          f"helper {matches['helper']}/{len(HELPER)}, clean cases flagged {false_alarms}/{total}.")
    shadowed = 0
    for ext, source in AMBIGUOUS.items():
        issues = inspect(ext, source, args.baseline)
        if issues:
            shadowed += 1
            failures.append(f"{ext} shadowed helper flagged {issues}")
    probe = inspect("cpp", FACTORY, args.baseline, helper=True)
    fixed = inspect("cpp", FACTORY.replace('"99"', '99'), args.baseline)
    if fixed or probe != ([] if args.baseline else [("TYPE001", 2)]):
        failures.append(f"Unexpected factory findings {probe} or correction findings {fixed}")
    print(f"Separate probes. Shadowed helpers flagged {shadowed}/{len(AMBIGUOUS)}, "
          f"factory {int(bool(probe))}/1, factory correction flagged {int(bool(fixed))}/1.")
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
