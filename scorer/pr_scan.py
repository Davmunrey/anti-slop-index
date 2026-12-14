# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review changed blobs from an open pull request without checking out its branch."""
import base64
from functools import partial
from http.client import HTTPException
from io import StringIO
import re
import time

from . import change_explain, impact, pr_baseline, verify

_SHA = re.compile(r"[0-9a-f]{40}")
_HUNK = re.compile(r"@@ -([0-9]{1,9})(?:,([0-9]{1,9}))? \+([0-9]{1,9})(?:,([0-9]{1,9}))? @@(?: .*)?\r?")
API_FILE_LIMIT = 3000
PAGE_SIZE = 100


def _snapshot(data):
    if not isinstance(data, dict) or data.get("state") != "open":
        raise ValueError("Expected an open pull request.")
    head = data.get("head")
    sha = head.get("sha") if isinstance(head, dict) else None
    count = data.get("changed_files")
    if not isinstance(sha, str) or not _SHA.fullmatch(sha) or type(count) is not int or count < 0:
        raise ValueError("Invalid pull request metadata.")
    return sha, count


def _base(data):
    base = data.get("base")
    sha = base.get("sha") if isinstance(base, dict) else None
    if not isinstance(sha, str) or not _SHA.fullmatch(sha):
        raise ValueError("Invalid pull request base.")
    return sha


def _decode_blob(blob, sha):
    """Distinguish a missing API response from an inconsistent one."""
    if not isinstance(blob, dict) or blob.get("sha", sha) != sha:
        raise ValueError
    size = blob.get("size")
    if size is not None:
        if type(size) is not int or size < 0:
            raise ValueError
        if size > verify.LIMIT:
            raise OverflowError

    content = blob.get("content")
    if blob.get("encoding") != "base64" or not isinstance(content, str) or blob.get("truncated"):
        raise ValueError
    encoded = content.replace("\n", "").replace("\r", "")
    if len(encoded) > 4 * ((verify.LIMIT + 2) // 3):
        raise OverflowError
    data = base64.b64decode(encoded, validate=True)
    if len(data) > verify.LIMIT:
        raise OverflowError
    if size is not None and size != len(data):
        raise ValueError
    return data


def _review_blob(get, filename, sha, read_large, calls, keep):
    def unreadable():
        return verify.unavailable(filename, "Cannot read the complete source file.",
                                  "Retry the review or check this file locally.")

    if not isinstance(sha, str) or not _SHA.fullmatch(sha):
        return unreadable()
    try:
        blob = get(f"git/blobs/{sha}")
        try:
            data = _decode_blob(blob, sha)
        except ValueError:
            # A response with inconsistent metadata cannot identify a trustworthy blob.
            return unreadable()
    except (OSError, ValueError, HTTPException, OverflowError) as error:
        if read_large is not None:
            return read_large(filename, sha)
        if isinstance(error, OverflowError):
            return verify.unavailable(filename, "File exceeds 2 MiB.", "Run the native checker directly on this file.")
        return unreadable()
    keep(data)  # The caller may compare unchanged lines with the base.
    return verify.check_input(filename, data, calls)


def _added_lines(entry, candidates):
    """GitHub includes context lines. The CLI's parse_diff expects git diff -U0."""
    patch = entry.get("patch")
    additions, deletions = entry.get("additions"), entry.get("deletions")
    if not isinstance(patch, str) or not patch or entry.get("truncated"):
        return None
    if type(additions) is not int or type(deletions) is not int:
        return None

    # A patch can add many lines. Retain only the candidate line numbers.
    added = set()
    inserted = deleted = 0
    old = new = old_end = new_end = 0
    hunk_start = None
    after_line = False
    for raw in StringIO(patch):
        line = raw.removesuffix("\n")
        if line.startswith("@@"):
            header = _HUNK.fullmatch(line)
            if not header or old != old_end or new != new_end or hunk_start == inserted + deleted:
                return None
            # A context-only hunk contains no change and cannot be a complete diff.
            hunk_start = inserted + deleted
            # A zero-length range starts after the named line. Other ranges start on it.
            before, after = int(header[2] or 1), int(header[4] or 1)
            left = int(header[1]) - int(before > 0)
            right = int(header[3]) - int(after > 0)
            if left < old or left - old != right - new or not (before or after):
                return None
            old, new = left, right
            old_end, new_end = old + before, new + after
            after_line = False
        elif line.rstrip("\r") == r"\ No newline at end of file" and after_line:
            after_line = False
        elif line.startswith((" ", "-", "+")):
            after_line = True
            if line[0] != "+":
                old += 1
            if line[0] != "-":
                new += 1
            if old > old_end or new > new_end:
                return None
            if line[0] == "+":
                inserted += 1
                if new in candidates:
                    added.add(new)
            elif line[0] == "-":
                deleted += 1
        else:
            return None

    if old != old_end or new != new_end or hunk_start == inserted + deleted:
        return None
    if inserted != additions or deleted != deletions:
        return None
    return added


def _changes(get, path, count, read_many=None, deadline=None):
    """Retry oversized pages at smaller sizes, preserving the absolute file offset."""
    seen = set()
    size = PAGE_SIZE
    while len(seen) < API_FILE_LIMIT:
        if deadline is not None and time.monotonic() >= deadline:
            return
        number = len(seen) // size + 1
        query = f"{path}/files?per_page={size}"
        if number > 1:
            query += f"&page={number}"
        try:
            page = get(query)
        except OverflowError:
            if size == 1:
                return
            size //= 10
            continue
        except (OSError, ValueError, HTTPException):
            # Keep completed reviews. The caller accounts for the missing remainder.
            return
        if not isinstance(page, list) or len(page) > min(count - len(seen), size):
            raise ValueError("Invalid pull request file list.")
        for entry in page:
            filename = entry.get("filename") if isinstance(entry, dict) else None
            if not isinstance(filename, str) or not filename or filename in seen:
                raise ValueError("Invalid changed filename.")
            if entry.get("status") not in ("added", "removed", "modified", "renamed", "copied", "changed", "unchanged"):
                raise ValueError("Invalid changed file status.")
            seen.add(filename)
        for start in range(0, len(page), 20):
            group = page[start:start + 20]
            cached = {}
            if read_many and count >= 10:
                ids = list(dict.fromkeys(e["sha"] for e in group if e["status"] != "removed"
                                         and isinstance(e.get("sha"), str) and _SHA.fullmatch(e["sha"])))
                if ids:
                    cached = read_many(ids)
            for entry in group:
                if deadline is not None and time.monotonic() >= deadline:
                    return
                sha = entry.get("sha")
                yield entry, cached.get(sha) if isinstance(sha, str) else None
        if len(page) < size or len(seen) == count:
            return


def _scope_context(files, patches):
    """Classify late diagnostics using only validated patches from this scan."""
    for report in files:
        extra = [i for i in report["findings"] if i.get("scope", "unknown") == "unknown"]
        if extra and report["file"] in patches:
            patch = patches[report["file"]]
            candidates = {i["line"] for i in extra}
            lines = candidates if patch["status"] == "added" else _added_lines(patch, candidates)
            if lines is not None:
                for issue in extra:
                    issue["scope"] = "changed" if issue["line"] in lines else "context"


def _describe(entry):
    """Use a patch only if its hunk ranges and totals agree with GitHub."""
    patch = entry.get("patch")
    if (not isinstance(patch, str) or len(patch) > change_explain.MAX_PATCH
            or _added_lines(entry, ()) is None):
        patch = None
    status = entry["status"]
    return dict(status=status, **change_explain.explain(entry["filename"], status, patch))


def scan(get, number, read_large=None, read_many=None, deadline=None, expected=None, calls=None, with_context=False):
    """Use a repository-relative REST reader. Discard results if the PR changes during review."""
    if type(number) is not int or number < 1:
        raise ValueError("Expected a positive pull request number.")
    path = f"pulls/{number}"
    initial = get(path)
    sha, count = _snapshot(initial)
    base = _base(initial) if with_context else None
    if expected is not None and sha != expected:
        raise ValueError("This event refers to a different pull request revision.")
    calls = calls or verify.ReviewInputs()
    files = []
    removed = 0
    patches = {}
    renamed = set()
    # Digests of unchanged lines with findings, never their text. See pr_baseline.
    pending = []
    remaining = 2 * 1024 * 1024
    for entry, data in _changes(get, path, count, read_many, deadline):
        filename = entry["filename"]
        held = [data] if data is not None else []
        if entry.get("status") == "removed":
            removed += 1
            report = dict(file=filename, tool="deletion", status="removed", findings=[])
        else:
            # Scope the selector to this one read, including batch and raw fallbacks.
            # Release the callback before advancing to a different patch.
            if entry["status"] != "added" and filename.lower().endswith(tuple(verify.TOOLS)):
                calls.select_added = partial(_added_lines, entry)
            try:
                report = (verify.check_input(filename, data, calls) if data is not None else
                          _review_blob(get, filename, entry.get("sha"), read_large, calls, held.append))
            finally:
                calls.select_added = None
        if base:
            report["change"] = _describe(entry)
            previous = entry.get("previous_filename")
            if entry["status"] == "renamed" and isinstance(previous, str) and previous.endswith(impact.MODULES):
                renamed.add(previous)
        files.append(report)
        if entry["status"] == "removed":
            continue
        if base and (filename.endswith(verify.business.SUFFIXES) or filename == verify.business.MANIFEST):
            if entry["status"] == "added":
                patches[filename] = {"status": "added"}
            elif isinstance(entry.get("patch"), str) and len(entry["patch"]) <= remaining:
                remaining -= len(entry["patch"])
                patches[filename] = {k: entry.get(k) for k in ("status", "patch", "additions", "deletions", "truncated")}
        candidates = calls.lines(filename)
        diagnostics = report["findings"] + report.get("advice", [])
        # Duplicates.finish attaches these same objects once all files have been read.
        if isinstance(calls, verify.ReviewInputs):
            diagnostics.extend(calls.duplicates.advice.get(filename, ()))
        if diagnostics or candidates:
            candidates.update(i["line"] for i in diagnostics)
            lines = candidates if entry["status"] == "added" else _added_lines(entry, candidates)
            calls.changes[filename] = lines
            for issue in diagnostics:
                issue["scope"] = "unknown" if lines is None else (
                    "changed" if issue["line"] in lines else "context")
        if base and held:
            claim = pr_baseline.candidates(entry, held[0], report["findings"])
            if claim:
                pending.append(claim)

    result = {"sha": sha, "files": files, "removed": removed, "unscanned": count - len(files)}
    if base:
        from .pr_context import run
        roots = {item["file"] for item in files if item["file"].endswith(impact.MODULES)}
        trees = {}

        def importers(old, new, read, reserved):
            trees["base"] = old
            names = roots | (renamed - new.keys())
            graph = impact.review(old, new, names, read, result["unscanned"], reserved)
            if graph is not None:
                result["impact"] = graph

        result["base"] = base
        result["context"] = run(get, read_many, sha, base, deadline, files, calls,
                                on_snapshots=importers if roots or renamed else None)
        _scope_context(files, patches)
        # Only findings from the per-file check can match. Late cross-file findings keep blocking.
        _, unproven = pr_baseline.compare(get, read_many, base, pending, deadline, trees.get("base"))
        if unproven:
            result["baseline"] = {"unproven": dict(unproven)}
    else:
        calls.finish(files)
    final = get(path)
    if _snapshot(final) != (sha, count) or (base and _base(final) != base):
        raise ValueError("Pull request changed during review. Retry on the current revision.")
    return result
