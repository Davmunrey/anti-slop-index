# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Validate a local comparison and retain only bounded dashboard fields."""
import re

from . import ai_inputs, business, change_explain, pr_tree, verify_compare

_MAX_FINDINGS = 4096
_GROUPS = ("shared_same", "shared_different", "left_only", "right_only", "unknown")
_PRIORITY = ("incomplete", "findings", "limited", "passed", "unchanged")
_RULE = re.compile(r"[A-Za-z][A-Za-z0-9-]{0,90}|[a-z][a-z0-9_-]{0,40}\([a-z][a-z0-9-]{0,90}\)")
_EXAMPLE = re.compile(r"(Base|Proposed) example ([0-9]+) returns ")
_CREDENTIAL = re.compile(
    r"(?<![A-Za-z0-9])(?:asi_|gh[pousr]_|github_pat_|xox[baprs]-|[rs]k_live_|AKIA|sk-)[A-Za-z0-9_-]{12,}")


def _require(condition):
    if not condition:
        raise ValueError


def _count(value, maximum, minimum=0):
    _require(type(value) is int and minimum <= value <= maximum)
    return value


def _text(value, limit):
    _require(type(value) is str and 0 < len(value) <= limit and value.isprintable()
             and not _CREDENTIAL.search(value) and not ai_inputs.sensitive(value))
    return value


def _checks():
    """Only recognize templates emitted by change_explain. Never accept arbitrary instructions."""
    checks = {
        change_explain._MERGE_SUMMARY: change_explain._CHECK["nested merge"],
        "A comparison now includes equality.": change_explain._BOUNDARY,
        "A comparison now excludes equality.": change_explain._BOUNDARY,
        "A comparison reverses direction.": change_explain._BOUNDARY,
        "A comparison uses a different numeric threshold.": change_explain._BOUNDARY,
        "A function's parameter count changes from # to #.": change_explain._CALLERS,
        "A function now requires keywords for some parameters.": change_explain._CALLERS,
        "A function's parameter list changes.": change_explain._CALLERS,
    }
    for before in change_explain._MATH.values():
        for after in change_explain._MATH.values():
            checks[f"An expression switches from {before} to {after}."] = (
                "Check a nonzero example against an independently calculated result.")
    for direction in ("more", "fewer"):
        checks[f"The patch has {direction} assertion lines."] = (
            "Verify that the test fails on the regression and passes with the fix.")
        checks[f"The patch has {direction} function declarations."] = (
            "Verify affected callers and run the relevant tests.")
    for suffix in ("", "s"):
        checks[f"Added # function declaration{suffix}."] = "Verify affected callers and run the relevant tests."
    for _, label, check in change_explain._PY + change_explain._JS + change_explain._SQL:
        checks[f"Edited lines with {label} syntax."] = check
        for action in ("Added", "Removed"):
            checks[f"{action} # {label}."] = checks[f"{action} # {label}s."] = check
    return checks


_CHECKS = _checks()


def _change(name, change, removed):
    status = change["status"]
    _require(status in ("added", "removed", "modified", "mode") and (status == "removed") == removed)
    fallback = change_explain.explain(name, status, None)
    summary = _text(change["summary"], 160)
    check = _text(change["check"], 240)
    # A new or unrecognized template degrades to the local path-based description.
    template = re.sub(r"\b[0-9]{1,4}\b", "#", summary)
    if "#" not in summary and _CHECKS.get(template) == check:
        fallback.update(summary=summary, check=check)
    if "line" in change:
        fallback["line"] = _count(change["line"], 10**9, 1)
    return fallback


def _finding(issue):
    rule = _text(issue["rule"], 134)
    _require(_RULE.fullmatch(rule))
    finding = dict(rule=rule, line=_count(issue["line"], 10**9, 1))
    if rule != "LOGIC001" or "case" not in issue:
        return finding
    # Each manifest numbers its own examples. Never copy the diagnostic into the summary.
    number = _count(issue["case"], 64, 1)
    finding["case"] = number
    if "case_origin" in issue:
        # A CLI upload already discarded the original diagnostic.
        _require(issue["case_origin"] in ("Base", "Proposed"))
        finding["case_origin"] = issue["case_origin"]
    problem = issue.get("problem")
    match = _EXAMPLE.match(problem) if isinstance(problem, str) else None
    if match:
        origin, position = match.groups()
        _require(position == str(number) and finding.get("case_origin", origin) == origin)
        finding["case_origin"] = origin
    return finding


def _file(item, remaining):
    name = _text(item["file"], 512)
    _require(pr_tree._path(name) and len(name.encode()) <= 512 and not re.search(r'[<>:=]', name))
    issues = item["findings"]
    status = item["status"]
    _require(type(issues) is list and len(issues) <= remaining)
    _require(status in ("passed", "findings", "removed", "incomplete"))
    _require(status == "incomplete" or (status == "findings") == bool(issues))
    findings = [_finding(issue) for issue in issues]
    lead = _change(name, item["change"], status == "removed")
    return dict(file=name, status=status, findings=findings, **lead)


def _context(context):
    limited = context["limited"]
    _require(type(limited) is bool)
    for section in (context, context.get("typescript", {})):
        read = _count(section.get("read", 0), verify_compare.MAX_TREE)
        eligible = _count(section.get("eligible", 0), verify_compare.MAX_TREE)
        _require(read <= eligible and type(section.get("limited", False)) is bool)
        _require(read == eligible or section["limited"])
        _count(section.get("calls", 0), 10**9)
        limited |= section.get("limited", False)
    _require(not context.get("unparsed") or context["limited"])
    _count(context.get("assertions", 0), 10**9)
    _count(context["examples"], 128)
    removed = _count(context["removed_examples"], 64)
    if "error" in context:
        _require(type(context["error"]) is str and bool(context["error"]))
    return limited or bool(removed)


def _base_examples(context, side):
    """Keep only explicit base outcomes. Proposed cases have independent numbering."""
    outcomes = business.base_results(context)
    _require(all(set(row) == {"case", "result"} for row in context["base_examples"]))
    known = sum(result != "unknown" for result in outcomes.values())
    _require(known == len(outcomes) or side["status"] == "incomplete")
    missing = {number for number, result in outcomes.items() if result == "mismatch"}
    proposed = set()
    for item in side["files"]:
        for issue in item["findings"]:
            if issue["rule"] != "LOGIC001":
                continue
            number = issue["case"]
            if issue["case_origin"] == "Proposed":
                _require(number not in proposed)
                proposed.add(number)
            else:
                _require(number in missing)
                missing.remove(number)
    _require(not missing and known + len(proposed) <= side["examples"])
    return [dict(case=number, result=outcomes[number]) for number in sorted(outcomes)]


def _side(report, base):
    head = report["head"]
    items = report["files"]
    _require(pr_tree._oid(head) and report["base"] == base)
    _require(type(items) is list and len(items) <= verify_compare.MAX_FILES)
    if "error" in report:
        # A pair can retain a valid review when the other revision is unavailable.
        _require(report["status"] == "incomplete" and report["limited"] is True and not items
                 and type(report["error"]) is str and bool(report["error"]))
        _require("base_examples" not in report.get("context", {}))
        for key in ("finding_count", "incomplete_count", "removed", "unscanned"):
            _count(report.get(key, 0), 0)
        return dict(head=head, status="incomplete", limited=True, examples=0, unscanned=0, files=[])
    context = report["context"]
    limited = _context(context)
    unscanned = _count(report["unscanned"], 2 * verify_compare.MAX_TREE)
    _require((head != base or not (items or unscanned)) and len(items) + unscanned <= 2 * verify_compare.MAX_TREE)
    files = []
    total = examples = 0
    for item in items:
        row = _file(item, _MAX_FINDINGS - total)
        files.append(row)
        total += len(row["findings"])
        checked = _count(item.get("examples_checked", 0), 128)
        _require(sum("case" in finding for finding in row["findings"]) <= checked)
        examples += checked
        _require(item.get("level") in (None, "text", "binary"))
        for key in ("duplicates_limited", "calls_limited", "edge_checks_limited"):
            _require(type(item.get(key, False)) is bool)
            limited |= item.get(key, False)
        limited |= bool(item.get("level"))
    _require(len({row["file"] for row in files}) == len(files))
    removed = sum(row["status"] == "removed" for row in files)
    missing = sum(row["status"] == "incomplete" for row in files)
    limited |= bool(removed)
    _require(_count(report["finding_count"], _MAX_FINDINGS) == total and context["examples"] == examples)
    _require(_count(report["removed"], len(files)) == removed and report["limited"] is limited)
    _require(_count(report["incomplete_count"], len(files)) == missing)
    if missing or unscanned or "error" in context:
        status = "incomplete"
    elif total:
        status = "findings"
    elif not files:
        status = "unchanged"
    else:
        status = "limited" if limited else "passed"
    _require(status == report["status"])
    side = dict(head=head, status=status, limited=limited, examples=examples, unscanned=unscanned, files=files)
    if "base_examples" in context:
        side["base_examples"] = _base_examples(context, side)
    return side


def _paths(report, left, right):
    """Check that the groups partition the scanned files without guessing about missing trees."""
    same = left["head"] == right["head"]
    _require(report["identical_heads"] is same and (not same or left == right))
    a, b = ({row["file"] for row in side["files"]} for side in (left, right))
    pending = a | b
    allowed = {"shared_same": a & b, "shared_different": set() if same else a & b, "unknown": set() if same else a & b}
    for key, names, other in (("left_only", a - b, "right"), ("right_only", b - a, "left")):
        uncertain = report[other].get("unscanned") or "error" in report[other]
        allowed[key] = set() if uncertain else names
        if uncertain:
            allowed["unknown"].update(names)
    result = {}
    for key in _GROUPS:
        group = report["paths"][key]
        _require(type(group) is list and len(group) <= len(pending))
        for name in group:
            _require(type(name) is str and len(name) <= 512 and name in pending and name in allowed[key])
            pending.remove(name)
        result[key] = list(group)
    _require(not pending)
    deleted_a, deleted_b = ({row["file"] for row in side["files"] if row["status"] == "removed"}
                            for side in (left, right))
    _require((deleted_a ^ deleted_b).isdisjoint(result["shared_same"]))
    _require((deleted_a & deleted_b).isdisjoint(result["shared_different"]))
    return result


def _page(report, sides):
    """Reconcile the shared page with distinct paths and per-revision omissions."""
    page = report["page"]
    _require(type(page) is dict and set(page) == {"number", "count", "size", "total"})
    limit = verify_compare.MAX_FILES
    skipped = {side["head"]: side["unscanned"] for side in sides}
    total = _count(page["total"], (1 + len(skipped)) * verify_compare.MAX_TREE)
    count = max(1, (total + limit - 1) // limit)
    _require(_count(page["count"], count, 1) == count)
    number = _count(page["number"], count, 1)
    size = _count(page["size"], limit)
    _require(size == min(limit, total - (number - 1) * limit))
    omitted = total - size
    _require(not omitted or report["status"] == "incomplete")
    shown = len({row["file"] for side in sides for row in side["files"]})
    # A missing revision can hide paths on this page as well as on other pages.
    unavailable = len(sides) == 2 and any("error" in report[k] for k in ("left", "right"))
    _require(shown <= size and max(skipped.values()) <= omitted)
    _require(unavailable or (shown == size and sum(skipped.values()) >= omitted))
    return dict(number=number, count=count, size=size, total=total)


def _replay_side(side):
    """A replay has one explicit case. Keep its prediction separate from Git evidence."""
    _require(type(side) is dict and set(side) == {"status", "result", "examples_checked", "findings"})
    result = side["result"]
    status = {"match": "passed", "mismatch": "findings", "unknown": "incomplete"}[result]
    checked = _count(side["examples_checked"], 1)
    _require(side["status"] == status and checked == int(result != "unknown"))
    items = side["findings"]
    _require(type(items) is list and len(items) == int(result == "mismatch"))
    findings = []
    if items:
        issue, = items
        _require(type(issue) is dict and set(issue) == {"rule", "line", "case"})
        _require(issue["rule"] == "LOGIC001")
        findings.append(dict(rule="LOGIC001", case=_count(issue["case"], 1, 1),
                             line=_count(issue["line"], business.LIMIT, 1)))
    return dict(result=result, status=status, examples_checked=checked, findings=findings)


def _replay(report):
    _require(set(report) == {"version", "scope", "replay_id", "status", "original", "corrected"})
    _require(report["scope"] == "business-replay")
    _count(report["version"], 1, 1)
    _require(re.fullmatch(r"[a-f0-9]{12}4[a-f0-9]{3}[89ab][a-f0-9]{15}", report["replay_id"]))
    original, corrected = (_replay_side(report[name]) for name in ("original", "corrected"))
    results = original["result"], corrected["result"]
    expected = "matched" if results == ("mismatch", "match") else "mismatch"
    if "unknown" in results:
        expected = "incomplete"
    _require(report["status"] == expected)
    return dict(version=1, scope="business-replay", replay_id=report["replay_id"],
                status=expected, original=original, corrected=corrected)


def summarize(report: dict) -> dict:
    """Return one or two independently validated reviews without source, diagnostics or extra fields."""
    try:
        if "scope" in report or "replay_id" in report:
            return _replay(report)
        base = report["base"]
        _require(pr_tree._oid(base))
        if "head" in report:
            _require(not any(k in report for k in ("left", "right", "paths", "identical_heads")))
            sides = [_side(report, base)]
            paths = {}
        else:
            _require("page" not in report["left"] and "page" not in report["right"])
            sides = [_side(report[key], base) for key in ("left", "right")]
            paths = _paths(report, *sides)
            states = {side["status"] for side in sides}
            if paths["unknown"]:
                states.add("incomplete")
            expected = next(state for state in _PRIORITY if state in states)
            limited = expected == "incomplete" or any(side["limited"] for side in sides)
            _require(report["status"] == expected and report["limited"] is limited and "error" not in report)
        summary = dict(base=base, status=report["status"], limited=report["limited"], sides=sides, paths=paths)
        if "page" in report:
            summary["page"] = _page(report, sides)
        return summary
    except (AttributeError, KeyError, TypeError, ValueError):
        raise ValueError("Invalid or inconsistent local comparison report.") from None


def _upload_side(source, side):
    """Keep enough evidence for the server to independently recheck counts and limits."""
    data = dict(base=source["base"], head=side["head"], status=side["status"], limited=side["limited"], files=[])
    if "error" in source:
        return dict(data, error="Review unavailable.")
    context = source["context"]
    counts = dict(examples=side["examples"], removed_examples=context["removed_examples"],
                  limited=context["limited"] or context.get("typescript", {}).get("limited", False))
    if "base_examples" in side:
        counts["base_examples"] = side["base_examples"]
    if "error" in context:
        counts["error"] = "Review incomplete."
    for key in ("unscanned", "removed", "finding_count", "incomplete_count"):
        data[key] = source[key]
    for index, row in enumerate(side["files"]):
        original = source["files"][index]
        change = dict(status=original["change"]["status"], summary=row["summary"], check=row["check"])
        if "line" in row:
            change["line"] = row["line"]
        item = dict(file=row["file"], status=row["status"], change=change, findings=row["findings"])
        for key in ("examples_checked", "level", "calls_limited", "duplicates_limited", "edge_checks_limited"):
            if key in original:
                item[key] = original[key]
        data["files"].append(item)
    return dict(data, context=counts)


def for_upload(report: dict) -> dict:
    """Send only validated comparison fields, retaining the existing import format."""
    safe = summarize(report)
    if "replay_id" in safe:
        return safe
    if len(safe["sides"]) == 1:
        data = _upload_side(report, safe["sides"][0])
    else:
        left, right = safe["sides"]
        data = dict(base=safe["base"], status=safe["status"], limited=safe["limited"], paths=safe["paths"],
                    identical_heads=left["head"] == right["head"],
                    left=_upload_side(report["left"], left), right=_upload_side(report["right"], right))
    if "page" in safe:
        data["page"] = safe["page"]
    return data
