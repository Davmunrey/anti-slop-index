#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare paired test results from a local JSON file. See evals/OUTCOMES.md."""
import argparse
import json
from pathlib import Path
import re
import sys


ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
ARMS = ("baseline", "candidate")
METRICS = ("tokens", "tool_calls")
CHANGES = ("regressions", "fixes", "remaining_failures")


def unique_keys(pairs):
    # Reject duplicate keys before the JSON decoder silently discards a result.
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def validate(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a nonempty array of paired runs")
    seen = set()
    names = {}
    for number, row in enumerate(rows, 1):
        where = f"row {number}"
        if not isinstance(row, dict) or set(row) != {"case", "run", *ARMS}:
            raise ValueError(f"{where} needs exactly case, run, baseline and candidate")
        case, run = row["case"], row["run"]
        if not isinstance(case, str) or not ID.fullmatch(case):
            raise ValueError(f"{where} has an invalid case ID")
        if type(run) is not int or run < 1:
            raise ValueError(f"{where} needs a positive integer run")
        if (case, run) in seen:
            raise ValueError(f"{where} repeats an earlier case and run")
        seen.add((case, run))
        for arm in ARMS:
            result = row[arm]
            where = f"row {number} {arm}"
            if not isinstance(result, dict) or set(result) - {"checks", *METRICS}:
                raise ValueError(f"{where} allows only checks, tokens and tool_calls")
            checks = result.get("checks")
            if not isinstance(checks, dict) or not checks:
                raise ValueError(f"{where} needs a nonempty checks object")
            if any(not ID.fullmatch(key) or type(value) is not bool for key, value in checks.items()):
                raise ValueError(f"{where} needs valid check IDs with boolean results")
            if names.setdefault(case, set(checks)) != set(checks):
                raise ValueError(f"{where} has different checks for the same case")
            for key in METRICS:
                if key in result and (type(result[key]) is not int or result[key] < 0):
                    raise ValueError(f"{where} needs a nonnegative integer for {key}")


def usage(rows, key):
    # Each metric must cover the entire arm. A partial sum would understate usage.
    totals = {}
    for arm in ARMS:
        totals[arm] = (sum(row[arm][key] for row in rows)
                       if all(key in row[arm] for row in rows) else None)
    a, b = totals["baseline"], totals["candidate"]
    totals["delta"] = None if a is None or b is None else b - a
    return totals


def compare(rows):
    validate(rows)
    groups = {}
    for row in sorted(rows, key=lambda r: (r["case"], r["run"])):
        for check, before in row["baseline"]["checks"].items():
            after = row["candidate"]["checks"][check]
            item = groups.setdefault((row["case"], check), {
                "case": row["case"], "check": check, "runs": 0,
                "regressions": [], "fixes": [], "remaining_failures": [],
            })
            item["runs"] += 1
            if before and not after:
                item["regressions"].append(row["run"])
            elif not before and after:
                item["fixes"].append(row["run"])
            elif not before and not after:
                item["remaining_failures"].append(row["run"])

    checks = [groups[key] for key in sorted(groups)]
    totals = {key: sum(len(item[key]) for item in checks) for key in CHANGES}
    totals["cases"] = len({row["case"] for row in rows})
    totals["runs"] = len(rows)
    totals["checks"] = sum(item["runs"] for item in checks)
    totals["baseline_passes"] = totals["checks"] - totals["remaining_failures"] - totals["fixes"]
    totals["candidate_passes"] = totals["checks"] - totals["remaining_failures"] - totals["regressions"]
    return {"totals": totals, "checks": checks, "usage": {key: usage(rows, key) for key in METRICS}}


def markdown(report):
    t = report["totals"]
    lines = [
        "## Paired test outcomes", "",
        f'Cases **{t["cases"]}** / Paired runs **{t["runs"]}** / '
        f'Checks passed **{t["baseline_passes"]}/{t["checks"]}** baseline, '
        f'**{t["candidate_passes"]}/{t["checks"]}** candidate', "",
        "| Case | Check | Times tested | New failures | Fixes | Failed both |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for item in sorted(report["checks"], key=lambda x: -len(x["regressions"])):
        new, fixed, both = (len(item[key]) for key in CHANGES)
        if new or fixed or both:
            lines.append(f'| `{item["case"]}` | `{item["check"]}` | {item["runs"]} | '
                         f'{new} | {fixed} | {both} |')
    lines.extend([
        f'| **All checks** | | {t["checks"]} | {t["regressions"]} | '
        f'{t["fixes"]} | {t["remaining_failures"]} |', "",
        "Checks that passed every time on both sides appear only in the totals.", "",
        "| Usage | Baseline | Candidate | Change |", "|---|---:|---:|---:|",
    ])
    for key in METRICS:
        values = report["usage"][key]
        cells = ["unavailable" if values[k] is None else str(values[k]) for k in (*ARMS, "delta")]
        lines.append(f'| {key.replace("_", " ").capitalize()} | ' + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("file", type=Path, metavar="FILE")
    parser.add_argument("--json", action="store_true", help="include run numbers for each outcome")
    parser.add_argument("--fail-on-regression", action="store_true",
                        help="exit 1 if any passing check failed in its paired candidate run")
    args = parser.parse_args(argv)
    try:
        rows = json.loads(args.file.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
        report = compare(rows)
        output = json.dumps(report, indent=2) if args.json else markdown(report)
    except (OSError, UnicodeError):
        parser.error("cannot read the input as a UTF-8 file")
    except (json.JSONDecodeError, RecursionError):
        parser.error("invalid JSON or excessive nesting")
    except ValueError as error:
        parser.error(str(error))
    print(output)
    return 1 if args.fail_on_regression and report["totals"]["regressions"] else 0


if __name__ == "__main__":
    sys.exit(main())
