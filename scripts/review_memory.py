# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Print local review context for one project from the console's Analytics export."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import stat
import sys

from scorer import business, console_reports, console_store, pr_tree, web

DAY = 86400
CHOICES = {"accepted": "Accepted", "prefer_a": "Preferred A", "prefer_b": "Preferred B"}


def _require(ok):
    if not ok:
        raise ValueError


def _unique(items):
    values = dict(items)
    _require(len(values) == len(items))
    return values


def _load(path):
    # The console stores up to 8 MiB of summaries. Allow room for pretty printing.
    limit = 32 * 1024 * 1024
    info = path.lstat()
    _require(stat.S_ISREG(info.st_mode) and info.st_size <= limit)
    with web.existing_file(path, info, "rb") as source:
        data = source.read(limit + 1)
    _require(len(data) <= limit)
    return json.loads(data.decode("utf-8"), object_pairs_hook=_unique)


def _count(value, minimum=0):
    _require(type(value) is int and minimum <= value <= 2**63 - 1)
    return value


def _usd(value):
    _require(type(value) in (float, int) and 0 <= value <= 10**12)
    return value


def _cost(receipt, start, stop):
    """Use a Trazum v1 receipt. No model prices or project identifiers are inferred."""
    if receipt is None:
        return "Estimate unavailable. No Trazum receipt supplied."
    _require(_count(receipt["schemaVersion"]) == 1 and receipt["counting"] == "counted")
    lines, gaps, total, span = (receipt[k] for k in ("lines", "gaps", "total", "span"))
    _require(isinstance(lines, list) and isinstance(gaps, list))
    calls = tokens_in = tokens_out = 0
    for line in lines:
        _require(line["label"] == "anti-slop-advise")
        calls += _count(line["calls"], 1)
        tokens_in += _count(line["inputTokens"])
        tokens_out += _count(line["outputTokens"])
    amount = _usd(total["usd"])
    _require(calls == _count(total["calls"]) and math.isclose(amount, sum(_usd(line["usd"]) for line in lines)))
    missing = sum(_count(gap["calls"], 1) for gap in gaps if gap["kind"] == "unpriced")
    _require(start * 1000 <= _count(span["fromMs"]) <= _count(span["toMs"]) < stop * 1000)
    _require(calls + missing == _count(span["calls"], 1))
    if not calls:
        return f"Estimate unavailable. Unpriced calls: {missing}."
    result = (f"Trazum estimate for priced calls only: USD {amount:.10g}. "
              f"Priced calls: {calls}. Unpriced calls: {missing}. "
              f"Priced input tokens: {tokens_in}. Priced output tokens: {tokens_out}.")
    if gaps:
        result += " Check the receipt for gaps and pricing assumptions."
    return result + " The supplied log cannot identify a repository, PR or invoice amount."


def _rules(side):
    _require(pr_tree._oid(side["head"]) and type(side["limited"]) is bool and isinstance(side["files"], list))
    _require(side["status"] in ("passed", "unchanged", "incomplete", "limited", "findings"))
    rules = {console_reports._finding(issue)["rule"] for file in side["files"] for issue in file["findings"]}
    if "base_examples" in side:
        console_reports._base_examples(side, side)
    return rules


def _reminder(rule):
    if rule == "LOGIC001":
        return "Replay the base examples and test both sides of each boundary."
    if rule == "LOGIC002":
        return "Compare the original assertion with the changed calculation."
    if rule.startswith(("PY-CALL", "TS-CALL")):
        return "Check unchanged callers against the new signature."
    return "Reproduce the finding on the current revision."


def _choice(row, sides, rules):
    decision = row["decision"]
    if decision == "accepted" and len(sides) != 1:
        return None
    index = int(decision == "prefer_b")
    chosen = sides[index]
    report = row["report"]
    line = (f"- {CHOICES[decision]} `{chosen['head'][:12]}` against base `{report['base'][:12]}`"
            f" (review {row['id']}).")
    if chosen["limited"] or chosen["status"] in ("limited", "incomplete"):
        line += " Coverage gap on the chosen revision."
    elif report["limited"] or report["status"] == "incomplete":
        line += " Coverage gap in the comparison."
    if rules[index]:
        line += " Recheck " + ", ".join(f"`{rule}`" for rule in sorted(rules[index])[:5]) + "."
    if len(sides) == 2:
        results = business.paired_results(*[{"context": side} for side in sides])
        differences = [f"Base example {n} (A {a}, B {b})." for n, a, b in results if a != b]
        if differences:
            line += " " + " ".join(differences[:3])
    return line


def history(data, repo):
    """Select one repository, validate saved rule IDs and keep page exclusions explicit."""
    repo, _ = console_store.import_labels(repo, "Review")
    start, last = _count(data["firstDayUTC"]), _count(data["lastDayUTC"])
    _require(start % DAY == last % DAY == 0 and start <= last)
    stop = last + DAY
    reviews = data["reviews"]
    _require(isinstance(reviews, list) and len(reviews) <= console_store.MAX_REVIEWS)
    seen = set()
    records = []
    pages = 0
    for row in reviews:
        if row["repo"] != repo:
            continue
        report = row["report"]
        key = _count(row["id"], 1)
        _require(key not in seen and start <= _count(row["created"]) < stop and "scope" not in report)
        seen.add(key)
        if "page" in report:
            page = report["page"]
            _require(_count(page["number"], 1) <= _count(page["count"], 1))
            if page["count"] > 1:
                pages += 1
                continue
        sides = report["sides"]
        _require(pr_tree._oid(report["base"]) and isinstance(sides, list) and 1 <= len(sides) <= 2)
        _require(type(report["limited"]) is bool)
        if len(sides) == 2 and sides[0]["head"] == sides[1]["head"]:
            _require(sides[0] == sides[1])
            sides = sides[:1]
        rules = [_rules(side) for side in sides]
        decision = row["decision"]
        _require(decision in ("accepted", "changes", "open", "dismissed")
                 or (decision in ("prefer_a", "prefer_b") and len(sides) == 2))
        records.append((row, sides, rules))
    _require(seen)
    return repo, start, stop, pages, records


def render(data, repo, receipt=None):
    repo, start, stop, pages, records = history(data, repo)
    first_date, last_date = (datetime.fromtimestamp(t, timezone.utc).date() for t in (start, stop - DAY))
    heads = defaultdict(set)
    decisions = Counter()
    choices = []
    ambiguous = 0
    for row, sides, rules in records:
        for index, found in enumerate(rules):
            for rule in found:
                heads[rule].add(sides[index]["head"])
        decision = row["decision"]
        if decision in CHOICES:
            choice = _choice(row, sides, rules)
            if choice:
                choices.append((_count(row["decided"]), row["id"], choice))
            else:
                ambiguous += 1
        else:
            decisions[decision] += 1
    counts = sorted((len(ids), rule) for rule, ids in heads.items() if len(ids) > 1)
    repeated = [f"- `{rule}` on {n} distinct revisions. {_reminder(rule)}" for n, rule in reversed(counts[-10:])]
    recent = [item[2] for item in sorted(choices, reverse=True)[:5]]
    return "\n".join([
        f"# Review context for `{repo}`", "",
        (f"Git reports imported {first_date} through {last_date} UTC. "
         f"Reports: {len(records) + pages}. Excluded pages: {pages}. Business replays excluded."),
        (f"Open: {decisions['open']}. Changes requested: {decisions['changes']}. "
         f"Dismissed: {decisions['dismissed']}. Accepted pairs without a choice: {ambiguous}."),
        "", "## Recurring findings across all reviewed sides", "",
        *(repeated or ["No repeated rule on distinct revisions in this selection."]),
        "", f"## Latest team choices ({len(recent)} of {len(choices)})", "",
        *(recent or ["No explicit revision chosen."]), "",
        ("These decisions do not confirm a merge or waive any finding. "
         "Check the cited examples at their original base. Verify the current requirement and run regression tests."),
        "", "## Optional model advice", "", _cost(receipt, start, stop),
    ])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path, help="Analytics JSON from one team")
    parser.add_argument("--repo", required=True, help="Exact repository label in the export")
    parser.add_argument("--trazum", type=Path, help="Optional Trazum bill JSON for this project and period")
    args = parser.parse_args(argv)
    try:
        data = _load(args.export)
        receipt = _load(args.trazum) if args.trazum else None
        _require(not args.trazum or isinstance(receipt, dict))
        print(render(data, args.repo, receipt))
    except (AttributeError, KeyError, TypeError, ValueError, OSError, RecursionError, OverflowError):
        print("Check the Analytics export, repository label and any Trazum receipt for that UTC period.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
