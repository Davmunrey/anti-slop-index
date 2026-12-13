# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify team isolation, revocation and recovery across independent SQLite connections."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier
import unittest
from unittest.mock import patch

from scorer import console_reports, console_store


def save(store, key, number):
    change = dict(status="modified", summary="Changed configuration or data.",
                  check="Validate the schema and compare the effective settings.")
    item = dict(file="config.json", status="passed", findings=[], change=change)
    report = dict(base="f" * 40, head=f"{number:040x}", status="passed", limited=False, files=[item],
                  context=dict(limited=False, examples=0, removed_examples=0),
                  unscanned=0, removed=0, finding_count=0, incomplete_count=0)
    data = dict(repo="shop/demo", label=f"Review {number}", report=report)
    return store.request(key, "import", data, normalize_report=console_reports.summarize)["id"]


class ConsoleResilience(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "reviews.sqlite3"
        self.store = console_store.Store(self.path)
        self.owners = [self.store.create_team(name) for name in ("North", "South")]

    def reopen(self):
        return console_store.Store(self.path, create=False)

    def tearDown(self):
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchall(), [("ok",)])
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_parallel_imports_and_decisions_stay_with_their_team(self):
        # Both teams use the same repository and commit IDs. Each worker writes
        # distinct decisions while its teammate re-imports those same reports.
        start = Barrier(4, timeout=10)
        decisions = ("accepted", "changes")

        def worker(index):
            store = self.reopen()
            team, offset = divmod(index, 2)
            owner = self.owners[team]
            start.wait()
            for number in range(1 + offset, 7, 2):
                review = save(store, owner, number)
                store.request(owner, "decision", dict(id=review, decision=decisions[team]))
                save(store, owner, number + (1 if offset == 0 else -1))

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(worker, range(4)))
        identifiers = set()
        for team, owner in enumerate(self.owners):
            rows = self.reopen().request(owner, "state", {})["reviews"]
            self.assertEqual(len(rows), 6)
            self.assertEqual({row["report"]["sides"][0]["head"] for row in rows},
                             {f"{number:040x}" for number in range(1, 7)})
            self.assertEqual({row["decision"] for row in rows}, {decisions[team]})
            self.assertTrue(identifiers.isdisjoint(row["id"] for row in rows))
            identifiers.update(row["id"] for row in rows)

    def test_revocation_applies_to_existing_clients_and_survives_restart(self):
        owner = self.owners[0]
        reviewer = self.store.request(owner, "key", dict(role="reviewer", label="QA"))["key"]
        clients = [self.reopen() for _ in range(3)]
        review = save(clients[0], reviewer, 1)
        record = next(k for k in self.store.request(owner, "state", {})["keys"] if k["label"] == "QA")
        self.reopen().request(owner, "revoke", dict(id=record["id"]))
        with ThreadPoolExecutor(max_workers=3) as pool:
            requests = [
                pool.submit(clients[0].request, reviewer, "state", {}),
                pool.submit(clients[1].request, reviewer, "decision", dict(id=review, decision="accepted")),
                pool.submit(save, clients[2], reviewer, 2),
            ]
            for request in requests:
                with self.assertRaises(PermissionError):
                    request.result()
        restarted = self.reopen()
        with self.assertRaises(PermissionError):
            restarted.request(reviewer, "state", {})
        row, = restarted.request(owner, "state", {})["reviews"]
        self.assertEqual((row["id"], row["decision"]), (review, "open"))

    def test_parallel_imports_respect_capacity_without_losing_existing_rows(self):
        owner, other = self.owners
        existing = save(self.store, owner, 1)
        start = Barrier(4, timeout=10)

        def candidate(number):
            store = self.reopen()
            start.wait()
            try:
                return save(store, owner, number)
            except ValueError as error:
                self.assertIn("storage is full", str(error))
                return None

        with patch.object(console_store, "MAX_REVIEWS", 2), ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(candidate, range(2, 6)))
            self.assertEqual(results.count(None), 3)
            winner, = [result for result in results if result is not None]
            self.assertEqual(save(self.store, owner, 1), existing)
            self.assertNotIn(save(self.store, other, 1), (existing, winner))
        rows = self.reopen().request(owner, "state", {})["reviews"]
        self.assertEqual({row["id"] for row in rows}, {existing, winner})

    def test_busy_writer_cannot_leave_a_partial_decision(self):
        owner = self.owners[0]
        review = save(self.store, owner, 1)
        data = dict(id=review, decision="changes")
        connect = sqlite3.connect

        def no_wait(*args, **kwargs):
            # Real SQLite contention with a zero wait budget keeps the test fast.
            kwargs["timeout"] = 0
            return connect(*args, **kwargs)

        with closing(connect(self.path)) as blocker:
            blocker.execute("BEGIN IMMEDIATE")
            with patch.object(console_store.sqlite3, "connect", side_effect=no_wait):
                with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                    self.store.request(owner, "decision", data)
            blocker.rollback()
        row, = self.reopen().request(owner, "state", {})["reviews"]
        self.assertEqual((row["decision"], row["decided"]), ("open", None))
        self.store.request(owner, "decision", data)
        updated, = self.reopen().request(owner, "state", {})["reviews"]
        self.assertEqual((updated["id"], updated["decision"]), (review, "changes"))
        self.assertIsNotNone(updated["decided"])

    def test_reimport_does_not_extend_retention_or_revive_an_expired_decision(self):
        owner, other = self.owners
        settings = self.store.request(owner, "state", {})["settings"]
        self.store.request(owner, "settings", dict(settings, retention=1))
        with patch.object(console_store.time, "time", return_value=1000) as clock:
            first = save(self.store, owner, 1)
            saved_elsewhere = save(self.store, other, 1)
            self.store.request(owner, "decision", dict(id=first, decision="accepted"))
            clock.return_value += 86400 - 1
            self.assertEqual(save(self.reopen(), owner, 1), first)
            recent = save(self.store, owner, 2)
            clock.return_value += 1
            restarted = self.reopen()
            remaining, = restarted.request(owner, "state", {})["reviews"]
            self.assertEqual(remaining["id"], recent)
            fresh = save(restarted, owner, 1)
            self.assertNotEqual(fresh, first)
            new, old = restarted.request(owner, "state", {})["reviews"]
            self.assertEqual((new["id"], new["decision"], new["decided"]), (fresh, "open", None))
            self.assertEqual(old["id"], recent)
            retained, = restarted.request(other, "state", {})["reviews"]
            self.assertEqual(retained["id"], saved_elsewhere)
