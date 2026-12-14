# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Prove that a finding on an unchanged line was already in the base version.

Only per-file checks are repeated on the base. A finding from a cross-file check,
a failed read or any doubt about line numbers keeps blocking. Reports never keep
source text: lines are compared by digest.
"""
from collections import Counter
import hashlib
import time

from . import pr_tree, verify
from .pr_batch import BATCH_SIZE

MAX_FILES = 64
MAX_BYTES = 8 * 1024 * 1024
_ERRORS = pr_tree._READ_ERRORS


def _expired(deadline):
    return deadline is not None and time.monotonic() >= deadline


def line_keys(data, lines):
    """Digest the requested lines as Git numbers them, without surrounding whitespace.

    Return None if a linter could number the lines differently, for example after a
    lone carriage return or a Unicode line separator.
    """
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None
    rows = text.split("\n")
    if rows[-1] == "":
        rows.pop()
    if len(text.splitlines()) != len(rows):
        return None
    return {n: hashlib.sha256(rows[n - 1].strip().encode("utf-8", "surrogatepass")).digest()
            for n in lines if type(n) is int and 1 <= n <= len(rows)}


def candidates(entry, data, findings):
    """Keep a digest for each finding on an unchanged line of a modified or renamed file."""
    status = entry.get("status")
    if status not in ("modified", "renamed"):
        return None
    path = entry.get("previous_filename") if status == "renamed" else entry.get("filename")
    issues = [issue for issue in findings if issue.get("scope") == "context"]
    if not issues or not pr_tree._path(path):
        return None
    keys = line_keys(data, {issue["line"] for issue in issues})
    claims = [(issue, keys[issue["line"]]) for issue in issues if keys and issue["line"] in keys]
    return (entry["filename"], path, claims) if claims else None


def _rest(get, sha):
    from .pr_scan import _decode_blob  # The scan imports this module.

    try:
        return _decode_blob(get(f"git/blobs/{sha}"), sha)
    except _ERRORS:
        return None


def _read(get, read_many, sizes, deadline):
    """Accept only exact text blobs. Each missing batch entry gets one individual request.

    Return the blobs found and the ids that were not read because the deadline had passed.
    """
    found, late = {}, set()
    ids = sorted(sizes)
    for start in range(0, len(ids), BATCH_SIZE):
        group = ids[start:start + BATCH_SIZE]
        if _expired(deadline):
            late.update(ids[start:])
            break
        try:
            batch = read_many(group) if read_many else {}
        except _ERRORS:
            batch = {}
        for sha in group:
            data = batch.get(sha) if isinstance(batch, dict) else None
            if not pr_tree._matches(data, sha, sizes[sha]):
                if _expired(deadline):
                    late.add(sha)
                    continue
                data = _rest(get, sha)
            if pr_tree._matches(data, sha, sizes[sha]):
                found[sha] = data
    return found, late


def _base_findings(name, data):
    """Run the same per-file check under the head path. Any failure proves nothing."""
    try:
        report = verify.check_input(name, data, verify.ReviewInputs())
    except Exception:  # A crash on the base must not hide a head finding.
        return None
    if report["status"] == "incomplete" or report.get("level") in ("partial", "binary"):
        return None
    keys = line_keys(data, {issue["line"] for issue in report["findings"]})
    if keys is None:
        return None
    return Counter((issue["rule"], keys[issue["line"]]) for issue in report["findings"]
                   if issue["line"] in keys)


def match(claims, found):
    """Pair each claim with at most one base finding of the same rule and line text."""
    marked = 0
    for issue, key in claims:
        pair = (issue["rule"], key)
        if issue.get("scope") == "context" and found[pair] > 0:
            found[pair] -= 1
            issue["preexisting"] = True
            marked += 1
    return marked


def compare(get, read_many, commit, pending, deadline=None, tree=None):
    """Label findings that the base version proves were already there.

    Return how many were marked, and a Counter of files that could not be compared, by reason:
    time, read, limit or check. Those files keep blocking on their findings outside the edits.
    """
    unproven = Counter()
    if not pending:
        return 0, unproven
    if tree is None:
        if _expired(deadline):
            unproven["time"] = len(pending)
            return 0, unproven
        try:
            tree = pr_tree.read_tree(get, commit)
        except _ERRORS:
            unproven["read"] = len(pending)
            return 0, unproven
    selected = []
    budget = MAX_BYTES
    unproven["limit"] = max(0, len(pending) - MAX_FILES)
    for name, path, claims in pending[:MAX_FILES]:
        pair = tree.get(path)
        if pair is None:
            unproven["read"] += 1
        elif pair[1] <= min(verify.LIMIT, budget):
            budget -= pair[1]
            selected.append((name, pair, claims))
        else:
            unproven["limit"] += 1
    blobs, late = _read(get, read_many, dict(pair for _, pair, _ in selected), deadline)
    marked = 0
    for name, (sha, _), claims in selected:
        if sha not in blobs:
            # Judge by when the read stopped, not by the clock now: a later base check can take a while.
            unproven["time" if sha in late else "read"] += 1
            continue
        found = _base_findings(name, blobs[sha])
        if found is None:
            unproven["check"] += 1
        else:
            marked += match(claims, found)
    return marked, +unproven


def mark(get, read_many, commit, pending, deadline=None, tree=None):
    """Label findings that the base version proves were already there. Return how many."""
    return compare(get, read_many, commit, pending, deadline, tree)[0]
