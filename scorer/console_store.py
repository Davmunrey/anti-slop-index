# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Persist scoped dashboard access and sanitized reviews in a local SQLite database."""
from contextlib import closing, contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import stat
import time
import unicodedata

from . import advise, ai_inputs, ai_providers

MAX_KEYS = 100
MAX_REVIEWS = 500
MAX_REPORT = 1024 * 1024
MAX_TOTAL = 8 * MAX_REPORT
_DEFAULT = dict(retention=90, threshold=1, provider="", model="", language="en")
_ACTIONS = {
    "state": (("owner", "reviewer", "viewer"), set()),
    "settings": (("owner",), set(_DEFAULT)),
    "key": (("owner",), {"label", "role"}),
    "revoke": (("owner",), {"id"}),
    "import": (("owner", "reviewer", "ingest"), {"repo", "label", "report"}),
    "decision": (("owner", "reviewer"), {"id", "decision"}),
    "delete": (("owner",), {"id"}),
}
_ACCESS = re.compile(r"asi_[A-Za-z0-9_-]{43}")
_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS teams(
           id INTEGER PRIMARY KEY, name TEXT NOT NULL, lookup TEXT NOT NULL UNIQUE, settings TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS access_keys(
           id INTEGER PRIMARY KEY AUTOINCREMENT, team INTEGER NOT NULL REFERENCES teams(id),
           digest BLOB NOT NULL UNIQUE, label TEXT NOT NULL, role TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS reviews(
           id INTEGER PRIMARY KEY AUTOINCREMENT, team INTEGER NOT NULL REFERENCES teams(id),
           created INTEGER NOT NULL, repo TEXT NOT NULL, label TEXT NOT NULL, report TEXT NOT NULL,
           digest BLOB NOT NULL, decision TEXT NOT NULL DEFAULT 'open', decided INTEGER,
           UNIQUE(team, repo, digest))""",
    "CREATE INDEX IF NOT EXISTS team_reviews ON reviews(team, created)",
    "CREATE INDEX IF NOT EXISTS team_keys ON access_keys(team)",
)


def _text(value, limit):
    if (not isinstance(value, str) or not 1 <= len(value) <= limit or value.strip() != value
            or not value.isprintable() or "<" in value or ">" in value
            or _ACCESS.search(value) or ai_inputs.sensitive(value)):
        raise ValueError("Use a short, plain label without credentials.")
    return unicodedata.normalize("NFC", value)


def _number(value, limit):
    if type(value) is not int or not 1 <= value <= limit:
        raise ValueError("Expected an integer within the allowed range.")
    return value


def _settings(data):
    _number(data["retention"], 365)
    _number(data["threshold"], 100)
    provider, model, language = data["provider"], data["model"], data["language"]
    if (not isinstance(provider, str) or provider and provider not in ai_providers.PROVIDERS
            or not isinstance(language, str) or language not in advise._LANGUAGES):
        raise ValueError("Unknown provider or language.")
    if model != "":
        name = _text(model, 195)
        if provider == "cloudflare":
            name = name.removeprefix("@cf/")
        if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_:/@.+-]{0,191}", name)
                or "://" in name or ".." in name or name.startswith(("sk-", "ghp_", "github_pat_", "AIza"))):
            raise ValueError("Use a model ID without a URL or credentials.")


def _issue(db, team, label, role):
    token = "asi_" + secrets.token_urlsafe(32)
    db.execute("INSERT INTO access_keys(team,digest,label,role) VALUES(?,?,?,?)",
               (team, hashlib.sha256(token.encode()).digest(), label, role))
    return token


def _state(db, member, settings):
    team = member["team"]
    keys = []
    if member["role"] == "owner":
        rows = db.execute("SELECT id,label,role FROM access_keys WHERE team=? ORDER BY id", (team,))
        keys = [dict(row, current=row["id"] == member["id"]) for row in rows]
    rows = db.execute("""SELECT id,created,repo,label,decision,decided,report FROM reviews
                         WHERE team=? ORDER BY created DESC,id DESC""", (team,))
    reviews = [dict(row, report=json.loads(row["report"])) for row in rows]
    return dict(team=member["name"], role=member["role"], settings=settings, keys=keys, reviews=reviews)


def import_labels(repo, label):
    """Apply the same checks to uploaded metadata before sending and before storage."""
    repo = _text(repo, 160)
    label = _text(label, 160)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?", repo) or {".", ".."}.intersection(repo.split("/")):
        raise ValueError("Use a repository name or owner/name.")
    return repo, label


def _import(db, team, data, now):
    repo, label = import_labels(data["repo"], data["label"])
    # The API has already projected the report onto its allowlist of public fields.
    if not isinstance(data["report"], dict):
        raise ValueError("Expected a review object.")
    try:
        raw = json.dumps(data["report"], ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (ValueError, RecursionError, TypeError):
        raise ValueError("Invalid review JSON.") from None
    if len(raw) > MAX_REPORT or _ACCESS.search(raw):
        raise ValueError("Choose a report under 1 MiB without dashboard keys.")
    # A saved replay identifies one export. Retrying it can never replace a decision.
    identity = raw
    if data["report"].get("scope") == "business-replay":
        identity = "replay/" + data["report"]["replay_id"]
    digest = hashlib.sha256(identity.encode()).digest()
    existing = db.execute("SELECT id,report FROM reviews WHERE team=? AND repo=? AND digest=?",
                          (team, repo, digest)).fetchone()
    if existing:
        if existing["report"] != raw:
            raise ValueError("This replay ID is already in use. Make a fresh export.")
        return {"id": existing["id"]}
    count, total = db.execute("SELECT count(*),coalesce(sum(length(report)),0) FROM reviews WHERE team=?",
                              (team,)).fetchone()
    if count >= MAX_REVIEWS or total + len(raw) > MAX_TOTAL:
        raise ValueError("Team review storage is full. Ask an owner to delete older reviews.")
    saved = db.execute("INSERT INTO reviews(team,created,repo,label,report,digest) VALUES(?,?,?,?,?,?)",
                       (team, now, repo, label, raw, digest))
    return {"id": saved.lastrowid}


def _mutate(db, member, action, data, now):
    team = member["team"]
    if action == "key":
        role = data["role"]
        if role not in ("owner", "reviewer", "viewer", "ingest"):
            raise ValueError("Unknown access role.")
        if db.execute("SELECT count(*) FROM access_keys WHERE team=?", (team,)).fetchone()[0] >= MAX_KEYS:
            raise ValueError("Revoke an unused key before creating another.")
        return {"key": _issue(db, team, _text(data["label"], 80), role)}
    if action == "import":
        return _import(db, team, data, now)
    target = _number(data["id"], 2**63 - 1)
    if action == "decision":
        decision = data["decision"]
        if decision in ("prefer_a", "prefer_b"):
            review = db.execute("SELECT report FROM reviews WHERE team=? AND id=?", (team, target)).fetchone()
            sides = json.loads(review["report"]).get("sides", []) if review else []
            if len(sides) != 2 or sides[0]["head"] == sides[1]["head"]:
                raise ValueError("Choose between two different proposals.")
        elif decision not in ("open", "accepted", "changes", "dismissed"):
            raise ValueError("Unknown decision.")
        result = db.execute("UPDATE reviews SET decision=?,decided=? WHERE team=? AND id=?",
                            (decision, None if decision == "open" else now, team, target))
    elif action == "revoke":
        if target == member["id"]:
            raise ValueError("Cannot revoke the current key.")
        result = db.execute("DELETE FROM access_keys WHERE team=? AND id=?", (team, target))
    else:
        result = db.execute("DELETE FROM reviews WHERE team=? AND id=?", (team, target))
    if not result.rowcount:
        raise ValueError("Item unavailable for this team.")
    return {}


class Store:
    def __init__(self, path, *, create=True):
        self.path = Path(path).absolute()
        if create:
            try:
                os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
            except FileExistsError:
                pass
        self._identity = self.path.lstat()
        with self._transaction() as db:
            if create:
                for statement in _SCHEMA:
                    db.execute(statement)
            elif not db.execute("SELECT 1 FROM teams LIMIT 1").fetchone():
                raise ValueError("Initialize a team before serving or recovering the console.")

    def _check_path(self):
        info = self.path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or not os.path.samestat(info, self._identity)
                or os.name == "posix" and (info.st_uid != os.geteuid() or info.st_mode & 0o077)):
            raise ValueError("Use a private database file you own with no links and mode 0600.")

    @contextmanager
    def _transaction(self):
        # Acquire the write lock before authorization. A revocation and any
        # outstanding request have one order, even across server processes.
        self._check_path()
        # Never restart an empty database when a running service loses its file.
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=10)) as db, db:
            self._check_path()
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA secure_delete=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db

    def create_team(self, name):
        name = _text(name, 80)
        with self._transaction() as db:
            team = db.execute("INSERT OR IGNORE INTO teams(name,lookup,settings) VALUES(?,?,?)",
                              (name, name.casefold(), json.dumps(_DEFAULT)))
            if not team.rowcount:
                raise ValueError("This team name is already in use.")
            return _issue(db, team.lastrowid, "Initial owner", "owner")

    def recover(self, name):
        """Offline administration only. The new owner can explicitly revoke lost keys."""
        lookup = _text(name, 80).casefold()
        with self._transaction() as db:
            row = db.execute("SELECT id FROM teams WHERE lookup=?", (lookup,)).fetchone()
            if not row:
                raise ValueError("Unknown team.")
            return _issue(db, row["id"], "Recovery owner", "owner")

    def request(self, key, action, data, *, normalize_report=None):
        if not isinstance(key, str) or not _ACCESS.fullmatch(key):
            raise PermissionError("Invalid dashboard key.")
        with self._transaction() as db:
            member = db.execute("""SELECT k.id,k.role,k.team,t.name,t.settings FROM access_keys k
                                   JOIN teams t ON t.id=k.team WHERE k.digest=?""",
                                (hashlib.sha256(key.encode()).digest(),)).fetchone()
            if member is None:
                raise PermissionError("Invalid dashboard key.")
            if not isinstance(action, str) or action not in _ACTIONS:
                raise ValueError("Unknown dashboard action.")
            roles, fields = _ACTIONS[action]
            if member["role"] not in roles:
                raise PermissionError("This role cannot perform the requested action.")
            if not isinstance(data, dict) or set(data) != fields:
                raise ValueError("Invalid fields for this action.")
            if action == "import" and normalize_report is not None:
                # Check membership and role in the same transaction before inspecting a report.
                data = dict(data, report=normalize_report(data["report"]))
            now, team = int(time.time()), member["team"]
            settings = json.loads(member["settings"])
            days = settings["retention"]
            if action == "settings":
                _settings(data)
                # Increasing retention cannot resurrect rows that already expired.
                days = min(days, data["retention"])
                db.execute("UPDATE teams SET settings=? WHERE id=?", (json.dumps(data), team))
            db.execute("DELETE FROM reviews WHERE team=? AND created<=?", (team, now - days * 86400))
            if action == "settings":
                return {}
            if action == "state":
                return _state(db, member, settings)
            return _mutate(db, member, action, data, now)
