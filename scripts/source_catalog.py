# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Build a local SQLite catalog from the public index and dated star observations."""
import argparse
import json
import os
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

if __package__:
    from . import common, star_history
else:
    import common
    import star_history

BOOTSTRAP = common.ROOT / "research/star-history/bootstrap.json"
SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE entries (
    entry_id TEXT PRIMARY KEY NOT NULL, repo TEXT COLLATE NOCASE, folder TEXT,
    title TEXT NOT NULL, source_url TEXT NOT NULL, index_url TEXT NOT NULL UNIQUE,
    domain TEXT NOT NULL, kind TEXT NOT NULL, tier TEXT NOT NULL,
    evidence TEXT NOT NULL, license TEXT NOT NULL, github_license TEXT,
    summary TEXT NOT NULL, verdict TEXT NOT NULL, added TEXT NOT NULL,
    checked TEXT, archived INTEGER, pushed TEXT, stars INTEGER
);
CREATE INDEX by_repo ON entries(repo);
CREATE TABLE languages (
    entry_id TEXT REFERENCES entries(entry_id), language TEXT,
    PRIMARY KEY (entry_id, language)
);
CREATE TABLE history (
    repo TEXT COLLATE NOCASE NOT NULL, day TEXT NOT NULL, stars INTEGER NOT NULL,
    PRIMARY KEY (repo, day)
);
CREATE VIEW audit AS
    SELECT *, evidence IN ('tests','evals','benchmark') AS has_checks,
           evidence = 'none' AS missing_evidence,
           lower(license) = 'none' AS missing_license
    FROM entries;
CREATE VIEW repositories AS
    SELECT repo, count(*) AS entries, count(DISTINCT domain) AS domains,
           max(has_checks) AS has_checks, max(missing_license) AS missing_license,
           max(missing_evidence) AS missing_evidence, max(archived) AS archived
    FROM audit WHERE repo IS NOT NULL GROUP BY repo;
CREATE VIEW domain_counts AS
    SELECT domain, count(*) AS entries, count(DISTINCT repo) AS repositories,
           count(DISTINCT CASE WHEN has_checks THEN repo END) AS with_checks,
           count(DISTINCT CASE WHEN missing_license THEN repo END) AS missing_license,
           count(DISTINCT CASE WHEN missing_evidence THEN repo END) AS missing_evidence,
           count(DISTINCT CASE WHEN archived THEN repo END) AS archived,
           sum(repo IS NULL) AS web
    FROM audit GROUP BY domain;
"""


def _load(db, entries, history):
    db.executescript(SCHEMA)
    for path, entry in entries:
        if not isinstance(entry, dict):
            raise TypeError("Invalid entry")
        key = common.entry_identity(entry)
        stats = entry.get("stats", {})
        index_url = common.REPO_URL + "/blob/main/" + quote(path.relative_to(common.ROOT).as_posix())
        db.execute("INSERT INTO entries VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            key, entry.get("repo"), entry.get("path"), common.entry_name(entry), common.entry_url(entry),
            index_url, entry["domain"], entry["kind"], entry["tier"], entry["evidence"], entry["license"],
            entry.get("github_license"), entry["summary"], entry["verdict"], entry["added"], stats.get("checked"),
            stats.get("archived"), stats.get("pushed"), stats.get("stars")))
        db.executemany("INSERT INTO languages VALUES (?,?)", ((key, lang) for lang in entry["languages"]))
    names = {name.lower(): name for name, in db.execute("SELECT repo FROM repositories")}
    db.executemany("INSERT INTO history VALUES (?,?,?)",
                   ((names[key], day, stars) for day, counts in history.items()
                    for key, stars in counts.items() if key in names))
    return db.execute("""
        SELECT count(*), count(DISTINCT repo), count(DISTINCT CASE WHEN has_checks THEN repo END),
               sum(repo IS NULL), count(DISTINCT domain), (SELECT count(*) FROM history) FROM audit
    """).fetchone()


def build(path, history):
    """Use a private working directory for SQLite files and publish without replacing a path."""
    with history.open("rb") as stream:
        raw = stream.read(star_history.MAX_BYTES + 1)
    if len(raw) > star_history.MAX_BYTES:
        raise ValueError("Oversized history")
    days = star_history._validated(json.loads(raw.decode("utf-8"), object_pairs_hook=star_history._unique))
    files = common.entry_files()
    if not files or any(p.resolve() != p for p in files):
        raise ValueError("Expected local index files")
    entries = ((p, json.loads(p.read_text(encoding="utf-8"))) for p in files)
    if path is None:
        with closing(sqlite3.connect(":memory:")) as db:
            return _load(db, entries, days)
    with tempfile.TemporaryDirectory(dir=path.parent) as target:
        temporary = Path(target) / "catalog.sqlite"
        with closing(sqlite3.connect(temporary)) as db, db:
            counts = _load(db, entries, days)
        os.link(temporary, path)
        return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Build and count in memory.")
    mode.add_argument("--database", type=Path, help="Create a new database at this unused path.")
    parser.add_argument("--history", type=Path, default=BOOTSTRAP, help="Local public history.json snapshot.")
    args = parser.parse_args(argv)
    try:
        counts = build(args.database, args.history)
    except FileExistsError:
        print("Destination exists. Choose a new path.", file=sys.stderr)
        return 1
    except (OSError, sqlite3.Error, ValueError, TypeError, KeyError, RecursionError, OverflowError):
        print("Check the index, history and destination directory.", file=sys.stderr)
        return 1
    print("{} entries, {} repositories, {} with checks, {} web, {} domains, {} dated counts.".format(*counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
