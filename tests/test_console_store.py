# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Use real SQLite transactions, temporary databases and generated test credentials."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scorer import console_store as storage

DEFAULT = dict(retention=90, threshold=1, provider="", model="", language="en")
REVIEW = dict(repo="shop/demo", label="PR 41", report={"status": "passed", "files": []})


class ConsoleStore(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name) / "dashboard.db"
        self.store = storage.Store(self.path)
        self.owner = self.store.create_team("Québec")

    def state(self, key=None):
        return self.store.request(key or self.owner, "state", {})

    def issue(self, role):
        reply = self.store.request(self.owner, "key", dict(role=role, label="Demo " + role))
        self.assertEqual(list(reply), ["key"])
        return reply["key"]

    def test_persistence_owner_recovery_and_access_key_storage(self):
        state = self.state()
        self.assertEqual(state["settings"], DEFAULT)
        self.assertEqual(state["reviews"], [])
        initial, = state["keys"]
        self.assertEqual((initial["role"], initial["current"]), ("owner", True))
        with self.assertRaises(ValueError):
            self.store.create_team("QUE\u0301BEC")
        with self.assertRaises(ValueError):
            self.store.recover("unknown")
        other = storage.Store(self.path)
        replacement = other.recover("québec")
        self.assertNotEqual(replacement, self.owner)
        self.assertEqual(self.state(replacement)["team"], "Québec")
        self.assertEqual([k["current"] for k in self.state()["keys"]], [True, False])
        for token in (self.owner, replacement):
            self.assertRegex(token, r"^asi_[A-Za-z0-9_-]{43}$")
            self.assertNotIn(token.encode(), self.path.read_bytes())
            self.assertNotIn(token, repr(self.state()))
        if os.name == "posix":
            self.assertEqual(self.path.stat().st_mode & 0o077, 0)
        with self.assertRaises(ValueError):
            self.store.request(self.owner, "revoke", dict(id=initial["id"]))
        self.assertEqual(other.request(replacement, "revoke", dict(id=initial["id"])), {})
        for bad in (self.owner, "", "wrong", None, True, self.owner + "\n"):
            with self.assertRaises(PermissionError):
                self.store.request(bad, "state", {})
        self.assertEqual(len(self.state(replacement)["keys"]), 1)

    def test_directory_is_not_a_database(self):
        with self.assertRaises(ValueError):
            storage.Store(self.path.parent)

    def test_connections_require_the_original_private_database(self):
        if os.name == "posix":
            self.path.chmod(0o644)
            with self.assertRaisesRegex(ValueError, "0600"):
                self.state()
            self.path.chmod(0o600)
            with patch.object(os, "geteuid", return_value=-1), self.assertRaises(ValueError):
                storage.Store(self.path)
        alias = self.path.with_name("copy.db")
        os.link(self.path, alias)
        with self.assertRaises(ValueError):
            self.state()
        alias.unlink()
        self.assertEqual(self.state()["team"], "Québec")
        self.path.rename(alias)
        with self.assertRaises(FileNotFoundError):
            self.state()
        self.assertFalse(self.path.exists())
        replacement = storage.Store(self.path)
        fresh = replacement.create_team("Another")
        with self.assertRaises(ValueError):
            self.state(fresh)
        self.assertEqual(replacement.request(fresh, "state", {})["team"], "Another")

    def test_roles_are_checked_before_read_or_write(self):
        viewer, reviewer, ingest = [self.issue(role) for role in ("viewer", "reviewer", "ingest")]
        for role, token in (("viewer", viewer), ("reviewer", reviewer)):
            self.assertEqual(self.state(token)["keys"], [])
            self.assertEqual(self.state(token)["role"], role)
        for token in (viewer, reviewer, ingest):
            forbidden = ["key", "revoke", "settings", "delete"]
            if token != reviewer:
                forbidden.append("decision")
            if token == ingest:
                forbidden.append("state")
            if token == viewer:
                forbidden.append("import")
            for action in forbidden:
                with self.assertRaises(PermissionError):
                    self.store.request(token, action, {})
        saved = self.store.request(ingest, "import", REVIEW)
        self.assertEqual(list(saved), ["id"])
        self.assertEqual(self.store.request(reviewer, "import", REVIEW), saved)
        self.assertEqual(self.state(viewer)["reviews"][0]["id"], saved["id"])
        self.assertEqual(self.state(self.issue("owner"))["role"], "owner")

    def test_team_boundaries_cover_mutations_settings_and_duplicate_imports(self):
        other = self.store.create_team("Paris")
        a = self.store.request(self.owner, "import", REVIEW)
        b = self.store.request(other, "import", REVIEW)
        self.assertNotEqual(a, b)
        self.assertEqual(len(self.state()["reviews"]), 1)
        other_key = self.state(other)["keys"][0]
        for action, data in [("revoke", {"id": other_key["id"]}), ("delete", b),
                             ("decision", dict(b, decision="accepted"))]:
            with self.assertRaisesRegex(ValueError, "unavailable"):
                self.store.request(self.owner, action, data)
        self.store.request(self.owner, "settings", dict(DEFAULT, retention=10))
        self.assertEqual(self.state(other)["settings"], DEFAULT)
        self.assertEqual(self.state(other)["reviews"][0]["decision"], "open")
        self.assertEqual(self.store.request(other, "delete", b), {})
        self.assertFalse(self.state(other)["reviews"])
        self.assertTrue(self.state()["reviews"])
        self.assertNotEqual(self.store.request(other, "import", REVIEW), b)

    def test_deduplicate_by_repository_and_canonical_report_and_keep_decision(self):
        reviewer = self.issue("reviewer")
        with patch.object(storage.time, "time", return_value=2000):
            saved = self.store.request(self.owner, "import", REVIEW)
            another = self.store.request(reviewer, "import", dict(REVIEW, repo="local"))
            self.assertNotEqual(saved, another)
            first, second = self.state()["reviews"]
            self.assertEqual((first["id"], second["id"]), (another["id"], saved["id"]))
            self.assertIsNone(second["decided"])
        for decision in ("accepted", "changes", "dismissed", "open"):
            with patch.object(storage.time, "time", return_value=2100):
                self.assertEqual(self.store.request(reviewer, "decision", dict(saved, decision=decision)), {})
                updated = dict(REVIEW, label="override", report={"files": [], "status": "passed"})
                self.assertEqual(self.store.request(reviewer, "import", updated), saved)
                self.assertEqual(self.state()["reviews"][1], dict(REVIEW, id=saved["id"], created=2000,
                                                                   decision=decision,
                                                                   decided=None if decision == "open" else 2100))

    def test_preference_requires_two_distinct_heads_in_this_team(self):
        reviewer = self.issue("reviewer")
        other = self.store.create_team("Elsewhere")
        for pair in ([], [{"head": "a"}] * 2, [{"head": "a"}, {"head": "b"}]):
            saved = self.store.request(self.owner, "import", dict(REVIEW, report={"sides": pair}))
            for decision in ("prefer_a", "prefer_b"):
                data = dict(saved, decision=decision)
                with self.assertRaises(ValueError):
                    self.store.request(other, "decision", data)
                if len({s["head"] for s in pair}) == 2:
                    self.store.request(reviewer, "decision", data)
                    self.assertEqual(self.state()["reviews"][0]["decision"], decision)
                else:
                    with self.assertRaises(ValueError):
                        self.store.request(reviewer, "decision", data)

    def test_retention_uses_creation_time_and_expired_rows_cannot_reappear(self):
        other = self.store.create_team("Madrid")
        with patch.object(storage.time, "time", return_value=0):
            self.store.request(self.owner, "import", REVIEW)
            self.store.request(other, "import", REVIEW)
        with patch.object(storage.time, "time", return_value=86400):
            self.store.request(self.owner, "settings", dict(DEFAULT, retention=1))
            self.assertEqual(self.state()["reviews"], [])
            self.assertEqual(len(self.state(other)["reviews"]), 1)
            self.store.request(self.owner, "import", REVIEW)
        with patch.object(storage.time, "time", return_value=2 * 86400):
            self.store.request(self.owner, "settings", dict(DEFAULT, retention=365))
            self.assertEqual(self.state()["reviews"], [])
        with patch.object(storage.time, "time", return_value=90 * 86400):
            self.assertFalse(self.state(other)["reviews"])

    def test_settings_validate_exact_fields_provider_language_and_model(self):
        settings = dict(DEFAULT, retention=365, threshold=100, provider="custom", model="remote/a:7b", language="es")
        for valid in (settings, dict(settings, provider="cloudflare", model="@cf/org/alpha")):
            self.assertEqual(self.store.request(self.owner, "settings", valid), {})
            self.assertEqual(self.state()["settings"], valid)
        for change in ({"retention": True}, {"retention": 0}, {"retention": 366}, {"threshold": 0},
                       {"threshold": 101}, {"provider": "missing"}, {"provider": []}, {"language": "unknown"},
                       {"model": "https://private"}, {"model": self.owner}, {"model": "sk-private"},
                       {"model": "../path"}, {"model": []}, {"key": self.owner}):
            with self.assertRaises(ValueError) as raised:
                self.store.request(self.owner, "settings", dict(settings, **change))
            self.assertNotIn(self.owner, str(raised.exception))
        self.assertNotIn(self.owner.encode(), self.path.read_bytes())

    def test_invalid_inputs_are_rejected_without_partial_changes(self):
        for name in ("", " trailing ", "x\n", "a" * 81, "<tag>", self.owner):
            with self.assertRaises(ValueError):
                self.store.create_team(name)
        for action, data in [(None, {}), ("unknown", {}), ("state", []), ("state", {"team": 2}),
                             ("key", {"label": "sample", "role": "admin"}), ("delete", {"id": 2**64}),
                             ("decision", {"id": 1, "decision": "merged"}), ("settings", {"threshold": 2})]:
            with self.assertRaises(ValueError):
                self.store.request(self.owner, action, data)
        for change in ({"repo": "../shop"}, {"repo": "a/b/c"}, {"label": "\x00"}, {"report": []},
                       {"report": {"value": float("inf")}}, {"report": {"value": self.owner}}):
            with self.assertRaises(ValueError):
                self.store.request(self.owner, "import", dict(REVIEW, **change))
        self.assertFalse(self.state()["reviews"])

    def test_capacity_checks_do_not_discard_reviews_or_disable_recovery(self):
        with patch.object(storage, "MAX_KEYS", 1):
            with self.assertRaises(ValueError):
                self.issue("ingest")
            self.assertEqual(self.state(self.store.recover("Québec"))["role"], "owner")
        saved = self.store.request(self.owner, "import", REVIEW)
        for limit in ("MAX_REVIEWS", "MAX_TOTAL", "MAX_REPORT"):
            with patch.object(storage, limit, 1), self.assertRaises(ValueError):
                self.store.request(self.owner, "import", dict(REVIEW, repo="team/other"))
        with patch.object(storage, "MAX_REVIEWS", 1):
            self.assertEqual(self.store.request(self.owner, "import", REVIEW), saved)
        self.assertEqual(len(self.state()["reviews"]), 1)

    def test_concurrent_imports_on_separate_connections_keep_one_copy(self):
        def save(index):
            other = storage.Store(self.path)
            return other.request(self.owner, "import", dict(REVIEW, label=f"Run {index}"))["id"]

        with ThreadPoolExecutor(max_workers=6) as pool:
            ids = set(pool.map(save, range(16)))
        self.assertEqual(len(ids), 1)
        self.assertEqual(len(self.state()["reviews"]), 1)
