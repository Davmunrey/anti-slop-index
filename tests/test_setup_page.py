# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The setup page must hand out the reviewed templates and state the published scores."""
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bench_page  # noqa: E402
import setup_page  # noqa: E402

EXAMPLES = ROOT / "examples" / "pr-review"
CALL = "    uses: Davmunrey/anti-slop-index/.github/workflows/"
GRANT = ["    permissions:", "      contents: read", "      pull-requests: write"]


class SetupPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = setup_page.workflows()
        cls.page = (ROOT / "docs/setup/index.html").read_text(encoding="utf-8")

    def test_one_review_is_the_published_template(self):
        for key, name in (("model", "model-review.yml"), ("static", "anti-slop.yml")):
            with self.subTest(key=key):
                self.assertEqual(self.files[key], (EXAMPLES / name).read_text(encoding="utf-8"))

    def test_both_reviews_keep_each_job_and_its_permissions(self):
        head, jobs = self.files["both"].split("\njobs:\n")
        self.assertIn("\npermissions: {}\n", head)
        for name in ("opened", "reopened", "ready_for_review", "synchronize", "created"):
            self.assertIn(name, head)
        model, static = jobs.split("\n\n")
        for job, name, call in ((model, "model", "model-review.yml@v"), (static, "static", "review.yml@v")):
            with self.subTest(job=name):
                rows = job.rstrip().splitlines()
                self.assertEqual(rows[:4], [f"  {name}:", *GRANT])
                self.assertEqual(len(rows), 5)
                self.assertTrue(rows[4].startswith(CALL + call))

    def test_a_private_repository_only_changes_the_model(self):
        added = f"    with:\n      model: {setup_page.SMALL_MODEL}\n"
        for key in ("model", "both"):
            with self.subTest(key=key):
                small = self.files[key + "-small"]
                self.assertEqual(small.count(added), 1)
                self.assertEqual(small.replace(added, ""), self.files[key])
                self.assertRegex(small, r"/model-review\.yml@\S+\n    with:\n")

    def test_a_template_that_never_calls_the_model_review_is_refused(self):
        read = setup_page._template
        broken = lambda name: read(name).replace("/model-review.yml@", "/other.yml@")  # noqa: E731
        with patch.object(setup_page, "_template", broken), self.assertRaisesRegex(ValueError, "once"):
            setup_page.workflows()

    def test_no_workflow_runs_code_or_reads_a_secret(self):
        for key, text in self.files.items():
            for word in ("pull_request_target", "secrets", "checkout", "run:", "steps:", "contents: write"):
                with self.subTest(key=key, word=word):
                    self.assertNotIn(word, text)

    def test_the_page_carries_these_files_and_makes_no_requests(self):
        data = re.search(r'<script type="application/json" id="workflows">(.+?)</script>', self.page)[1]
        self.assertEqual(json.loads(data), self.files)
        self.assertIn("connect-src 'none'", self.page)
        self.assertIn("form-action 'none'", self.page)

    def test_the_everyday_score_comes_first(self):
        text = setup_page.expectations()
        self.assertIn(text, self.page)
        sets = bench_page.rows()
        for pick in (bench_page.introduced, bench_page.headline):
            report = pick(sets)["report"]
            self.assertIn(f'{report["defects"]} ', text)
            self.assertIn(f'{round(report["recall"] * 100)}%', text)
            self.assertIn(f'{round(report["precision"] * 100)}%', text)
        self.assertLess(text.index("brought a bug in"), text.index("undid a fix"))


if __name__ == "__main__":
    unittest.main()
