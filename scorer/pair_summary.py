# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Render two local reviews as a bounded GitHub Actions step summary."""
import re
from itertools import zip_longest

from . import business, pr_comment

MAX_BYTES = 128 * 1024
_NOTICE = "\n**Summary truncated.** Run slop-code compare with the three commit IDs and --json for omitted rows.\n"
_STATES = {"passed", "unchanged", "limited", "findings", "incomplete"}
_GROUPS = ("shared_different", "shared_same", "left_only", "right_only", "unknown")


def _commit(repo, sha):
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError
    return f"[`{sha[:12]}`]({repo}/commit/{sha})"


def _counts(side):
    if side.get("error"):
        if side["status"] != "incomplete":
            raise ValueError
        return "— | — | —"
    values = [side[key] for key in ("finding_count", "incomplete_count", "unscanned")]
    if any(type(n) is not int or not 0 <= n < 10**12 for n in values):
        raise ValueError
    return " | ".join(map(str, values))


def _findings(number, base, files):
    for _, name, issue in pr_comment._prioritized(files):
        at = pr_comment._location(base, name, issue["line"], issue["column"])
        rule = pr_comment._advice(issue["rule"])
        problem = pr_comment._advice(issue["problem"])
        fix = pr_comment._advice(issue["fix"])
        other = pr_comment.definition_link(base, issue)
        yield f"- **#{number}** · {at} · `{rule}` · {problem}{other} **Fix** {fix}"


def _changes(number, base, files, divergent):
    for item in sorted(files, key=lambda row: row["file"] not in divergent):
        row = pr_comment._change_row(base, item).removeprefix("- ")
        if item["status"] == "incomplete":
            row += " **Incomplete.** " + pr_comment._advice(item["next_step"])
        yield f"- **#{number}** · {row}"


def _details(title, streams):
    """Alternate sides so a long list on one PR cannot bury the other."""
    first = True
    for pair in zip_longest(*streams):
        if first:
            yield f"\n#### {title}\n"
            first = False
        yield from filter(None, pair)


def _rows(report, repository, numbers):
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.{1,2}$)[A-Za-z0-9_.-]{1,100}", repository)
            or any(type(n) is not int or not 1 <= n < 10**12 for n in numbers) or numbers[0] == numbers[1]
            or report["status"] not in _STATES):
        raise ValueError
    repo = f"https://github.com/{repository}"
    links = [f"[PR #{n}]({repo}/pull/{n})" for n in numbers]
    yield f"### {links[0]} vs {links[1]}\n"
    if report["status"] == "incomplete" and report.get("error"):
        yield "**Comparison incomplete.** Check the shared base and both PR revisions."
        return
    sides = [report["left"], report["right"]]
    paths = report["paths"]
    if any(not isinstance(paths[key], list) for key in _GROUPS):
        raise ValueError
    yield f'Shared base · {_commit(repo, report["base"])} · **{report["status"]}**\n'
    yield "| PR | Head | Status | Findings | Incomplete files | Unscanned |"
    yield "| --- | --- | --- | ---: | ---: | ---: |"
    details = []
    for index, side in enumerate(sides):
        if side["base"] != report["base"] or side["status"] not in _STATES:
            raise ValueError
        status = side["status"]
        if side["limited"] and status != "limited":
            status += " · limited"
        yield f'| {links[index]} | {_commit(repo, side["head"])} | {status} | {_counts(side)} |'
        details.append((numbers[index], f'{repo}/blob/{side["head"]}', side["files"]))
    if report["status"] == "incomplete":
        yield "\n**Comparison incomplete.** Counts cover reviewed paths only. Retry missing checks."
    elif report["limited"]:
        yield "\n**Limited review.** Inspect deletions, basic checks and omitted context manually."
    if sides[0]["head"] == sides[1]["head"]:
        yield "\nBoth PRs point to the same commit. Details appear once."
        details.pop()

    for i, side in enumerate(sides):
        number = numbers[i]
        context = side.get("context", {})
        counts = [context.get(k, 0) for k in ("examples", "removed_examples", "assertions", "calls")]
        counts.append(context.get("typescript", {}).get("calls", 0))
        if any(type(n) is not int or not 0 <= n < 10**12 for n in counts):
            raise ValueError
        checked, removed, tests, python, typescript = counts
        if any(counts):
            yield (f"\n**#{number}** · Business examples checked {checked} · Removed inputs {removed} · "
                   f"Assertions compared {tests} · Related Python calls {python} · TypeScript calls {typescript}")
        if context.get("error"):
            yield f'\n**#{number} repository checks incomplete.** ' + pr_comment._advice(context["error"])

    examples = business.paired_results(*sides)
    if examples:
        manifest = f'{repo}/blob/{report["base"]}/{business.MANIFEST}'
        yield f"\n#### Static predictions against the [base examples]({manifest})\n"
        yield f"| Example | #{numbers[0]} | #{numbers[1]} |"
        yield "| ---: | --- | --- |"
        for number, left, right in examples:
            yield f"| {number} | {left} | {right} |"
        yield "\nCheck mismatches against the original requirement. Run tests for unknown or unchecked cases."
    changed = paths["shared_different"]
    yield f"\n**Shared paths with different results · {len(changed)}**"
    for name in changed[:5]:
        yield f"- `{pr_comment._filename(name)}`"
    if len(changed) > 5:
        yield f"- {len(changed) - 5} more shared paths differ."
    yield (f'\nOnly #{numbers[0]} · {len(paths["left_only"])} · Only #{numbers[1]} · {len(paths["right_only"])}'
           f' · Same result · {len(paths["shared_same"])} · Unknown · {len(paths["unknown"])}')
    different = set(changed)
    yield from _details("Findings", [_findings(*side) for side in details])
    yield from _details("What changed", [_changes(*side, different) for side in details])


def render(report, repository, left_number, right_number) -> str:
    """Keep complete Markdown rows and never display raw source or Git errors."""
    rows = []
    remaining = MAX_BYTES - len(_NOTICE.encode())
    try:
        for row in _rows(report, repository, (left_number, right_number)):
            remaining -= len(row.encode()) + 1
            if remaining < 0:
                rows.append(_NOTICE)
                break
            rows.append(row + "\n")
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        raise ValueError("Invalid comparison report, repository or PR numbers.") from None
    return "".join(rows)
