# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review changed files between two local commits without checking out either version."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from . import change_explain, pr_context, pr_tree, review_diff, slop_score, verify

MAX_FILES = 512
MAX_BYTES = 32 * 1024 * 1024
MAX_TREE = 100_000
_REV = re.compile(r"([A-Za-z0-9_][A-Za-z0-9_./-]{0,255})([~^][0-9]{0,5})?")
_REGULAR = {"100644", "100755"}
_ERRORS = (slop_score.GitError, OSError, ValueError, OverflowError)


def _git(*args):
    # Older Git versions must reject the command instead of fetching missing objects.
    return slop_score._git(["--no-lazy-fetch", "--no-replace-objects", "-c", "core.warnAmbiguousRefs=true",
                            *args], Path.cwd())


def _commit(revision):
    match = _REV.fullmatch(revision)
    if not match:
        raise ValueError
    name, suffix = match.groups()
    if not pr_tree._oid(name):
        # --verify alone can warn on an ambiguous branch/tag and still select one.
        name = _git("rev-parse", "--verify", "--symbolic-full-name", "--end-of-options", name).strip()
        if not (name == "HEAD" or name.startswith("refs/")):
            raise ValueError
    oid = _git("rev-parse", "--verify", "--end-of-options", name + (suffix or "") + "^{commit}").strip()
    if not pr_tree._oid(oid):
        raise ValueError
    return oid


def _tree(oid):
    raw = _git("ls-tree", "--full-tree", "-rzl", oid)
    if len(raw.encode()) > 32 * 1024 * 1024 or raw.count("\0") > MAX_TREE or (raw and not raw.endswith("\0")):
        raise ValueError
    result = {}
    for entry in raw.split("\0")[:-1]:
        fields, path = entry.split("\t", 1)
        mode, kind, sha, size = fields.split()
        if (not pr_tree._path(path) or len(path.encode()) > 4096 or path in result or not pr_tree._oid(sha)
                or not ((kind == "commit" and mode == "160000" and size == "-")
                        or (kind == "blob" and mode in _REGULAR | {"120000"} and size.isdigit()))):
            raise ValueError
        result[path] = {"path": path, "type": kind, "mode": mode, "sha": sha,
                        "size": int(size) if size != "-" else None}
    return result


class _Objects:
    """Supply the PR context reader with local trees and verified raw blobs."""

    def __init__(self, trees):
        self.trees = {f"git/trees/{oid}?recursive=1": tree for oid, tree in trees.items()}
        self.sizes = {item["sha"]: item["size"] for tree in trees.values() for item in tree.values()
                      if item["mode"] in _REGULAR}
        self.remaining = MAX_BYTES
        self.context = {}

    def get(self, key):
        if key not in self.trees:
            raise ValueError
        return {"truncated": False, "tree": list(self.trees[key].values())}

    def blob(self, oid):
        size = self.sizes.get(oid)
        if size is None or size > min(self.remaining, verify.LIMIT):
            raise ValueError
        self.remaining -= size
        data = _git("cat-file", "blob", oid).encode("utf-8", "surrogateescape")
        digest = hashlib.new("sha1", b"blob %d\0" % size + data, usedforsecurity=False)
        if len(data) != size or digest.hexdigest() != oid:
            raise ValueError
        # A later example or caller check can request the same verified bytes.
        # Keep the primary review budget per path, even for identical copies.
        if size <= pr_tree.MAX_BLOB_BYTES:
            self.context[oid] = data
        return data

    def read_many(self, ids):
        found = {}
        for oid in ids:
            try:
                found[oid] = self.context[oid] if oid in self.context else self.blob(oid)
            except _ERRORS:
                continue  # The PR reader accounts for missing neighbors and policy targets.
        return found


def _review(name, entry, objects, calls):
    if entry is None:
        return {"file": name, "tool": "deletion", "status": "removed", "findings": []}
    if entry["mode"] not in _REGULAR:
        return verify.unavailable(name, "Link or submodule.", "Review its target separately.")
    try:
        data = objects.blob(entry["sha"])
    except _ERRORS:
        return verify.unavailable(name, "Missing, oversized or unverified Git blob.",
                                  "Check local objects, the 2 MiB file limit and the 32 MiB read budget.")
    return verify.check_input(name, data, calls)


def _patch(name, before, after, objects):
    """Spend only the unused read budget. A missing diff does not change the verdict."""
    data = objects.context.get(after["sha"])
    if after["mode"] not in _REGULAR or data is None:
        return None
    previous = None
    if before is not None:
        if before["mode"] not in _REGULAR or before["size"] > review_diff.MAX_BLOB:
            return None
        previous = objects.read_many([before["sha"]]).get(before["sha"])
        if previous is None:
            return None
    try:
        old = previous.decode("utf-8") if previous is not None else None
        return review_diff.unified_patch(old, data.decode("utf-8"), name)
    except ValueError:
        return None


def _describe(name, before, after, objects):
    patch = None
    if after is None:
        status = "removed"
    elif (before and before["mode"] in _REGULAR and after["mode"] in _REGULAR
          and before["sha"] == after["sha"]):
        status = "mode"
    else:
        status = "added" if before is None else "modified"
        patch = _patch(name, before, after, objects)
    return dict(status=status, **change_explain.explain(name, status, patch))


def compare(base, head):
    same_ref = base == head
    base = _commit(base)
    head = base if same_ref else _commit(head)
    old = _tree(base)
    new = old if head == base else _tree(head)
    objects = _Objects({base: old, head: new})
    # A large deletion or directory move should not crowd live files out of the scan.
    changed = sorted(name for name in new if old.get(name) != new[name])
    changed.extend(sorted(old.keys() - new.keys()))
    calls = verify.ReviewInputs()
    files = [_review(name, new.get(name), objects, calls) for name in changed[:MAX_FILES]]
    context = pr_context.run(objects.get, objects.read_many, head, base, None, files, calls)
    # Callers and examples must always take priority over optional diff details.
    for item in files:
        name = item["file"]
        item["change"] = _describe(name, old.get(name), new.get(name), objects)
    unscanned = len(changed) - len(files)
    removed = sum(item["status"] == "removed" for item in files)
    missing = sum(item["status"] == "incomplete" for item in files)
    total = sum(len(item["findings"]) for item in files)
    limited = bool(removed or context["limited"] or context["removed_examples"]
                   or context.get("typescript", {}).get("limited")
                   or any(r.get("level") or r.get("duplicates_limited") or r.get("calls_limited") for r in files))
    if missing or unscanned or context.get("error"):
        status = "incomplete"
    elif total:
        status = "findings"
    elif not files:
        status = "unchanged"
    else:
        status = "limited" if limited else "passed"
    return {"base": base, "head": head, "status": status, "limited": limited, "context": context,
            "files": files, "removed": removed, "unscanned": unscanned,
            "incomplete_count": missing, "finding_count": total}


def _display_change(label, change, overview=None):
    location = f' at line {change["line"]}' if "line" in change else ""
    counts = f' (+{change["added"]}/-{change["removed"]})' if "added" in change else ""
    if overview and change_explain.repeats_overview(change, overview):
        print(f'  {label}{counts}')
        return
    print(f'  {label}{location}{counts} · {change["summary"]}')
    print(f'  Suggested check · {change["check"]}')


def _display(report):
    print(f'Local comparison · {report["base"][:12]} to {report["head"][:12]} · {report["status"]}')
    for item in report["files"]:
        if item["status"] == "removed":
            print(f'{json.dumps(item["file"])}  removed')
        else:
            verify.display(item)
        change = item["change"]
        _display_change("What changed", change)
        sections = change.get("sections", [])
        for index, part in enumerate(sections, 1):
            _display_change(change_explain.hunk_label(index, part), part, change)
        if change.get("sections_omitted"):
            print(f'  Showing {len(sections)} of {change["hunks"]} hunks. Inspect the rest in the diff.')
    context = report["context"]
    for language, counts in [("Python", context), ("TypeScript", context.get("typescript", {}))]:
        if counts.get("eligible") or counts.get("calls"):
            print(f'{language} context · {counts["read"]}/{counts["eligible"]} files · {counts["calls"]} calls')
    print(f'{context["assertions"]} assertions compared · {context["examples"]} examples checked · '
          f'{context["removed_examples"]} examples removed')
    for path in context.get("unparsed", []):
        print(f'{json.dumps(path)}  Python context could not be parsed for call checks.')
    if context.get("error"):
        print(context["error"])
    if report["limited"]:
        print("Limited checks. Review omitted context, basic checks and deletions manually.")
    print(f'{len(report["files"])} paths · {report["finding_count"]} findings · '
          f'{report["incomplete_count"]} incomplete · {report["unscanned"]} skipped')


def main(argv=None):
    parser = argparse.ArgumentParser(prog="slop-code compare", description=__doc__,
                                     epilog="Requires local SHA-1 Git objects and Git with --no-lazy-fetch.")
    parser.add_argument("--base", required=True, metavar="REV")
    parser.add_argument("--head", required=True, metavar="REV")
    parser.add_argument("--against", metavar="REV", help="Compare a second PR head against the same base.")
    parser.add_argument("--json", action="store_true", help="Output one report without source excerpts.")
    args = parser.parse_args(argv)
    if args.against is not None:
        from . import compare_pair
        return compare_pair.main(args.base, args.head, args.against, args.json)
    try:
        report = compare(args.base, args.head)
    except _ERRORS:
        error = ("Cannot resolve both local commits and trees. Check refs for ambiguity, missing objects, "
                 "the 100,000-path tree limit and Git support for --no-lazy-fetch.")
        print(json.dumps({"status": "incomplete", "error": error}) if args.json else error)
        return 2
    if args.json:
        print(json.dumps(report))
    else:
        _display(report)
    return {"incomplete": 2, "findings": 1}.get(report["status"], 0)
