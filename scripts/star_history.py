#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Collect one public GitHub star count per catalog repository and UTC date."""
import argparse
from datetime import date, datetime, timedelta, timezone
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError

if __package__:
    from .common import github_get, load_entries
else:
    from common import github_get, load_entries

KEEP_DAYS = 60
MAX_BYTES = 4 * 1024 * 1024
MAX_REPOS = 4096
_REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.{1,2}$)[A-Za-z0-9_.-]{1,100}")


def _today():
    return datetime.now(timezone.utc).date()


def _unique(pairs):
    data = dict(pairs)
    if len(pairs) != len(data):
        raise ValueError("Duplicate JSON field.")
    return data


def _catalog(repos):
    names = {}
    for repo in repos:
        if not isinstance(repo, str) or not _REPO.fullmatch(repo):
            raise ValueError("Invalid GitHub repository name.")
        names.setdefault(repo.lower(), repo)
    if not 1 <= len(names) <= MAX_REPOS:
        raise ValueError("Invalid repository count.")
    return names


def _count(value):
    return type(value) is int and 0 <= value <= 2**31 - 1


def _validated(history):
    """Validate the entire prior snapshot as data, including dates we will drop."""
    if not isinstance(history, dict) or not 1 <= len(history) <= KEEP_DAYS:
        raise ValueError("Expected a bounded set of dated GitHub measurements.")
    result = {}
    for stamp, readings in history.items():
        if (not isinstance(stamp, str) or stamp < "2008-01-01" or date.fromisoformat(stamp).isoformat() != stamp
                or not isinstance(readings, dict) or len(_catalog(readings)) != len(readings)
                or not all(_count(n) for n in readings.values())):
            raise ValueError("Invalid daily GitHub measurements.")
        result[stamp] = {repo.lower(): n for repo, n in readings.items()}
    return result


def analytics(history, repos=None):
    """Net star changes between two exact UTC dates. Missing observations stay null."""
    readings = _validated(history)
    stamp = max(readings)
    latest = date.fromisoformat(stamp)
    if repos is None:
        repos = (repo for day in sorted(history, reverse=True) for repo in history[day])
    names = _catalog(repos)
    table = {}
    for key, name in sorted(names.items()):
        stars = readings[stamp].get(key)
        row = {"stars": stars}
        for days in (1, 7, 30):
            earlier = (latest - timedelta(days=days)).isoformat()
            prior = readings.get(earlier, {}).get(key)
            row[f"d{days}"] = stars - prior if stars is not None and prior is not None else None
        table[name] = row
    return {"date": stamp, "repos": table}


def _collect(names):
    """Never use a stale count for a missing, private or transferred repository."""
    found = {}
    for key, name in names.items():
        try:
            result = github_get("repos/" + name)
        except HTTPError as error:
            error.close()
            if error.code in (401, 403, 429):
                raise ValueError("GitHub denied access or reached a rate limit.") from None
            continue
        except (OSError, ValueError, HTTPException):
            continue
        if (isinstance(result, dict) and result.get("private") is False
                and result.get("visibility", "public") == "public"
                and isinstance(result.get("full_name"), str) and result["full_name"].lower() == key
                and _count(result.get("stargazers_count"))):
            found[name] = result["stargazers_count"]
    if not found:
        raise ValueError("No verifiable GitHub star counts. Keeping the last snapshot.")
    return found


def update(history, repos):
    """Keep same-day observations on partial retries. Never invent a missed day."""
    if not (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")):
        raise ValueError("Set GITHUB_TOKEN or GH_TOKEN for authenticated repository reads.")
    today = _today()
    existing = _validated(history)
    if max(existing) > today.isoformat():
        raise ValueError("The history contains a future date.")
    names = _catalog(repos)
    first = (today - timedelta(days=KEEP_DAYS - 1)).isoformat()
    days = {}
    for stamp, readings in existing.items():
        if stamp >= first:
            selected = {names[k]: n for k, n in readings.items() if k in names}
            if selected:
                days[stamp] = selected
    fresh = _collect(names)
    if _today() != today:
        raise ValueError("Collection crossed UTC midnight. Run again for a single UTC date.")
    days.setdefault(today.isoformat(), {}).update(fresh)
    print(f"{today} UTC · {len(fresh)} of {len(names)} repositories measured this run.")
    return days


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path, help="Previous history.json or the checked catalog bootstrap.")
    parser.add_argument("output", type=Path, help="Directory for history.json and trends.json.")
    args = parser.parse_args(argv)
    try:
        with args.previous.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError
        previous = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        repos = [entry["repo"] for _, entry in load_entries() if entry.get("repo")]
        history = update(previous, repos)
        trends = analytics(history, repos)
        # A single compact line per day keeps each daily diff small and readable.
        rows = [f'  "{stamp}":' + json.dumps(counts, sort_keys=True, separators=(",", ":"))
                for stamp, counts in sorted(history.items())]
        text = "{\n" + ",\n".join(rows) + "\n}\n"
        if len(text) > MAX_BYTES:
            raise ValueError
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / "history.json").write_text(text, encoding="utf-8")
        (args.output / "trends.json").write_text(json.dumps(trends, separators=(",", ":")) + "\n", encoding="utf-8")
    except (OSError, ValueError, RecursionError, OverflowError):
        print("No snapshot published. Check GitHub access, UTC dates and history integrity.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
