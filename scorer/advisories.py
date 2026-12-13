# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review published advisories for Anti-Slop's tested tools. Offline until --refresh."""
import argparse
import http.client
import json
import re
from contextlib import closing
from datetime import datetime, timezone
from urllib.parse import urlencode

from .ai_transport import invalid_number, unique_fields

# Public versions only. Never infer packages or endpoints from the caller's project.
PINS = (
    ("PyPI", "ruff", "0.17.7"),
    ("PyPI", "ast-grep-py", "0.51.4"),
    ("npm", "oxlint", "1.97.0"),
    ("npm", "playwright-core", "1.62.1"),
    ("PyPI", "coverage", "7.10.7"),
    ("npm", "@trazum/cli", "3.0.6"),
)
_LIMIT = 1024 * 1024
_ERRORS = (ValueError, RecursionError, OSError, http.client.HTTPException)


def _request(host, path, body=None):
    """Fixed HTTPS endpoints only. No credentials, redirects or response text in errors."""
    headers = {"User-Agent": "anti-slop-maintenance", "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    with closing(http.client.HTTPSConnection(host, timeout=10)) as conn:
        conn.set_debuglevel(0)
        conn.request("GET" if body is None else "POST", path, body, headers)
        reply = conn.getresponse()
        size = reply.getheader("Content-Length")
        encoding = reply.getheader("Transfer-Encoding")
        if (reply.status != 200 or encoding is not None and (size is not None or encoding.lower() != "chunked") or reply.getheader("Content-Range") is not None
                or 'rel="next"' in (reply.getheader("Link") or "")):
            raise ValueError
        data = reply.read(_LIMIT + 1)
        if len(data) > _LIMIT or (size is not None and size != str(len(data))):
            raise ValueError
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique_fields, parse_constant=invalid_number)


def _ids(items, key):
    if not isinstance(items, list):
        raise ValueError
    found = set()
    for item in items:
        identifier = item.get(key) if isinstance(item, dict) else None
        if not isinstance(identifier, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{1,95}", identifier):
            raise ValueError
        found.add(identifier)
    return sorted(found)


def _osv():
    queries = [{"package": {"ecosystem": system, "name": name}, "version": version}
               for system, name, version in PINS]
    raw = _request("api.osv.dev", "/v1/querybatch", {"queries": queries})
    rows = raw.get("results") if isinstance(raw, dict) and set(raw) == {"results"} else None
    if not isinstance(rows, list) or len(rows) != len(PINS):
        raise ValueError
    results = []
    for row in rows:
        # OSV represents an empty result as {}. Never accept a partial page as complete.
        if not isinstance(row, dict) or set(row) - {"vulns", "next_page_token"} or row.get("next_page_token", "") != "":
            raise ValueError
        results.append(_ids(row.get("vulns", []), "id"))
    return results


def _github(system, name, version):
    params = urlencode({"ecosystem": "pip" if system == "PyPI" else "npm",
                        "affects": f"{name}@{version}", "type": "reviewed",
                        "is_withdrawn": "false", "per_page": 100})
    return _ids(_request("api.github.com", "/advisories?" + params), "ghsa_id")


def report(refresh):
    rows = [dict(ecosystem=system, name=name, version=version) for system, name, version in PINS]
    if not refresh:
        return {"status": "preview", "tools": rows}
    checked = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        osv = _osv()
    except _ERRORS:
        osv = [None] * len(PINS)
    incomplete = False
    matched = False
    for i, pin in enumerate(PINS):
        try:
            github = _github(*pin)
        except _ERRORS:
            github = None
        rows[i].update(osv=osv[i], github=github)
        incomplete |= github is None or osv[i] is None
        matched |= bool(github or osv[i])
    return {"status": "incomplete" if incomplete else "review" if matched else "no_matches",
            "checked_at": checked, "tools": rows}


def _show(result):
    print("Anti-Slop · public tool versions · " + result["status"])
    if "checked_at" in result:
        print(result["checked_at"] + " UTC · reviewed GitHub advisories and OSV")
    else:
        print("Offline preview. Use --refresh to send these public package names and versions to OSV and GitHub.")
    for item in result["tools"]:
        print(f'- {item["ecosystem"]} {item["name"]} {item["version"]}')
        seen = set()
        for source, url in (("github", "https://github.com/advisories/"), ("osv", "https://osv.dev/vulnerability/")):
            if source not in item:
                continue
            if item[source] is None:
                print(f"  - {source} unavailable or incomplete. Retry before relying on this result.")
                continue
            for identifier in item[source]:
                if identifier not in seen:
                    print("  - " + url + identifier)
                    seen.add(identifier)
    print("Scope covers the versions above only. Check affected versions and fixes before upgrading. Rerun tests.")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="slop-code advisories", description=__doc__, allow_abbrev=False)
    parser.add_argument("--refresh", action="store_true", help="Check public versions against OSV and GitHub.")
    parser.add_argument("--json", action="store_true", help="Print source-specific results. Null means incomplete.")
    args = parser.parse_args(argv)
    result = report(args.refresh)
    if args.json:
        print(json.dumps(result))
    else:
        _show(result)
    return {"preview": 0, "no_matches": 0, "review": 1, "incomplete": 2}[result["status"]]
