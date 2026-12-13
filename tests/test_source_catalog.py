# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify repository, folder and web counts against the entire local index."""
import io
import json
import runpy
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import source_catalog as catalog


class SourceCatalog(unittest.TestCase):
    def test_complete_index_and_dates_offline(self):
        entries = [e for _, e in catalog.common.load_entries()]
        repos = {e["repo"].lower() for e in entries if e.get("repo")}
        checked = {e["repo"].lower() for e in entries if e.get("repo")
                   and e["evidence"] in {"tests", "evals", "benchmark"}}
        days = json.loads(catalog.BOOTSTRAP.read_text(encoding="utf-8"))
        dates = sum(key.lower() in repos for counts in days.values() for key in counts)
        with patch("subprocess.Popen", side_effect=AssertionError), patch("socket.socket", side_effect=AssertionError):
            self.assertEqual(catalog.build(None, catalog.BOOTSTRAP),
                             (len(entries), len(repos), len(checked), sum("repo" not in e for e in entries),
                              len({e["domain"] for e in entries}), dates))

    def test_folder_reports_remain_separate_from_repository_counts(self):
        root = catalog.common.ROOT / "index" / "code"
        first = {"repo": "Group/Project", "path": "part/A", "kind": "tool", "tier": "core", "license": "MIT",
                     "domain": "code", "evidence": "tests", "languages": ["en", "es"], "added": "2026-12-01",
                     "summary": "A team's checks.", "verdict": "Two examples.", "stats": {"stars": 0, "archived": False}}
        second = dict(first, repo="group/project", path="part/B", license="none", evidence="none",
                      github_license="custom", stats={"stars": 999999, "archived": True})
        web = dict(first, url="https://example.org", title="Example", evidence="examples")
        for key in ("repo", "stats", "path"):
            del web[key]
        entries = [(root / f"{n}.json", e) for n, e in enumerate((first, second, web))]
        with closing(sqlite3.connect(":memory:")) as db:
            days = {"2026-12-01": {"group/project": 0, "absent/old": 99}}
            self.assertEqual(catalog._load(db, entries, days), (3, 1, 1, 1, 1, 1))
            self.assertEqual(db.execute("SELECT * FROM domain_counts").fetchall(), [("code", 3, 1, 1, 1, 1, 1, 1)])
            self.assertEqual(db.execute("SELECT entries, domains, archived FROM repositories").fetchall(), [(2, 1, 1)])
            self.assertEqual(db.execute("SELECT stars FROM history").fetchall(), [(0,)])
            self.assertEqual(db.execute("SELECT count(*) FROM languages").fetchone(), (6,))
            row = db.execute("SELECT index_url, source_url, summary FROM entries WHERE folder='part/A'").fetchone()
            self.assertTrue(row[0].endswith("/index/code/0.json"))
            self.assertEqual(row[1:], ("https://github.com/Group/Project/tree/HEAD/part/A", first["summary"]))
            self.assertEqual(db.execute("SELECT has_checks, github_license FROM audit WHERE missing_license").fetchone(),
                             (0, "custom"))
            self.assertEqual(db.execute("SELECT source_url, stars, archived FROM entries WHERE repo IS NULL").fetchone(),
                             (web["url"], None, None))

    def test_cli_creates_once_and_preserves_existing_files(self):
        with tempfile.TemporaryDirectory() as work, redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            target = Path(work) / "catalog.db"
            args = ["--database", str(target)]
            self.assertEqual(catalog.main(args), 0)
            with closing(sqlite3.connect(target)) as db:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                self.assertEqual(db.execute("SELECT count(*) FROM entries").fetchone(),
                                 (len(catalog.common.entry_files()),))
            target.write_bytes(b"keep")
            self.assertEqual(catalog.main(args), 1)
            self.assertEqual(target.read_bytes(), b"keep")
            self.assertEqual(list(Path(work).iterdir()), [target])

    def test_skip_bad_inputs_without_publishing(self):
        with tempfile.TemporaryDirectory() as work, redirect_stderr(io.StringIO()):
            target = Path(work) / "catalog.db"
            args = ["--database", str(target)]
            history = Path(work) / "history.json"
            history.write_text('{"2026-12-07":{"A/B":1,"a/b":3}}', encoding="utf-8")
            self.assertEqual(catalog.main(args + ["--history", str(history)]), 1)
            with patch.object(catalog.star_history, "MAX_BYTES", 1):
                self.assertEqual(catalog.main(args), 1)
            with patch.object(catalog.common, "entry_files", return_value=[]):
                self.assertEqual(catalog.main(args), 1)
            history.write_text("[]", encoding="utf-8")
            with patch.object(catalog.common, "entry_files", return_value=[history]):
                self.assertEqual(catalog.main(args), 1)
            self.assertFalse(target.exists())

    def test_script_check(self):
        script = Path(catalog.__file__)
        with patch.object(sys, "argv", [str(script), "--check"]), patch.object(sys, "path", [str(script.parent)] + sys.path), \
                redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit) as result:
            runpy.run_path(str(script), run_name="__main__")
        self.assertEqual(result.exception.code, 0)
        self.assertIn("repositories", out.getvalue())
