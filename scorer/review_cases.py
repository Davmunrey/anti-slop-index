# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Explore offline examples or check bundled business contracts without running sample code."""
import argparse
import json
import sys

from . import business, case_replay

# Wheels do not include evals/. tests/test_review_cases.py checks these small
# literals against the original fixtures without importing any eval runner.
_LANGUAGES = {"py": "python", "js": "javascript", "ts": "typescript", "go": "go", "c": "c",
              "cpp": "c++", "cs": "c#", "java": "java", "rs": "rust"}
_LINT = (
    ("undefined-name", "Python name", "sample.py", "F821", 2,
     "def subtotal(price, discount):\n    return price - disc\n",
     "def subtotal(price, discount):\n    return price - discount\n"),
    ("shared-list", "Independent lists", "sample.py", "B006", 1,
     "def add(item, bag=[]):\n    bag.append(item)\n    return bag\n",
     "def add(item, bag=None):\n    if bag is None:\n        bag = []\n    bag.append(item)\n    return bag\n"),
    ("quantity", "Runtime quantity check", "sample.py", "S101", 2,
     "def count(n):\n    assert n > 0\n    return n\n",
     "def count(n):\n    if n <= 0:\n        raise ValueError\n    return n\n"),
    ("unused-import", "Remove dead import", "sample.py", "F401", 1,
     "import decimal\n\ndef total(items):\n    return sum(items)\n",
     "def total(items):\n    return sum(items)\n"),
    ("breakpoint", "No breakpoint", "sample.js", "eslint(no-debugger)", 1,
     "export function sum(a, b) { debugger; return a + b; }",
     "export function sum(a, b) { return a + b; }"),
    ("unused-binding", "No unused binding", "sample.ts", "eslint(no-unused-vars)", 1,
     "const spare = 2; export const max = 10;",
     "export const max = 10;"),
    ("ts-syntax", "Valid TS syntax", "sample.ts", "invalid-syntax", 1,
     "export const size: number = ;",
     "export const size: number = 4;"),
)

# Each pair also has an independently stated input and expected output.
_BUSINESS = (
    ("discount", "Subtract the discount",
     "sample.py", "subtotal", [1000, 150], 850,
     "def subtotal(price, discount):\n    return price + discount\n",
     "def subtotal(price, discount):\n    return price - discount\n"),
    ("last-day", "Include the last day",
     "sample.py", "days", [3], [1, 2, 3],
     "def days(last):\n    return list(range(1, last))\n",
     "def days(last):\n    return list(range(1, last + 1))\n"),
    ("minutes", "Convert minutes to seconds",
     "sample.ts", "seconds", [2], 120,
     "export const seconds = (minutes: number) => minutes / 60;",
     "export const seconds = (minutes: number) => minutes * 60;"),
    ("threshold", "Include the threshold",
     "sample.js", "qualifies", [10, 10], True,
     "export const qualifies = (n, minimum) => n > minimum;",
     "export const qualifies = (n, minimum) => n >= minimum;"),
    ("stock", "Projected stock includes incoming units and excludes reserved units",
     "inventory.py", "projected_stock", [18, 5, 9], 14,
     "def projected_stock(on_hand, incoming, reserved):\n    return on_hand - incoming - reserved\n",
     "def projected_stock(on_hand, incoming, reserved):\n    return on_hand + incoming - reserved\n"),
    ("packaging", "Each carton contributes its own packaging weight",
     "freight.py", "net_weight", [6, 11, 1], 60,
     "def net_weight(cartons, gross_each, packaging_each):\n    return cartons * gross_each - packaging_each\n",
     "def net_weight(cartons, gross_each, packaging_each):\n    return cartons * (gross_each - packaging_each)\n"),
    ("seats", "A booking can fill the last available seat",
     "seating.py", "can_book", [24, 7, 31], True,
     "def can_book(occupied, party, capacity):\n    return occupied + party < capacity\n",
     "def can_book(occupied, party, capacity):\n    return occupied + party <= capacity\n"),
    ("grace-period", "Late fees begin the day after the grace period ends",
     "billing.py", "charge_late_fee", [18, 15, 3], False,
     "def charge_late_fee(today, due_day, grace_days):\n    return today >= due_day + grace_days\n",
     "def charge_late_fee(today, due_day, grace_days):\n    return today > due_day + grace_days\n"),
    ("budget", "A reserved advertising budget cannot be spent twice",
     "campaign.js", "availableBudget", [5000, 1200, 300], 3500,
     "export const availableBudget = (budget, spent, reserved) => budget - (spent - reserved);",
     "export const availableBudget = (budget, spent, reserved) => budget - (spent + reserved);"),
    ("shipping", "Shipping is charged once per order",
     "orders.ts", "orderCost", [4, 300, 125], 1325,
     "export const orderCost = (units: number, price: number, shipping: number) => units * (price + shipping);",
     "export const orderCost = (units: number, price: number, shipping: number) => units * price + shipping;"),
    ("batch", "A full batch must fit in the remaining processing window",
     "scheduler.js", "fitsWindow", [8, 6, 40], False,
     "export const fitsWindow = (items, secondsEach, remaining) => items + secondsEach <= remaining;",
     "export const fitsWindow = (items, secondsEach, remaining) => items * secondsEach <= remaining;"),
    ("race", "A lower race time beats the standing record",
     "timing.ts", "isRecord", [97, 102], True,
     "export const isRecord = (time: number, record: number) => time > record;",
     "export const isRecord = (time: number, record: number) => time < record;"),
)

_RETURNS = (
    ("direct", "py", 2, 'def cost() -> int:\n    return "99"\n'),
    ("direct", "go", 2, 'package checkout\nfunc Cost() int { return "99" }\n'),
    ("direct", "c", 1, 'double cost(void) { return "99"; }\n'),
    ("direct", "cpp", 1, 'double cost() { return "99"; }\n'),
    ("direct", "ts", 1, 'export function cost(): number { return "99"; }\n'),
    ("direct", "java", 2, 'class Order {\n  int cost() { return "99"; }\n}\n'),
    ("direct", "cs", 2, 'class Order {\n  int Cost() { return "99"; }\n}\n'),
    ("direct", "rs", 1, 'pub fn cost() -> i32 { return "99"; }\n'),
    ("indirect", "py", 3, 'def cost() -> int:\n    value = "99"\n    return value\n'),
    ("indirect", "go", 4, 'package checkout\nfunc Cost() int {\n    value := "99"\n    return value\n}\n'),
    ("indirect", "cpp", 3, 'double cost() {\n    auto value = "99";\n    return value;\n}\n'),
    ("indirect", "ts", 3, 'export function cost(): number {\n  const value = "99";\n  return value;\n}\n'),
    ("helper", "py", 6, 'def label():\n    return "99"\n\n\ndef cost() -> int:\n    return label()\n'),
    ("helper", "cpp", 2, 'auto label() { return "99"; }\ndouble cost() { return label(); }\n'),
    ("helper", "ts", 2, 'function label() { return "99"; }\nexport function cost(): number { return label(); }\n'),
    ("factory", "cpp", 2, 'auto selectLabel() { return [] { return "99"; }; }\ndouble cost() { return selectLabel()(); }\n'),
)

_CONTROLS = (
    ("clean", "py", "The outer function converts a nested text result to an integer",
     'def cost() -> int:\n    def label() -> str:\n        return "99"\n    return int(label())\n'),
    ("clean", "go", "The outer function returns the length of a string",
     'package checkout\nfunc Cost() int {\n  label := func() string { return "99" }\n  return len(label())\n}\n'),
    ("clean", "c", "The function returns a string pointer",
     'const char *cost(void) { return "99"; }\n'),
    ("clean", "cpp", "The lambda returns text but the outer function computes a number",
     'double cost() { auto label = []() { return "99"; }; return label()[0] - \'0\'; }\n'),
    ("clean", "ts", "The return type permits strings and numbers",
     'export function cost(): number | string { return "99"; }\n'),
    ("clean", "java", "The string return appears only in a comment",
     'class Order { int cost() { /* return "99"; */ return 99; } }\n'),
    ("clean", "cs", "The declared return type is a string",
     'class Order { string Cost() { return "99"; } }\n'),
    ("clean", "rs", "The outer function returns the string length as an integer",
     'pub fn cost() -> i32 { let label = || { return "99"; }; return label().len() as i32; }\n'),
    ("ambiguous", "py", "A parameter hides the other helper",
     'from typing import Callable\n\ndef label():\n    return "99"\n\ndef cost(label: Callable[[], int]) -> int:\n    return label()\n'),
    ("ambiguous", "ts", "A parameter hides the other helper",
     'export function label() { return "99"; }\nexport function cost(label: () => number): number { return label(); }\n'),
    ("ambiguous", "cpp", "A namespace hides the other helper",
     'auto label() { return "99"; }\nnamespace offers {\n  int label() { return 99; }\n  double cost() { return label(); }\n}\n'),
)

_TITLES = {"direct": "A numeric function returns a string literal",
           "indirect": "A local variable hides a string return",
           "helper": "A helper returns text to a numeric function",
           "factory": "A helper returns a lambda that produces text"}
_ISSUE = "https://github.com/Davmunrey/anti-slop-index/issues/new?template=bug.yml"


def _case(ident, title, filename, source, corrected, suite, rule=None, line=None, example=None, related=None):
    language = _LANGUAGES[filename.rsplit(".", 1)[1]]
    outcome = "detected" if rule else "missed" if corrected else "control"
    runner = f"evals/results/2026-12-13-{suite}/check.py"
    prefix = "ANTI_SLOP_AST=1 " if suite == "multilingual" else ""
    contracts = {"version": 1, "cases": [example]} if rule == "LOGIC001" else None
    options = "--contracts examples.json " if contracts else ""
    return {"id": ident, "title": title, "language": language, "file": filename, "source": source,
            "corrected": corrected, "outcome": outcome, "rule": rule, "line": line, "example": example,
            "contracts": contracts, "related": related, "command": f"{prefix}slop-code verify --json {options}{filename}",
            "runner": runner, "reproduce": f"{prefix}python3 {runner}"}


def _catalog():
    for ident, title, filename, rule, line, source, fixed in _LINT:
        yield _case(ident, title, filename, source, fixed, "code-review", rule, line)
    for ident, title, filename, function, args, expected, source, fixed in _BUSINESS:
        sample = {"file": filename, "function": function, "args": args, "expected": expected}
        pair = (title, filename, source, fixed, "business-examples")
        yield _case(ident, *pair, example=sample, related=ident + "-example")
        yield _case(ident + "-example", *pair, "LOGIC001", 2 if filename.endswith(".py") else 1, sample, ident)
    for kind, ext, line, source in _RETURNS:
        yield _case(f"{kind}-{ext}", _TITLES[kind], "checkout." + ext, source, source.replace('"99"', "99"),
                    "multilingual", "TYPE001", line)
    for kind, ext, title, source in _CONTROLS:
        yield _case(f"{kind}-{ext}", title, "checkout." + ext, source, None, "multilingual")


def _expectation(example):
    inputs = json.dumps(example["args"])[1:-1]
    return f'Expected {example["function"]}({inputs}) to return {json.dumps(example["expected"])}.'


def _detail(case):
    lines = [f'{case["id"]}  {case["language"]}  {case["title"]}']
    if case["rule"]:
        result = f'{case["rule"]} on line {case["line"]} (exit 1). The correction passes (exit 0).'
    elif case["outcome"] == "missed":
        result = "Known miss. Both versions pass (exit 0) when the verifier has no expected result."
    else:
        result = "Clean control. Expect no finding (exit 0)."
    lines.append(result)
    if case["example"]:
        lines.append(_expectation(case["example"]))
        lines.append(f'Compare with slop-code cases --id {case["related"]}')
    lines.extend(["", f'Save as {case["file"]} in an empty directory', case["source"].rstrip()])
    if case["contracts"]:
        lines.extend(["", "Save as examples.json", json.dumps(case["contracts"])])
    lines.extend(["", "Check with", case["command"]])
    if case["corrected"]:
        lines.extend(["", "Replace the source with this correction and repeat the check", case["corrected"].rstrip()])
    lines.extend(["", "Run the full fixture set from a trusted source checkout", case["reproduce"],
                  "Use Ruff 0.17.7 and Oxlint 1.97.0. The multilingual suite also uses ast-grep-py 0.51.4.",
                  "Exit 2 from verify means incomplete. Check your tools before drawing conclusions."])
    return "\n".join(lines)


def _check_pair(case):
    """Compare actual static diagnostics on both versions to the catalog entry."""
    try:
        examples = business.parse(json.dumps(case["contracts"]).encode())[case["file"]]
    except (ValueError, KeyError):
        examples = []
    check = case_replay.check_versions(case["source"], case["corrected"], examples,
                                       rule=case["rule"], line=case["line"])
    # Keep the published --check format stable.
    for key in ("original", "corrected"):
        del check[key]["result"]
    return check


def _observed(report):
    if report["status"] == "incomplete":
        return "incomplete"
    return ", ".join(f'{f["rule"]} on line {f["line"]}' for f in report["findings"]) or "no findings"


def _check_line(case):
    check = case["check"]
    return (f'{case["id"]}  {check["status"]}  Original {_observed(check["original"])}'
            f'  Correction {_observed(check["corrected"])}')


def _draft(case):
    observed = "[Record the exit code and any reported rule and line for each version checked.]"
    if "check" in case:
        observed = f'Business contracts only.\nslop-code cases --check --id {case["id"]}\n{_check_line(case)}'
    return ("Local issue draft. Nothing was sent. Remove private data before sharing.\n"
            f"Bug form {_ISSUE}\n\n"
            f"Reference case\n{_detail(case)}\n\n"
            f"What happened\n{observed}\n"
            "What you expected\n[Explain the intended behavior and the smallest input that proves it.]\n"
            "Environment\n[Anti-Slop revision, Python, OS, linter and parser versions.]")


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # Even unknown options may contain private text or terminal controls.
        raise ValueError


def _query(value):
    if not 1 <= len(value) <= 128 or not value.isprintable() or not value.strip():
        raise ValueError
    return value.strip().casefold()


def _matches(args, case):
    language = _LANGUAGES.get(args.language, args.language)
    return ((not args.id or args.id == case["id"])
            and (not language or language == case["language"])
            and (not args.outcome or args.outcome == case["outcome"])
            and (not args.rule or args.rule == (case["rule"] or "").casefold())
            and (not args.keyword or any(args.keyword in case[key].casefold()
                                         for key in ("id", "title", "source", "file"))))


def _replay(args):
    if len(args.replay) != 1 or args.id or (args.json and args.report):
        raise ValueError
    try:
        _, check = case_replay.replay(args.replay[0])
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    data = case_replay.public_summary(check)
    if args.json:
        print(json.dumps(data))
    else:
        if args.report:
            print(f"Local issue draft. Nothing was sent. Remove private data before sharing.\nBug form {_ISSUE}\n")
            print("What happened\nslop-code cases --replay PAIR.json")
        print(f'Local pair  {data["status"]}  Business contracts only. No linters or sample code ran.')
        print("Original", _observed(data["original"]))
        print("Correction", _observed(data["corrected"]))
        if args.report:
            print("\nWhat you expected\nLOGIC001 on the original and no finding on the correction.")
            print("Provide an invented example. Leave private paths, code and inputs out of the report.")
    return {"matched": 0, "mismatch": 1, "incomplete": 2}[data["status"]]


def _template(args):
    if args.template != 1 or not args.id or args.json or args.report or args.replay:
        raise ValueError
    case = next((c for c in _catalog() if c["id"] == args.id and c["contracts"]), None)
    if not case:
        raise ValueError
    print(json.dumps({"version": 1, "example": case["example"], "original": case["source"],
                      "corrected": case["corrected"]}, indent=2))
    return 0


def main(argv=None):
    parser = _Parser(prog="slop-code cases", description=__doc__, allow_abbrev=False)
    parser.add_argument("--language", type=_query, help="Language or extension, e.g. python, ts or c++.")
    parser.add_argument("--keyword", type=_query, help="Literal text in the ID, title, filename or sample.")
    parser.add_argument("--outcome", type=_query, choices=("detected", "missed", "control"))
    parser.add_argument("--rule", type=_query, help="Exact reported rule, e.g. LOGIC001.")
    parser.add_argument("--id", type=_query, action="append", help="Show the full sample and reproduction steps.")
    parser.add_argument("--check", action="store_true",
                        help="Check both versions of matching LOGIC001 examples in memory. No linters run.")
    parser.add_argument("--template", action="count", help="Print a replay template for one LOGIC001 --id.")
    parser.add_argument("--replay", metavar="PATH", action="append",
                        help="Check one local JSON pair. Use --json for a summary or --report for a draft.")
    parser.add_argument("--report", action="store_true", help="Print a private issue draft for --id or --replay.")
    parser.add_argument("--json", action="store_true", help="Print matching cases or a local replay summary as JSON.")
    try:
        args = parser.parse_args(argv)
        if args.id:
            args.id, = args.id
        if args.template or args.replay:
            if args.check or args.language or args.keyword or args.outcome or args.rule:
                raise ValueError
            return _template(args) if args.template else _replay(args)
        if args.language and args.language not in _LANGUAGES and args.language not in _LANGUAGES.values():
            raise ValueError
        cases = [case for case in _catalog() if _matches(args, case) and (not args.check or case["contracts"])]
        if (args.report and not args.id) or ((args.id or args.check) and not cases):
            raise ValueError
    except SystemExit as exc:
        return exc.code
    except ValueError:
        print("Check filters with slop-code cases --help. Use --check or --template with a LOGIC001 case "
              "such as --id discount-example. Use --replay PATH separately with --json or --report.", file=sys.stderr)
        return 2
    data = {"count": len(cases), "cases": cases}
    code = 0
    if args.check:
        for case in cases:
            case["check"] = _check_pair(case)
        statuses = [case["check"]["status"] for case in cases]
        code = 2 if "incomplete" in statuses else 1 if "mismatch" in statuses else 0
        data.update(scope="business-contracts", status=("matched", "mismatch", "incomplete")[code],
                    matched=statuses.count("matched"))
    if args.report:
        data["report"] = _draft(cases[0])
    if args.json:
        print(json.dumps(data))
    elif args.report:
        print(data["report"])
    elif args.check:
        print(f'{data["matched"]}/{data["count"]} pairs matched. Business contracts only. '
              'No linters or sample code ran.')
        for case in cases:
            print(_check_line(case))
        if args.id:
            print(_expectation(cases[0]["example"]))
            print("Original\n" + cases[0]["source"].rstrip())
            print("Correction\n" + cases[0]["corrected"].rstrip())
    elif args.id:
        print(_detail(cases[0]))
    else:
        print(f"{len(cases)} matching cases from offline fixtures. No checks ran.")
        for row in cases:
            print(f'{row["id"]:22} {row["language"]:10} {row["outcome"]:9} '
                  f'{row["rule"] or "-":23} {row["title"]}')
        print("Use --id ID for reproduction steps. Add --report to draft a bug report.")
        print("Try slop-code cases --check to compare both versions of the business examples.")
    return code
