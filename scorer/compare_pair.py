# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare two local proposals against the same immutable base."""
import json

from . import business, verify_compare


def _review(base, head, selection, impact, history):
    try:
        return verify_compare.compare(base, head, selection=selection, impact=impact, history=history)
    except verify_compare._ERRORS:
        # A missing tree on one side must not erase the other side's findings.
        return {"base": base, "head": head, "status": "incomplete", "limited": True, "files": [],
                "error": "Cannot read this local revision. Check Git objects and tree limits."}


def _paths(left, right):
    a = {item["file"] for item in left["files"]}
    b = {item["file"] for item in right["files"]}
    paths = {"shared_different": [], "shared_same": [], "left_only": [], "right_only": [], "unknown": []}
    for label, names, other in (("left_only", a - b, right), ("right_only", b - a, left)):
        # Absence from a truncated review is not evidence that a file was untouched.
        key = "unknown" if other.get("unscanned") or other.get("error") else label
        paths[key].extend(names)
    shared = a & b
    if left["head"] == right["head"]:
        paths["shared_same"].extend(shared)
    elif shared:
        try:
            # Compare full tree entries, including mode and object ID. Two missing
            # entries are the same deletion. No additional blob reads are needed.
            first = {p: item for p, item in verify_compare._tree(left["head"]).items() if p in shared}
            second = verify_compare._tree(right["head"])
            for name in shared:
                key = "shared_same" if first.get(name) == second.get(name) else "shared_different"
                paths[key].append(name)
        except verify_compare._ERRORS:
            paths["unknown"].extend(shared)
    return {key: sorted(names) for key, names in paths.items()}


def compare(base, head, against, *, selection=None, impact=False, history=False):
    # Freeze all named refs before either scan. A repeated name resolves only once.
    refs = {ref: ref if selection is not None else verify_compare._commit(ref)
            for ref in dict.fromkeys((base, head, against))}
    same = refs[head] == refs[against]
    left = _review(refs[base], refs[head], selection, impact, history)
    right = left if same else _review(refs[base], refs[against], selection, impact, history)
    paths = _paths(left, right)
    states = {left["status"], right["status"]}
    if paths["unknown"]:
        states.add("incomplete")
    status = next(s for s in ("incomplete", "findings", "limited", "passed", "unchanged") if s in states)
    limited = status == "incomplete" or left["limited"] or right["limited"]
    return {"base": refs[base], "status": status, "limited": limited,
            "identical_heads": same, "paths": paths, "left": left, "right": right}


def _display(report):
    paths = report["paths"]
    print(f'Shared base · {report["base"][:12]} · {report["status"]}')
    print(f'Changed by both with different results · {len(paths["shared_different"])}')
    for name in paths["shared_different"]:
        print("  " + json.dumps(name))
    print(f'Same result · {len(paths["shared_same"])} · Left only · {len(paths["left_only"])} · '
          f'Right only · {len(paths["right_only"])}')
    if report["status"] == "incomplete":
        print(f'Incomplete comparison. Counts cover reviewed paths only. Unknown · {len(paths["unknown"])}')
    for number, left, right in business.paired_results(report["left"], report["right"]):
        print(f"Base example {number} · Left {left} · Right {right} · static prediction")
    sides = ("left",) if report["identical_heads"] else ("left", "right")
    for side in sides:
        print("Identical heads · one review" if report["identical_heads"] else side.title())
        review = report[side]
        if review.get("error"):
            print(review["error"])
        else:
            verify_compare._display(review)


def main(base, head, against, as_json, *, selection=None, info=None, impact=False, history=False):
    try:
        report = compare(base, head, against, selection=selection, impact=impact, history=history)
    except verify_compare._ERRORS:
        error = "Cannot resolve all three local Git revisions. Check the shared base and both heads."
        print(json.dumps({"status": "incomplete", "error": error}) if as_json else error)
        return 2
    if info:
        report["page"] = info
        if not as_json:
            verify_compare._display_page(info)
    if as_json:
        print(json.dumps(report))
    else:
        _display(report)
    return {"incomplete": 2, "findings": 1}.get(report["status"], 0)
