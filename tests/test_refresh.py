# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Tests for the license notes of scripts/refresh_stats.py. No network: GitHub's answer is passed in."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from refresh_stats import check_license  # noqa: E402


class LicenseNotes(unittest.TestCase):
    def test_a_license_read_by_a_person_stays_quiet_while_github_gives_the_same_answer(self):
        entry = {"license": "MIT, modified", "github_license": "custom"}
        self.assertIsNone(check_license("a/b", entry, "custom"))
        self.assertEqual(entry, {"license": "MIT, modified", "github_license": "custom"})

    def test_without_a_record_the_note_says_what_to_set(self):
        entry = {"license": "MIT, modified"}
        note = check_license("a/b", entry, "custom")
        self.assertTrue(note.startswith("LICENSE?  a/b"))
        self.assertIn('"github_license": "custom"', note)
        self.assertEqual(entry["license"], "MIT, modified")

    def test_a_new_answer_from_github_brings_the_note_back(self):
        entry = {"license": "Apache-2.0", "path": "skills/x", "github_license": "none"}
        self.assertIn("GitHub reports MIT", check_license("a/b", entry, "MIT"))
        self.assertEqual(entry["license"], "Apache-2.0")

    def test_when_github_names_a_license_the_entry_takes_it_and_drops_the_record(self):
        entry = {"license": "MIT, modified", "github_license": "custom"}
        self.assertEqual(check_license("a/b", entry, "BSD-3-Clause"),
                         "LICENSE   a/b: listed MIT, modified, GitHub reports BSD-3-Clause")
        self.assertEqual(entry, {"license": "BSD-3-Clause"})

    def test_agreement_needs_no_record(self):
        entry = {"license": "MIT", "github_license": "custom"}
        self.assertIsNone(check_license("a/b", entry, "MIT"))
        self.assertEqual(entry, {"license": "MIT"})


if __name__ == "__main__":
    unittest.main()
