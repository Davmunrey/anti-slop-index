#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Refresh stars, last push, archived flag and license for every index entry.

    python3 scripts/refresh_stats.py                 # all entries
    python3 scripts/refresh_stats.py owner/name ...  # only these

Reads a token from GITHUB_TOKEN, GH_TOKEN or `gh auth token`. Prints anything a
maintainer should look at: repositories that moved, vanished, were archived or
changed license. A license that a person set by reading the file is kept when
GitHub cannot classify it, and the note about it stays quiet while GitHub gives
the answer recorded in the entry's "github_license". Exits 1 if a repository
has vanished.
"""
from __future__ import annotations

import sys
from datetime import date

from common import load_entries, repo_stats, write_entry


def check_license(repo: str, entry: dict, reported: str | None) -> str | None:
    """Update the entry's license from GitHub's answer; return a note for a maintainer, if any."""
    listed = entry.get("license", "none")
    actual = reported or "none"
    if listed != actual and (actual in ("custom", "none") or entry.get("path")):
        # GitHub cannot classify some license files, and a folder can carry its own license.
        # In both cases the listed value was set by a person who read the file, so keep it.
        # "github_license" is what GitHub reported when that person read it: stay quiet
        # until GitHub's answer changes.
        if listed in ("custom", "none"):
            entry["license"] = actual
        if entry.get("github_license") != actual:
            return (f"LICENSE?  {repo}: listed {listed}, GitHub reports {actual}; read the "
                    f"license file, then set \"github_license\": \"{actual}\" in the entry")
        return None
    entry.pop("github_license", None)  # GitHub and the entry agree, so the record is not needed
    if listed != actual:
        entry["license"] = actual
        return f"LICENSE   {repo}: listed {listed}, GitHub reports {actual}"
    return None


def main() -> int:
    only = {name.lower() for name in sys.argv[1:]}
    today = date.today().isoformat()
    notes, gone = [], 0
    for path, entry in load_entries():
        repo = entry.get("repo")
        if not repo or (only and repo.lower() not in only):
            continue
        live = repo_stats(repo)
        if live is None:
            notes.append(f"GONE      {repo}: not found, remove the entry or fix the name")
            gone += 1
            continue
        if live["full_name"].lower() != repo.lower():
            notes.append(f"MOVED     {repo} -> {live['full_name']}: rename the entry file")
        was_archived = (entry.get("stats") or {}).get("archived", False)
        if live["archived"] and not was_archived:
            notes.append(f"ARCHIVED  {repo}")
        note = check_license(repo, entry, live["license"])
        if note:
            notes.append(note)
        entry["stats"] = {"stars": live["stars"], "pushed": live["pushed"],
                          "archived": live["archived"], "checked": today}
        write_entry(path, entry)
    print("\n".join(notes) if notes else "no changes that need a maintainer")
    return 1 if gone else 0


if __name__ == "__main__":
    sys.exit(main())
