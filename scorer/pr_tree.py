# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Read a bounded selection of text files from an immutable GitHub tree."""
import base64
import hashlib
from http.client import HTTPException
import re
import time

from .pr_batch import BATCH_SIZE

MAX_BLOB_BYTES = 128 * 1024
MAX_PATHS = 100
_READ_ERRORS = (OSError, ValueError, OverflowError, HTTPException, RecursionError)


def _oid(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{40}", value)


def _path(value):
    return (isinstance(value, str) and "\x00" not in value and "\\" not in value
            and not re.match("[A-Za-z]:", value) and all(part not in ("", ".", "..") for part in value.split("/")))


def read_tree(get, commit_sha: str) -> dict[str, tuple[str, int]]:
    """Accept only a complete tree. Never follow links, submodules or response URLs."""
    if not _oid(commit_sha):
        raise ValueError("Invalid commit identifier.")
    response = get(f"git/trees/{commit_sha}?recursive=1")
    if (not isinstance(response, dict) or response.get("truncated") is not False
            or not isinstance(response.get("tree"), list) or len(response["tree"]) > 100_000
            or ("sha" in response and not _oid(response["sha"]))):
        raise ValueError("Incomplete or invalid repository tree.")
    files = {}
    seen = set()
    for entry in response["tree"]:
        if not isinstance(entry, dict) or not _path(entry.get("path")) or not _oid(entry.get("sha")):
            raise ValueError("Invalid repository tree entry.")
        path = entry["path"]
        if path in seen:
            raise ValueError("Duplicate repository tree path.")
        seen.add(path)
        kind = (entry.get("type"), entry.get("mode"))
        if kind in (("tree", "040000"), ("commit", "160000"), ("blob", "120000")):
            continue
        size = entry.get("size")
        if kind not in (("blob", "100644"), ("blob", "100755")) or type(size) is not int or size < 0:
            raise ValueError("Invalid repository blob metadata.")
        files[path] = (entry["sha"], size)
    return files


def _rest(get, sha, size):
    blob = get(f"git/blobs/{sha}")
    if (not isinstance(blob, dict) or blob.get("sha") != sha or blob.get("encoding") != "base64"
            or blob.get("truncated", False) is not False
            or type(blob.get("size")) is not int or blob["size"] != size):
        return None
    content = blob.get("content")
    if not isinstance(content, str) or len(content) > 2 * MAX_BLOB_BYTES:
        return None
    encoded = content.replace("\n", "").replace("\r", "")
    if len(encoded) != 4 * ((size + 2) // 3):
        return None
    return base64.b64decode(encoded, validate=True)


def _matches(data, sha, size):
    if (not isinstance(data, bytes) or len(data) != size or b"\0" in data
            or data.startswith(b"version https://git-lfs.github.com/spec/v1")):
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    # Compare Git object identities over the exact bytes, including any BOM and CRLF.
    digest = hashlib.new("sha1", b"blob %d\0" % size + data, usedforsecurity=False)
    return digest.hexdigest() == sha


def read_blobs(get, read_many, entries: dict[str, tuple[str, int]], deadline=None) -> dict[str, bytes]:
    """Omit unreadable objects. Make at most one individual request per distinct ID."""
    if not isinstance(entries, dict) or len(entries) > MAX_PATHS:
        raise ValueError("Invalid or oversized blob selection.")
    wanted = {}
    for path, pair in entries.items():
        if not _path(path) or not isinstance(pair, tuple) or len(pair) != 2:
            continue
        sha, size = pair
        if _oid(sha) and type(size) is int and 0 <= size <= MAX_BLOB_BYTES:
            wanted[path] = (sha, size)
    sizes = dict(wanted.values())
    ids = list(sizes)
    verified = {}
    for start in range(0, len(ids), BATCH_SIZE):
        if deadline is not None and time.monotonic() >= deadline:
            break
        group = ids[start:start + BATCH_SIZE]
        try:
            batch = read_many(group) if read_many else {}
        except _READ_ERRORS:
            batch = {}
        for sha in group:
            data = batch.get(sha) if isinstance(batch, dict) else None
            if _matches(data, sha, sizes[sha]):
                verified[sha] = data
            elif deadline is None or time.monotonic() < deadline:
                try:
                    data = _rest(get, sha, sizes[sha])
                except _READ_ERRORS:
                    continue
                if _matches(data, sha, sizes[sha]):
                    verified[sha] = data
    return {path: verified[sha] for path, (sha, size) in wanted.items()
            if sha in verified and len(verified[sha]) == size}
