# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Ask which rules recur and how the team handled revisions with those findings."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from scorer import console_reports
from scripts import review_memory as memory

_LIMIT = 10
_OUTCOMES = ("accepted", "preferred", "alternative", "changes", "dismissed", "mixed")
_CAUTION = "Decisions concern entire revisions. Reproduce each finding before deciding."


def _gap(row, sides):
    report = row["report"]
    return (report["limited"] or report["status"] in ("limited", "incomplete")
            or any(side["limited"] or side["status"] in ("limited", "incomplete")
                   or side.get("unscanned") for side in sides))


def _summary(rule, heads):
    """Each distinct head contributes one vote, even across single and paired reports."""
    counts = dict.fromkeys(_OUTCOMES, 0)
    # For a mixed head keep the different decisions together. A citation for a
    # newer, unrelated acceptance would obscure why this head counted as mixed.
    latest = {}
    for head, decisions in heads.items():
        outcome = next(iter(decisions)) if len(decisions) == 1 else "mixed"
        counts[outcome] += 1
        candidate = (max(decisions.values()), head)
        if outcome not in latest or candidate > latest[outcome]:
            latest[outcome] = candidate
    evidence = [dict(decision=decision, review=key, head=head[:12])
                for _, head in sorted(latest.values(), reverse=True)
                for decision, (_, key) in sorted(heads[head].items())]
    if len(heads) - counts["mixed"] < 2:
        note = "Insufficient history for a pattern."
    elif counts["mixed"] or sum(value > 0 for value in counts.values()) > 1:
        note = "Decisions vary. Compare the cited reviews."
    elif counts["changes"]:
        note = "The team requested changes each time. Check this rule early."
    else:
        note = "The same outcome recurred. Verify the reason in the original reviews."
    return dict(rule=rule, revisions=len(heads), outcomes=counts, evidence=evidence,
                guidance=note + " " + memory._reminder(rule))


def answer(data, repo, *, rule=None, review=None):
    """Look up one rule or apply earlier decisions to findings in one imported review."""
    repo, start, stop, pages, records = memory.history(data, repo)
    question = "Which rules recur on distinct revisions with team decisions?"
    selected = None
    excluded_heads = set()
    before = None
    partial = False
    if review is not None:
        memory._require(rule is None)
        target = memory._count(review, 1)
        matches = [record for record in records if record[0]["id"] == target]
        memory._require(matches)
        row, sides, rules = matches[0]
        question = f"What did we decide before review {target} on other revisions with these rules?"
        selected = set().union(*rules)
        excluded_heads = {side["head"] for side in sides}
        before = row["created"]
        partial = _gap(row, sides)
    elif rule is not None:
        console_reports._finding(dict(rule=rule, line=1))
        question = f"How did we handle revisions with {rule}?"
        selected = {rule}

    skipped = Counter(pages=pages)
    by_rule = defaultdict(lambda: defaultdict(dict))
    for row, sides, rules in records:
        decision = row["decision"]
        if decision == "open":
            skipped["open"] += 1
            continue
        decided = memory._count(row["decided"], row["created"])
        if before is not None and decided >= before:
            skipped["not_earlier"] += 1
            continue
        if _gap(row, sides):
            skipped["incomplete"] += 1
            continue
        if len(sides) == 2 and decision not in ("prefer_a", "prefer_b"):
            skipped["ambiguous"] += 1
            continue
        for index, side in enumerate(sides):
            head = side["head"]
            if head in excluded_heads:
                continue
            outcome = decision
            if len(sides) == 2:
                outcome = "preferred" if index == int(decision == "prefer_b") else "alternative"
            for name in rules[index]:
                if selected is None or name in selected:
                    seen = by_rule[name][head]
                    seen[outcome] = max((decided, row["id"]), seen.get(outcome, (-1, 0)))
    if selected is None:
        selected = {name for name, heads in by_rule.items() if len(heads) > 1}
    ranked = sorted(selected, key=lambda name: (-len(by_rule[name]), name))
    return dict(question=question, repo=repo, firstDayUTC=start, lastDayUTC=stop - memory.DAY,
                partial=partial, excluded=dict(skipped), rule_count=len(ranked),
                results=[_summary(name, by_rule[name]) for name in ranked[:_LIMIT]], caution=_CAUTION)


def render(result):
    lines = [result["question"], f"Repository {result['repo']} · Showing {len(result['results'])} "
             f"of {result['rule_count']} rules."]
    if result["partial"]:
        lines.append("The selected review has coverage gaps. Only observed rules appear.")
    if not result["results"]:
        lines.append("No rules matched this question in the selected history.")
    for item in result["results"]:
        unit = "revision" if item["revisions"] == 1 else "revisions"
        lines.append(f"\n{item['rule']} on {item['revisions']} distinct {unit}")
        if item["revisions"]:
            lines.append(" · ".join(f"{name} {n}" for name, n in item["outcomes"].items() if n))
        lines.append(item["guidance"])
        for cite in item["evidence"]:
            lines.append(f"- {cite['decision']} · review {cite['review']} · {cite['head']}")
    lines.append("\nExcluded reports by reason")
    lines.append(" · ".join(f"{key} {count}" for key, count in sorted(result["excluded"].items())))
    return "\n".join([*lines, result["caution"]])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path, help="Local Analytics JSON from one team")
    parser.add_argument("--repo", required=True, help="Exact repository label")
    query = parser.add_mutually_exclusive_group()
    query.add_argument("--rule", help="Look up one rule ID")
    query.add_argument("--review", type=int, help="Find earlier decisions for a console review ID")
    parser.add_argument("--json", action="store_true", help="Print structured evidence")
    args = parser.parse_args(argv)
    try:
        result = answer(memory._load(args.export), args.repo, rule=args.rule, review=args.review)
    except (AttributeError, KeyError, TypeError, ValueError, OSError, RecursionError, OverflowError):
        print("Check the local Analytics export, repository, rule or review ID.", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2) if args.json else render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
