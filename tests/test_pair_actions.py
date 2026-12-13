# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review real bare Git objects with fake GitHub metadata and no remote credentials."""
import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from scorer import pair_actions, slop_score

REPO = "example/shop"
DUMMY = "mock-" + "for-actions"


class PairActions(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.note = self.root / "summary"
        env = patch.dict(os.environ, {"PATH": os.environ["PATH"], "HOME": folder.name,
                                      "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                                      "GITHUB_REPOSITORY": REPO, "GH_TOKEN": DUMMY,
                                      "GITHUB_STEP_SUMMARY": str(self.note), "LEFT_PR": "1", "RIGHT_PR": "2"},
                         clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.git = slop_score._git
        self.git(["init", "-q", "--template="], self.source)
        self.base = self.commit("{}")
        self.left = self.commit("null")
        self.right = self.commit("private_material")
        self.pulls = {
            f"pulls/{n}": {"number": n, "state": "open", "base": {"sha": self.base, "ref": "main"},
                           "head": {"sha": sha}} for n, sha in ((1, self.left), (2, self.right))}
        self.ancestors = [self.base, self.base]
        self.fetches = []
        self.visits = []
        self.cwd = Path.cwd()

    def commit(self, value):
        (self.source / "order.json").write_text(value)
        self.git(["add", "order.json"], self.source)
        self.git(["-c", "user.name=ci", "-c", "user.email=ci@example.invalid", "commit", "-qm", "order"], self.source)
        return self.git(["rev-parse", "HEAD"], self.source).strip()

    def api(self, path):
        self.assertEqual(os.environ["GH_TOKEN"], DUMMY)
        self.visits.append(path)
        if path.startswith("compare/"):
            return {"merge_base_commit": {"sha": self.ancestors.pop(0)}}
        return self.pulls[path]

    def offline(self, args, folder):
        self.assertNotIn("GH_TOKEN", os.environ)
        self.assertNotIn(DUMMY, str(args))
        self.assertNotIn("checkout", args)
        if "fetch" in args:
            self.fetches.append(args)
            self.assertTrue(os.environ["ANTI_SLOP_GIT_HEADER"].startswith("Authorization: Basic "))
            self.assertIn("http.followRedirects=false", args)
            self.assertIn("--no-recurse-submodules", args)
            url = f"https://github.com/{REPO}.git"
            self.assertIn(url, args)
            args = [self.source.as_uri() if arg == url else arg for arg in args]
        else:
            self.assertNotIn("ANTI_SLOP_GIT_HEADER", os.environ)
        return self.git(args, folder)

    def invoke(self, expected, git=None, api=None):
        with patch.object(pair_actions.pr_bot, "request", side_effect=api or self.api), \
                patch.object(slop_score, "_git", side_effect=git or self.offline), redirect_stderr(io.StringIO()) as err:
            self.assertEqual(pair_actions.main(), expected, err.getvalue())
        self.assertEqual(os.environ["GH_TOKEN"], DUMMY)
        self.assertNotIn("ANTI_SLOP_GIT_HEADER", os.environ)
        self.assertEqual(Path.cwd(), self.cwd)
        self.assertNotIn("private_material", err.getvalue())
        self.assertNotIn(DUMMY, err.getvalue())
        return self.note.read_text() if self.note.exists() else ""

    def test_scans_real_objects_in_bare_repository_without_checkout(self):
        text = self.invoke(1)
        self.assertIn("json-invalid-syntax", text)
        self.assertIn("order.json", text)
        self.assertNotIn("private_material", text)
        self.assertNotIn(DUMMY, text)
        self.assertNotIn("Different starting points", text)
        self.assertEqual(self.fetches[0][-3:], [self.base, self.left, self.right])
        self.assertEqual(self.visits, ["pulls/1", "pulls/2", f"compare/{self.base}...{self.left}?per_page=1",
                                       f"compare/{self.base}...{self.right}?per_page=1", "pulls/1", "pulls/2"])

    def test_different_starting_points_use_the_shared_ancestor(self):
        self.pulls["pulls/2"]["head"]["sha"] = self.base
        self.ancestors = [self.left, self.base]
        text = self.invoke(0)
        self.assertIn("Different starting points", text)
        self.assertIn(f"compare/{self.left}...{self.base}?per_page=1", self.visits)
        self.assertEqual(self.fetches[0][-2:], [self.base, self.left])

    def test_untrusted_inputs_and_wrong_target_fail_before_fetch(self):
        for key, value in (("LEFT_PR", "2"), ("RIGHT_PR", "x"), ("LEFT_PR", "3\n"),
                           ("GITHUB_REPOSITORY", "a/.."), ("GITHUB_REPOSITORY", "bad@github.com/org/shop")):
            with patch.dict(os.environ, {key: value}):
                self.assertEqual(self.invoke(2), "")
        self.assertEqual(self.visits, [])
        for bad in ({"state": "closed"}, {"number": 7}, {"head": {"sha": "x"}},
                    {"base": {"sha": self.base, "ref": "other"}}, {"base": None}):
            with patch.dict(self.pulls["pulls/1"], bad):
                self.assertEqual(self.invoke(2), "")
        self.ancestors = ["bad"]
        self.assertEqual(self.invoke(2), "")
        self.assertFalse(self.fetches)

    def test_stale_review_and_git_error_never_publish_or_leak_tokens(self):
        def changed(path):
            if path == "pulls/2" and self.visits.count(path):
                self.pulls[path]["head"]["sha"] = self.left
            return self.api(path)

        self.assertEqual(self.invoke(2, api=changed), "")
        self.ancestors = [self.base, self.base]

        def fail(args, folder):
            if "fetch" in args:
                raise slop_score.GitError(DUMMY + " private_material")
            return self.offline(args, folder)

        self.assertEqual(self.invoke(2, git=fail), "")
