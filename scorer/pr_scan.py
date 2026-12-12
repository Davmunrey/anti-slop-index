# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review changed blobs from an open pull request without checking out its branch."""
import base64
from pathlib import Path, PurePosixPath
import re
import tempfile

from . import verify

_SHA = re.compile(r"[0-9a-f]{40}")
MAX_FILES = 25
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


def _review_blob(get, filename, suffix, sha):
    def incomplete(reason, action):
        return {"file": filename, "tool": verify.TOOLS[suffix], "status": "incomplete",
                "findings": [], "reason": reason, "next_step": action}

    def oversized():
        return incomplete("File exceeds 2 MiB.", "Run the native checker directly on this file.")

    try:
        if not isinstance(sha, str) or not _SHA.fullmatch(sha):
            raise ValueError
        blob = get(f"git/blobs/{sha}")
        if not isinstance(blob, dict) or blob.get("sha", sha) != sha:
            raise ValueError
        size = blob.get("size")
        if size is not None:
            if type(size) is not int or size < 0:
                raise ValueError
            if size > verify.LIMIT:
                return oversized()

        content = blob.get("content")
        if blob.get("encoding") != "base64" or not isinstance(content, str) or blob.get("truncated"):
            raise ValueError
        encoded = content.replace("\n", "").replace("\r", "")
        if len(encoded) > 4 * ((verify.LIMIT + 2) // 3):
            return oversized()
        data = base64.b64decode(encoded, validate=True)
        if len(data) > verify.LIMIT:
            return oversized()
        if size is not None and size != len(data):
            raise ValueError

        # The PR path is a display label. Only a supported suffix enters the temporary directory.
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / ("input" + suffix)
            target.write_bytes(data)
            return dict(verify.review(str(target)), file=filename)
    except OverflowError:
        return oversized()
    except (OSError, ValueError):
        return incomplete("Cannot read the complete source file.",
                          "Retry the review or check this file locally.")


def scan(get, number):
    """Use a repository-relative REST reader. Discard results if the PR changes during review."""
    if type(number) is not int or number < 1:
        raise ValueError("Expected a positive pull request number.")
    path = f"pulls/{number}"
    sha, count = _snapshot(get(path))
    page = get(f"{path}/files?per_page={PAGE_SIZE}")
    if not isinstance(page, list) or len(page) > min(count, PAGE_SIZE):
        raise ValueError("Invalid pull request file list.")

    result = {"sha": sha, "files": [], "removed": 0, "unsupported": 0, "unscanned": count - len(page)}
    seen = set()
    for entry in page:
        filename = entry.get("filename") if isinstance(entry, dict) else None
        if not isinstance(filename, str) or not filename or filename in seen:
            raise ValueError("Invalid changed filename.")
        seen.add(filename)
        suffix = PurePosixPath(filename).suffix.lower()
        if entry.get("status") == "removed":
            result["removed"] += 1
        elif suffix not in verify.TOOLS:
            result["unsupported"] += 1
        elif len(result["files"]) >= MAX_FILES:
            result["unscanned"] += 1
        else:
            result["files"].append(_review_blob(get, filename, suffix, entry.get("sha")))

    if _snapshot(get(path)) != (sha, count):
        raise ValueError("Pull request changed during review. Retry on the current revision.")
    return result
