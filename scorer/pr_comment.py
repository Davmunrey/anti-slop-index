# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Render one GitHub comment from verify.review records, never raw linter output."""
import re
from collections import Counter
from itertools import islice
from urllib.parse import quote

from . import business
from .change_explain import _TEST, hunk_label, is_code, repeats_overview, why

MARKER = "<!-- anti-slop-review:v1 -->"
FINDING_LIMIT = 12
SUGGESTION_LIMIT = 4
CHANGE_LIMIT = 3
# Keep likely credentials and explicit contradictions visible even after many lint rules.
LEAD_RULES = {"SECRET001", "SECRET002", "SECRET003", "S105", "S106", "S107", "LOGIC001", "LOGIC002"}
INCOMPLETE_LIMIT = 4
PATH_LIMIT = 40
IMPACT_LIMIT = 3
COMMENT_BYTES = 55_000
# The diagram draws whole import paths until one of these caps would be passed.
DIAGRAM_NODES, DIAGRAM_EDGES = 15, 20
SUMMARY_NODES, SUMMARY_EDGES = 60, 80
LABEL_LIMIT = 40
# File names come from the pull request. Inside a quoted Mermaid label these characters are plain text.
_UNSAFE = re.compile(r"[^A-Za-z0-9_./-]")
# The shape repeats the class without color: square, rounded or pill-shaped.
_SHAPES = {"changed": ('["', '"]'), "importer": ('("', '")'), "test": ('(["', '"])')}
_STYLES = {
    "changed": "fill:#fff8c5,stroke:#9a6700,stroke-width:3px,color:#1f2328",
    "importer": "fill:#ddf4ff,stroke:#0969da,color:#1f2328",
    "test": "fill:#dafbe1,stroke:#1a7f37,stroke-dasharray:5 3,color:#1f2328",
}
LEGEND = ("Each arrow points from a file to one that imports it. Changed modules have square corners, "
          "importers round corners and test candidates are pill-shaped.")
DROPPED = "The diagram did not fit in this comment."
LIMITS = {
    "text": ("Basic text checks", "Verify syntax and meaning manually."),
    "binary": ("Binary metadata only", "Inspect the actual asset manually."),
    "partial": ("Partial check", "Verify the full file manually and run the native checks locally."),
}
SECTIONS = {
    "changed": "On changed lines",
    "context": "Elsewhere in the file",
    "unknown": "Diff unavailable or incomplete",
    "preexisting": "Found before this pull request · does not block",
}
REFERENCE = re.compile(
    r"https://(?:docs\.astral\.sh/ruff/rules/[a-z0-9-]+/|"
    r"oxc\.rs/docs/guide/usage/linter/rules/[a-z0-9-]+/[a-z0-9-]+\.html)"
)


def _blocks(item):
    """Block on an incomplete file and on every finding that the base check did not prove older."""
    new = any(_scope(issue) != "preexisting" for issue in item["findings"])
    if item["status"] == "findings":
        return new or not item["findings"]
    return new or item["status"] not in ("passed", "removed")


BLOCKED = ("**Automated check blocked.** Resolve any findings, verify coverage gaps "
           "and rerun the review before merging.")


def needs_review(report):
    """Block the automated check on new findings, missing results or incomplete checks."""
    return bool(report.get("context", {}).get("error") or report["unscanned"] or not report["files"]
                or any(map(_blocks, report["files"])))


def _count(n, noun):
    return f"{n} {noun}" + ("" if n == 1 else "s")


def _filename(name):
    # Encode Markdown delimiters, mentions, control characters and invisible Unicode.
    # Preserve the extension when a long name would dominate a comment.
    text = quote(name, safe="/ +", errors="replace")
    return text if len(text) <= 180 else text[:80] + "…" + text[-90:]


def _location(base, name, line, column):
    if any(type(n) is not int or not 1 <= n < 10**12 for n in (line, column)):
        raise ValueError("Invalid finding location.")
    label = f"`{_filename(name)}:{line}:{column}`"
    path = quote(name, errors="replace")
    if len(path) > 512 or any(part in ("", ".", "..") for part in name.split("/")):
        return label
    return f"[{label}]({base}/{path}#L{line})"


def definition_link(base, issue):
    for key, label in (("definition", "definition"), ("caller", "caller"),
                       ("original", "other block"), ("test", "test")):
        other = issue.get(key)
        if other:
            location = _location(base, other["file"], other["line"], other.get("column", 1))
            return f" See the {label} at {location}."
    return ""


def _checks(result):
    parts = [result["tool"] or "unavailable", *result.get("checks", [])]
    for key, noun in (("calls_checked", "call"), ("examples_checked", "example"),
                      ("assertions_checked", "assertion")):
        if result.get(key):
            parts.append(_count(result[key], noun))
    if result.get("calls_limited"):
        parts.append("call checks limited")
    if result.get("duplicates_limited"):
        parts.append("duplicate check limited")
    if result.get("edge_checks_limited"):
        parts.append("Python boundary checks limited")
    elif result.get("edge_checks"):
        parts.append("Python boundaries")
    if result.get("advice"):
        parts.append(_count(len(result["advice"]), "suggestion"))
    return " + ".join(_advice(part)[:96] for part in parts)


def _limited(report):
    context = report.get("context", {})
    return (context.get("limited") or context.get("sampled") or bool(context.get("unparsed"))
            or context.get("typescript", {}).get("limited") or report.get("impact", {}).get("limited")
            or any(f.get("level") in LIMITS or f.get("calls_limited") or f.get("duplicates_limited")
                   or f.get("edge_checks_limited") for f in report["files"] if f["status"] != "removed"))


_UNPROVEN = {"time": "the review ran out of time", "read": "the base version could not be read",
             "limit": "over the comparison limit", "check": "the base check did not finish"}


def _baseline_gap(report):
    """Say why some files were not compared with the base version, so their old findings still block."""
    gaps = report.get("baseline", {}).get("unproven", {})
    if not isinstance(gaps, dict) or any(key not in _UNPROVEN or type(n) is not int or not 0 < n < 10**12
                                         for key, n in gaps.items()):
        raise ValueError("Invalid base comparison counts.")
    if not gaps:
        return []
    parts = [f"{gaps[key]} {_UNPROVEN[key]}" if key == "limit" else f"{gaps[key]} because {_UNPROVEN[key]}"
             for key in _UNPROVEN if key in gaps]
    total = sum(gaps.values())
    noun, pronoun = ("file", "its") if total == 1 else ("files", "their")
    return [f"{total} {noun} could not be compared with the base version ({'; '.join(parts)}), "
            f"so {pronoun} findings outside the edited lines still block."]


def _why_result(report):
    """Explain the existing gate using all results, including those outside the preview."""
    files = report["files"]
    reasons = []
    scopes = Counter(_scope(issue) for item in files for issue in item["findings"])
    old = scopes.pop("preexisting", 0)
    if scopes:
        counts = []
        changed, other = scopes["changed"], scopes["context"]
        unknown = scopes["unknown"]
        if changed:
            counts.append(f"{changed} on edited lines")
        if other:
            counts.append(f"{other} outside the edited lines")
        if unknown:
            counts.append(f"the diff could not place {unknown}")
        reasons.append("Findings require review (" + ", ".join(counts) + ").")
        if other:
            reasons.extend(_baseline_gap(report))
    if old:
        noun, verb, pronoun = ("finding on an unchanged line", "was", "it") if old == 1 else (
            "findings on unchanged lines", "were", "them")
        reasons.append(f"{old} {noun} {verb} already in the base version, "
                       f"so the automated check leaves {pronoun} out.")
    if needs_review(report) and (not scopes or report["unscanned"] or report.get("context", {}).get("error")
                                 or any(item["status"] == "incomplete" for item in files)):
        reasons.append("Required evidence is missing. Complete the scan before relying on it.")
    if any(item.get("advice") for item in files):
        reasons.append("Suggestions need confirmation before treating them as defects.")
    if report.get("removed") or any(item["status"] == "removed" for item in files):
        reasons.append("Deleted paths need manual review for broken references.")
    if report.get("context", {}).get("removed_examples"):
        reasons.append("Removed examples need manual review because future checks may miss regressions on those inputs.")
    if _limited(report):
        reasons.append("Limited checks leave part of the change for manual review.")
    if not reasons:
        reasons.append("The selected static checks found no issues. Run the project tests to verify behavior.")
    return "**Why this result** " + " ".join(reasons)


def _context_error(context):
    return "**Repository checks incomplete.** " + _advice(context["error"])


def _context_rows(report, *, errors=True):
    context = report.get("context", {})
    if errors and context.get("error"):
        yield _context_error(context)
    if context.get("eligible"):
        yield (f'Read {context["read"]} of {context["eligible"]} unchanged Python files for related code. '
               f'{_count(context["calls"], "call")} checked across the change. '
               f'{_count(context["assertions"], "assertion")} compared before and after.')
    elif context.get("assertions"):
        yield f'{_count(context["assertions"], "assertion")} compared before and after.'
    if context.get("fenced_examples"):
        count = _count(len(context["fenced_examples"]), "fenced Python example")
        yield f"Parsed {count} separately from project code."
    unparsed = context.get("unparsed", [])
    if unparsed:
        names = ", ".join(f"`{_filename(path)}`" for path in unparsed[:5])
        extra = f" and {len(unparsed) - 5} more" if len(unparsed) > 5 else ""
        yield f'Python call analysis could not parse {_count(len(unparsed), "file version")} ({names}{extra}).'
    typescript = context.get("typescript")
    if typescript:
        yield (f'Read {typescript["read"]} of {typescript["eligible"]} unchanged TypeScript files. '
               f'{_count(typescript["calls"], "call")} checked against signatures.')
    if context.get("sampled", context.get("limited")) or context.get("typescript", {}).get("limited"):
        yield "Context was sampled. Check callers and tests outside this selection manually."
    if any(f.get("calls_limited") for f in report["files"]):
        yield "Call checks limited. See file coverage and run the project type checker."
    if context.get("examples"):
        yield f'Checked {_count(context["examples"], "business example")} from the repository.'
    outcomes = business.base_results(context)
    if outcomes:
        groups = []
        for result in ("mismatch", "unknown", "match"):
            ids = [str(n) for n in sorted(outcomes) if outcomes[n] == result]
            if ids:
                groups.append(result + " " + ", ".join(ids))
        yield "Base examples · static predictions · " + " · ".join(groups)
    if context.get("removed_examples"):
        yield f'**Check removed cases.** The proposed policy drops {_count(context["removed_examples"], "input")}.'
    if any(f.get("duplicates_limited") for f in report["files"]):
        yield "Duplicate detection reached a limit. See file coverage for affected paths."
    if any(f.get("edge_checks_limited") for f in report["files"]):
        yield "Python boundary checks were limited. Verify the input cases on the affected paths."
    graph = report.get("impact")
    if graph:
        count = len(graph["traces"]) + graph["omitted"]
        yield (f'**Import impact** · {graph["scanned"]:d}/{graph["eligible"]:d} unchanged files scanned · '
               f'{_count(len(graph["roots"]), "changed module")} · {_count(count, "potential dependent")}.')
        if graph["limited"]:
            skipped = graph["eligible"] - graph["scanned"]
            yield (f'**Partial import graph.** {_count(skipped, "file")} not scanned · '
                   f'{_count(graph["unresolved"], "unresolved reference")} · '
                   f'{_count(graph["omitted"], "trace")} omitted.')


def _candidate(trace):
    return bool(_TEST.search(trace[-1]["file"].lower()))


def _ordered(traces):
    """Lead with test candidates. Keep the analyzer's order within each group."""
    return sorted(traces, key=lambda route: not _candidate(route))


def _impact_rows(base, graph, budget=None):
    """Link each import line at the head. Changed roots may have been deleted."""
    traces = graph["traces"]
    rows = ["", "Arrows follow static imports. Test candidates are selected by path. No tests ran here.", ""]
    limit = len(traces) if budget is None else IMPACT_LIMIT
    shown = 0
    for trace in _ordered(traces)[:limit]:
        steps = [_location(base, hop["file"], hop["line"], 1) for hop in reversed(trace[1:])]
        steps.append(f'`{_filename(trace[0]["file"])}`')
        label = "**Test candidate** · " if _candidate(trace) else ""
        row = "- " + label + " → ".join(steps)
        # Keep chains intact and reserve room for the omission notice while one may follow.
        reserve = 128 if shown + 1 < len(traces) else 0
        if budget is not None and len("\n".join(rows + [row]).encode("utf-8")) + reserve > budget:
            break
        rows.append(row)
        shown += 1
    if shown < len(traces):
        if not shown:
            rows = []
        rows.extend(["", f"Showing {shown} of {len(traces)} import paths. See the Actions summary for details."])
    return rows, shown


def _node_label(path):
    """Build Mermaid text from an allow-list. A long path keeps its parent folder and file name."""
    text = _UNSAFE.sub("_", path) or "_"
    parts = text.split("/")
    if len(text) > LABEL_LIMIT and len(parts) > 2:
        text = ".../" + "/".join(parts[-2:])
    if len(text) > LABEL_LIMIT:
        text = text[:LABEL_LIMIT - 20] + "..." + text[-17:]
    return text


def _diagram(graph, max_nodes, max_edges):
    """Draw whole import paths. IDs are generated and labels are inert, so no name reaches the syntax."""
    changed = set(graph["roots"]) | {trace[0]["file"] for trace in graph["traces"]}
    nodes, edges, drawn = {}, {}, 0
    for trace in _ordered(graph["traces"]):
        files = [hop["file"] for hop in trace]
        new = [name for name in dict.fromkeys(files) if name not in nodes]
        pairs = dict.fromkeys((files[i], files[i + 1]) for i in range(len(files) - 1))
        links = [pair for pair in pairs if pair[0] != pair[1] and pair not in edges]
        if len(nodes) + len(new) > max_nodes or len(edges) + len(links) > max_edges:
            continue
        for name in new:
            nodes[name] = f"n{len(nodes)}"
        edges.update(dict.fromkeys(links))
        drawn += 1
    lines = ["```mermaid", "flowchart LR", "  accTitle: Import graph",
             "  accDescr: Changed modules come first. Each arrow points from a file to one that imports it."]
    groups = {kind: [] for kind in _STYLES}
    for name, node in nodes.items():
        kind = "changed" if name in changed else "test" if _TEST.search(name.lower()) else "importer"
        groups[kind].append(node)
        start, end = _SHAPES[kind]
        lines.append(f"  {node}{start}{_node_label(name)}{end}")
    lines.extend(f"  {nodes[source]} --> {nodes[target]}" for source, target in edges)
    for kind, members in groups.items():
        if members:
            lines.extend([f"  classDef {kind} {_STYLES[kind]}", f"  class {','.join(members)} {kind}"])
    lines.append("```")
    return "\n".join(lines), drawn


def _picture(graph, max_nodes, max_edges):
    """Keep the fenced block in one row so a cut can never leave it open."""
    block, drawn = _diagram(graph, max_nodes, max_edges)
    if not drawn:
        return ["", "The import paths are too long to draw. Read them in the list below."]
    rows = ["", LEGEND, "", block]
    if drawn < len(graph["traces"]):
        rows.extend(["", f'The diagram shows {drawn} of {len(graph["traces"])} import paths.'])
    return rows


def _impact_summary(graph):
    count = len(graph["traces"]) + graph["omitted"]
    return (f'Import impact · {_count(len(graph["roots"]), "changed module")} · '
            f'{_count(count, "potential dependent")}')


def _impact_section(base, graph, budget):
    """Collapse the diagram above the linked paths. Under a tight budget, drop the diagram first."""
    if not graph or not graph["traces"]:
        return []
    outer = ["", "<details>", f"<summary>{_impact_summary(graph)}</summary>"]
    close = ["", "</details>"]
    dropped = ["", DROPPED]
    # Size the paths for the fallback without a diagram, so that version always fits.
    routes, shown = _impact_rows(base, graph, budget - _row_bytes(outer + dropped + close))
    if not shown:
        return routes
    inner = ["", "<details>", f'<summary>Import paths as text · {_count(len(graph["traces"]), "path")}</summary>']
    full = outer + _picture(graph, DIAGRAM_NODES, DIAGRAM_EDGES) + inner + routes + close + close
    return full if _row_bytes(full) <= budget else outer + dropped + routes + close


def _impact_summary_rows(base, graph):
    """The Actions summary has room for a larger diagram and every path in the report."""
    if not graph or not graph["traces"]:
        return []
    routes, _ = _impact_rows(base, graph)
    return ["", "#### Import impact", *_picture(graph, SUMMARY_NODES, SUMMARY_EDGES), *routes]


def _suggestions(base, files):
    for heading, name, item in _prioritized(files, "advice"):
        location = _location(base, name, item["line"], item["column"])
        related = definition_link(base, item)
        scope = f" · {heading}" if "scope" in item else ""
        yield (f'- {location}{scope} · `{_advice(item["rule"])}` · {_advice(item["problem"])}'
               f'{related} {_advice(item["fix"])}')


def _suggestion_preview(base, files, count):
    if count:
        yield from ("", "#### Suggestions (non-blocking)", "")
        yield from islice(_suggestions(base, files), SUGGESTION_LIMIT)
        if count > SUGGESTION_LIMIT:
            yield f"\nShowing {SUGGESTION_LIMIT} here. Unless truncated, the Actions summary lists all {count} suggestions."


def _advice(value):
    # Only the verifier's own short explanations belong here. Keep each on one line.
    return quote(value, safe=" .,'\"()/+-=", errors="replace")[:300]


def _change_row(base, item, index=None):
    change = item["change"] if index is None else item["change"]["sections"][index - 1]
    path = item["file"]
    label = _location(base, path, change["line"], 1) if "line" in change else f"`{_filename(path)}`"
    if index is not None:
        label += f" · `{hunk_label(index, change)}`"
    counts = f' (+{change["added"]:d}/-{change["removed"]:d})' if "added" in change else ""
    if index is not None and repeats_overview(change, item["change"]):
        return f'- {label}{counts}'
    reason = why(change)
    impact = f" **Why it matters** {reason}" if reason else ""
    return f'- {label}{counts} · {_advice(change["summary"])}{impact} **Suggested check** {_advice(change["check"])}'


def _hunk_rows(base, files):
    """Keep the per-file overview ahead of the optional detail in the Actions summary."""
    started = False
    for item in files:
        change = item.get("change", {})
        sections = change.get("sections")
        if not sections:
            continue
        if not started:
            yield "\n#### Diff hunks\n"
            started = True
        for index in range(1, len(sections) + 1):
            yield _change_row(base, item, index)
        if change.get("sections_omitted"):
            yield f'- Showing {len(sections)} of {change["hunks"]:d} hunks. Inspect the rest in the diff.'


def _change_priority(item):
    """Prefer a specific code edit over a path-only description."""
    return (not is_code(item["file"]), "line" not in item["change"], "added" not in item["change"])


def _row_bytes(rows):
    """Count complete UTF-8 lines, including the separator from the next section."""
    return sum(len(row.encode("utf-8")) + 1 for row in rows)


def _change_previews(base, files):
    """Offer up to three complete previews, shortest first, with a disclosure for hidden edits."""
    changes = [item for item in files if "change" in item]
    head = ["", "<details>", f"<summary>What changed · {_count(len(changes), 'file')}</summary>", ""]
    rows = []
    for count, item in enumerate(sorted(changes, key=_change_priority)[:CHANGE_LIMIT], 1):
        rows.append(_change_row(base, item))
        note = ["", "See the Actions summary for the remaining changes and suggested checks."]
        preview = head + rows + (note if count < len(changes) else []) + ["", "</details>"]
        yield _row_bytes(preview), preview


def _inventory(files, budget):
    """Stop at a whole row so the disclosure and review instructions always survive."""
    rows = ["", "<details>", f"<summary>File coverage · {_count(len(files), 'path')}</summary>", "",
            "| Path | Check | Result |", "| --- | --- | --- |"]
    budget -= 512  # Disclosure, table header, optional overflow note and closing tag.
    shown = 0
    for result in files[:PATH_LIMIT]:
        tool = _checks(result)
        if result["status"] == "removed":
            outcome = "Removed"
        elif result["status"] == "incomplete":
            outcome = ("Incomplete. " + _advice(result["reason"]) +
                       " **Next step** " + _advice(result["next_step"]))
        else:
            outcome = _count(len(result["findings"]), "finding")
            if result.get("level") in LIMITS:
                outcome += " · " + LIMITS[result["level"]][0]
        row = f"| `{_filename(result['file'])}` | `{tool}` | {outcome} |"
        budget -= len(row.encode("utf-8")) + 1
        if budget < 0:
            break
        rows.append(row)
        shown += 1
    if shown < len(files):
        rows.extend(["", f"Showing {shown} of {len(files)} paths. See the Actions summary for the full list."])
    rows.extend(["", "</details>"])
    return rows


def _scope(issue):
    location = issue.get("scope")
    # Only an unchanged line can carry a finding from the base. Ignore the mark elsewhere.
    if location == "context" and issue.get("preexisting") is True:
        return "preexisting"
    return location if location in ("changed", "context") else "unknown"


def _in_scope(files, key, scope):
    for result in files:
        for issue in result.get(key, ()):
            if _scope(issue) == scope:
                yield result["file"], issue


def _prioritized(files, key="findings"):
    """Lead with distinct rules per scope. Retain every other location in scan order."""
    limit = FINDING_LIMIT if key == "findings" else SUGGESTION_LIMIT
    for scope, heading in SECTIONS.items():
        # Keep at most one row per preview slot plus the fixed priority rules.
        # Track positions, not dictionary equality, so identical records survive.
        first = {}
        for index, (name, issue) in enumerate(_in_scope(files, key, scope)):
            rule = issue["rule"]
            if len(first) < limit or rule in LEAD_RULES:
                first.setdefault(rule, (index, name, issue))
        leads = sorted(first, key=lambda rule: rule not in LEAD_RULES)[:limit]
        shown = set()
        for rule in leads:
            index, name, issue = first[rule]
            shown.add(index)
            yield heading, name, issue
        for index, (name, issue) in enumerate(_in_scope(files, key, scope)):
            if index not in shown:
                yield heading, name, issue


def _finding_rows(base, files, total, old):
    """Return the blocking rows and a collapsed group for findings the base already had."""
    blocking, older = [], []
    rows, section = blocking, None
    for heading, name, issue in islice(_prioritized(files), FINDING_LIMIT):
        if heading != section:
            if heading == SECTIONS["preexisting"]:
                rows = older
                rows.extend(["", "<details>", f"<summary>{heading} · {_count(old, 'finding')}</summary>", ""])
            else:
                rows.extend(["", f"#### {heading}", ""])
            section = heading
        location = _location(base, name, issue["line"], issue["column"])
        rule = "`" + quote(issue["rule"], safe="()", errors="replace")[:150] + "`"
        reference = issue.get("reference") or ""
        if len(reference) <= 300 and REFERENCE.fullmatch(reference):
            rule = f"[{rule}]({reference})"
        rows.append(f"1. {location} · {rule}  ")
        definition = definition_link(base, issue)
        rows.append(f"   {_advice(issue['problem'])}{definition} **Fix** {_advice(issue['fix'])}")
    if total > FINDING_LIMIT:
        rows.extend(["", f"{_count(total - FINDING_LIMIT, 'more finding')} omitted."])
    if older:
        older.extend(["", "</details>"])
    return blocking, older


def _test_plan(base, files):
    """Use retained assertions before general checks. Never include a test body."""
    seen = set()
    for scope in SECTIONS:
        for _, issue in _in_scope(files, "findings", scope):
            test = issue.get("test")
            if issue["rule"] != "LOGIC002" or not test:
                continue
            key = test["file"], test["line"]
            if key in seen:
                continue
            seen.add(key)
            location = _location(base, *key, test.get("column", 1))
            yield f"- Run the test at {location} in a trusted checkout. Static analysis predicts a failing assertion."
            if len(seen) == CHANGE_LIMIT:
                return
    changes = (item for item in files if "change" in item and item["status"] != "removed")
    for item in sorted(changes, key=_change_priority)[:CHANGE_LIMIT - len(seen)]:
        yield f"- `{_filename(item['file'])}` · {_advice(item['change']['check'])}"


def _answer(report, question, base):
    """Answer only the three supported requests using the current scan."""
    files = report["files"]
    context = report.get("context", {})
    if question == "explain":
        yield "#### What should I address first?"
        first = next((row for row in _prioritized(files) if row[0] != SECTIONS["preexisting"]), None)
        if first:
            scope, name, issue = first
            location = _location(base, name, issue["line"], issue["column"])
            yield f"{scope} · {location} · `{_advice(issue['rule'])}`"
            yield _advice(issue["problem"]) + definition_link(base, issue)
            yield "**Try next** " + _advice(issue["fix"])
        elif needs_review(report):
            yield "The scan lacks evidence. Resolve the incomplete checks or missing paths before relying on it."
        else:
            yield "No blocking finding in this scan. Check the manual review notes and run the project's own tests."
    elif question == "tests":
        yield "#### Which tests should I run?"
        outcomes = business.base_results(context)
        pending = [str(n) for n, result in sorted(outcomes.items()) if result != "match"]
        if pending:
            yield "Reproduce base cases " + ", ".join(pending) + " before and after the edit. Unknown cases need a runtime test."
        elif outcomes:
            yield "Checked base examples agree. Add a neighboring input to test where the answer should change."
        else:
            yield "No base examples were evaluated. Add one failing input and a passing control for the changed behavior."
        yield from _test_plan(base, files)
    elif question == "coverage":
        yield "#### What still needs manual review?"
        gaps = [item for item in files if item["status"] in ("removed", "incomplete")
                or item.get("level") in LIMITS or item.get("calls_limited") or item.get("duplicates_limited")
                or item.get("edge_checks_limited")]
        yield (f"{_count(len(gaps), 'path')} with limited checks or deletions. "
               f"{_count(report['unscanned'], 'path')} outside the scan.")
        for item in gaps[:4]:
            yield f"- `{_filename(item['file'])}` · {_checks(item)}"
        if context.get("error") or context.get("limited") or context.get("sampled") or context.get("unparsed") \
                or context.get("typescript", {}).get("limited") or report.get("impact", {}).get("limited"):
            yield "Related code was only partly checked. Inspect callers and tests in the affected modules."
        yield "These counts describe static review scope. Use your coverage report for executed lines and branches."


def render(report, number, repository="Davmunrey/anti-slop-index", *, question=None):
    """Build Markdown for a PR head. File names must be relative to the repository."""
    sha = report["sha"]
    if (type(number) is not int or not 1 <= number < 10**12 or len(repository) > 160
            or not re.fullmatch(r"[a-fA-F0-9]{40}", sha)
            or not re.fullmatch(r"[A-Za-z0-9-]+/(?!\.{1,2}$)[A-Za-z0-9_.-]+", repository)):
        raise ValueError("Invalid pull request number, commit or repository.")
    files = report["files"]
    incomplete = [f for f in files if f["status"] == "incomplete"]
    checked = sum(f["status"] in ("passed", "findings") for f in files)
    levels = Counter(f.get("level") for f in files if f["status"] != "removed")
    limited = _limited(report)
    total = sum(len(f["findings"]) for f in files)
    suggestions = sum(len(file.get("advice", ())) for file in files)
    skipped, removed = report["unscanned"], report["removed"]
    if any(type(n) is not int or not 0 <= n < 10**12 for n in (skipped, removed)):
        raise ValueError("Invalid file count.")
    counts = [f"{_count(checked, 'file')} checked", _count(total, "finding")]
    old = sum(_scope(issue) == "preexisting" for f in files for issue in f["findings"])
    if old:
        counts.append(f"{old} found before this PR")
    if suggestions:
        counts.append(_count(suggestions, "suggestion"))
    for n, label in ((len(incomplete), "incomplete"), (skipped, "skipped"), (removed, "removed")):
        if n:
            counts.append(f"{n} {label}")

    rows = [MARKER, "### Anti-Slop review", "",
            f"PR #{number} · `{sha[:12]}` · " + " · ".join(counts), ""]
    # The verdict leads, outside every <details>, so untrusted text further down cannot hide it.
    if needs_review(report):
        rows.extend([BLOCKED, ""])
    base = f"https://github.com/{repository}/blob/{sha}"
    if question:
        rows.extend(_answer(report, question, base))
        if question == "tests":
            rows.extend(_suggestion_preview(base, files, suggestions))
        rows.append("")
    rows.append(_why_result(report))
    error = report.get("context", {}).get("error")
    if error:
        rows.append(_context_error(report["context"]))
    if incomplete or skipped or error:
        rows.append("**Review incomplete.** Some files still need checking.")
    elif not checked:
        rows.append("**No files checked.**")

    # Everything that blocks comes first and stays outside <details>.
    if incomplete:
        rows.extend(["", "#### Incomplete files", ""])
        for f in incomplete[:INCOMPLETE_LIMIT]:
            rows.append(f"- `{_filename(f['file'])}` — {_advice(f['reason'])}  ")
            rows.append(f"  **Next step** {_advice(f['next_step'])}")
        if len(incomplete) > INCOMPLETE_LIMIT:
            rows.extend(["", f"{_count(len(incomplete) - INCOMPLETE_LIMIT, 'incomplete file')} omitted from this section."])
    blocking, older = _finding_rows(base, files, total, old)
    rows.extend(blocking)

    dropped = report.get("context", {}).get("removed_examples")
    if limited or removed or dropped:
        rows.extend(["", "**Manual review required before merging.**", ""])
        if dropped:
            rows.append("- **Business examples** · Replay the removed inputs from the base revision "
                        "before accepting the changed expectations.")
        if removed:
            rows.append("- **Deletions** · Check for broken links, imports and other references to removed files.")
        if report.get("impact", {}).get("limited"):
            rows.append("- **Import gaps** · Check other callers, dynamic imports and aliases before choosing tests.")
        for level, (label, advice) in LIMITS.items():
            if levels[level]:
                rows.append(f"- **{label}** · {_count(levels[level], 'file')}. {advice}")

    notes = list(_context_rows(report, errors=False))
    if checked:
        if limited:
            notes.append("Expand File coverage to see what ran on each path.")
        else:
            notes.append("Checks cover whole files, including lines outside the diff.")
    if total:
        notes.append("Findings may predate this PR, even on changed lines.")
    if notes:
        rows.extend(["", *notes])

    if question != "tests":
        rows.extend(_suggestion_preview(base, files, suggestions))
    rows.extend(older)

    footer = []
    if incomplete or skipped or total > FINDING_LIMIT:
        footer.extend(["", "To repeat locally at this commit, run `slop-code verify -- FILE ...` "
                       "with the changed file paths."])
    footer.extend(["", "Request another review with `@anti-slop review` or `/anti-slop review` "
                   "as a standalone comment in the PR conversation.", "", "— `github-actions[bot]`"])
    if files:
        remaining = COMMENT_BYTES - len("\n".join(rows + footer).encode("utf-8"))
        inventory = _inventory(files, remaining)
        space = remaining - _row_bytes(inventory)
        graph = report.get("impact")
        # Reserve one whole explanation and room to disclose omitted import routes.
        notice = 128 if graph and graph["traces"] else 0
        previews = [(size, lines) for size, lines in _change_previews(base, files) if size + notice <= space]
        spare = space - (previews[0][0] if previews else 0)
        if spare >= 128:
            routes = _impact_section(base, graph, spare)
            rows.extend(routes)
            space -= _row_bytes(routes)
        for size, lines in reversed(previews):
            if size <= space:
                rows.extend(lines)
                break
        rows.extend(inventory)
    return "\n".join(rows + footer)
