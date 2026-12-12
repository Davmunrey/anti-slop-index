# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Fetch small GitHub text blobs together. The caller retries omissions individually."""
import hashlib
import http.client
import json
import os
import re

from . import verify

BATCH_SIZE = 20
MAX_BYTES = 8 * 1024 * 1024
_REPO = re.compile(r"([a-zA-Z0-9-]+)/(?!\.\.?$)([a-zA-Z0-9_.-]+)")
_OID = re.compile(r"[0-9a-f]{40}")


def _fetch(shas, owner, name, token):
    # Only validated hex IDs appear in the query. No branch names or paths.
    fields = "\n".join(
        f'b{i}: object(oid: "{sha}") {{ ... on Blob {{ oid byteSize isBinary isTruncated text }} }}'
        for i, sha in enumerate(shas)
    )
    query = ("query ReadBlobs($owner: String!, $name: String!) { "
             "repository(owner: $owner, name: $name) { " + fields + " } }")
    body = json.dumps({"query": query, "variables": {"owner": owner, "name": name}})
    headers = {"Authorization": "Bearer " + token, "User-Agent": "anti-slop-review",
               "Content-Type": "application/json", "Accept": "application/json"}
    conn = http.client.HTTPSConnection("api.github.com", timeout=20)
    try:
        conn.request("POST", "/graphql", body, headers)
        reply = conn.getresponse()
        if reply.status != 200:
            return {}
        raw = reply.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            return {}
        response = json.loads(raw.decode("utf-8"))
    finally:
        conn.close()
    # GraphQL can supply valid data alongside errors for other aliases.
    data = response.get("data") if isinstance(response, dict) else None
    return data.get("repository") if isinstance(data, dict) else None


def _verified(blob, sha):
    if (not isinstance(blob, dict) or blob.get("oid") != sha
            or blob.get("isBinary") is not False or blob.get("isTruncated") is not False):
        return None
    size, text = blob.get("byteSize"), blob.get("text")
    if (type(size) is not int or not 0 <= size <= verify.LIMIT
            or not isinstance(text, str) or len(text) > size or "\0" in text):
        return None
    try:
        content = text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    if len(content) != size:
        return None
    # Match the Git object header as well as the original bytes, including BOM and CRLF.
    oid = hashlib.new("sha1", b"blob %d\0" % size + content, usedforsecurity=False)
    return content if oid.hexdigest() == sha else None


def read_texts(shas: list) -> dict:
    """Return only exact Git blob bytes, keyed by their requested object IDs."""
    if (not isinstance(shas, list) or not 1 <= len(shas) <= BATCH_SIZE
            or any(not isinstance(sha, str) or not _OID.fullmatch(sha) for sha in shas)
            or len(set(shas)) != len(shas)):
        return {}
    repo = _REPO.fullmatch(os.environ.get("GITHUB_REPOSITORY", ""))
    token = os.environ.get("GH_TOKEN", "")
    if not repo or not re.fullmatch(r"[!-~]+", token):
        return {}
    try:
        blobs = _fetch(shas, repo[1], repo[2], token)
        if not isinstance(blobs, dict):
            return {}
        verified = {}
        for i, sha in enumerate(shas):
            content = _verified(blobs.get(f"b{i}"), sha)
            if content is not None:
                verified[sha] = content
        return verified
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        return {}
