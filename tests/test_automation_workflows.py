# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep scripts and externally supplied data out of jobs with write permissions."""
import unittest

from test_workflows import WORKFLOWS, job, workflow


class AutomationBoundaries(unittest.TestCase):
    def test_limit_status_writes_to_the_refresh_branch(self):
        self.assertIn("&& github.ref == 'refs/heads/bot/refresh-stats'", job(workflow("ci"), "report"))

    def test_only_read_only_job_collects_metadata_and_runs_project_code(self):
        source = workflow("refresh")
        collect, writer = job(source, "collect"), job(source, "refresh")
        for section in (collect, writer):
            self.assertIn("if: github.ref == 'refs/heads/main'", section)
        self.assertIn("contents: read", collect)
        self.assertNotIn(": write", collect)
        self.assertIn("import refresh_stats", collect)
        self.assertNotIn("|| true", collect)
        self.assertLess(collect.index("unittest discover"), collect.index("actions/upload-artifact@"))
        self.assertIn("needs: collect", writer)
        self.assertIn("artifact-ids: ${{ needs.collect.outputs.artifact }}", writer)
        self.assertIn("ref: ${{ github.sha }}", writer)
        for command in ("python", "scripts/", "npm ", "pip ", "secrets."):
            self.assertNotIn(command, writer)

    def test_refresh_patch_must_round_trip_before_opening_a_pr(self):
        writer = job(workflow("refresh"), "refresh")
        order = ["git apply --index --allow-empty", "--include=README.md", "--include='index/*/*.json'",
                 "--include=docs/feed.xml", 'test -z "$(git diff --cached --summary)"',
                 'git diff --cached --binary --no-ext-diff --no-textconv HEAD | cmp - "$patch"',
                 "peter-evans/create-pull-request@", "base: main", "branch: bot/refresh-stats"]
        positions = [writer.index(piece) for piece in order]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("--unsafe-paths", writer)
        self.assertNotIn("continue-on-error", writer)

    def test_release_binds_notes_and_exact_download_list_to_the_packager(self):
        source = workflow("release")
        package, publish = job(source, "package"), job(source, "publish")
        self.assertIn("artifact: ${{ steps.upload.outputs.artifact-id }}", package)
        self.assertIn("digest: ${{ steps.package.outputs.digest }}", package)
        self.assertIn("artifact-ids: ${{ needs.package.outputs.artifact }}", publish)
        self.assertIn("EXPECTED: ${{ needs.package.outputs.digest }}", publish)
        for section in (package, publish):
            self.assertIn("sha256sum SHA256SUMS ../notes.md | sha256sum", section)
        self.assertIn('test ! -L "$file"', publish)
        self.assertIn('test "$digest" = "$EXPECTED"', publish)
        self.assertIn("find . -mindepth 1 -maxdepth 1 -printf x", publish)
        self.assertLess(publish.index('sha256sum "${files[@]}" | cmp - SHA256SUMS'),
                        publish.index("gh release create"))
        self.assertNotIn("continue-on-error", publish)

    def test_static_review_zip_has_only_the_three_amplify_files_at_the_root(self):
        source = workflow("release")
        package, publish = job(source, "package"), job(source, "publish")
        self.assertIn("'examples/amplify/app/**'", source.split("  push:", 1)[0])
        self.assertIn('review="bundle/assets/anti-slop-review-$version.zip"', package)
        self.assertIn('git archive --format=zip --output="$review" HEAD:examples/amplify/app index.html app.css app.js',
                      package)
        self.assertIn('unzip -tq "$review"', package)
        self.assertIn('unzip -Z1 "$review" | LC_ALL=C sort | cmp', package)
        self.assertIn('unzip -p "$review" "$file" | cmp - "examples/amplify/app/$file"', package)
        self.assertIn('"anti-slop-review-$version.zip" "anti-slop-skills-$version.zip"', publish)
        self.assertIn('${#files[@]} + 1', publish)

    def test_dependency_updates_are_weekly_and_labeler_skips_read_only_events(self):
        updates = (WORKFLOWS.parent / "dependabot.yml").read_text(encoding="utf-8")
        for ecosystem in ("github-actions", "docker"):
            section = updates.split(f'package-ecosystem: "{ecosystem}"', 1)[1].split("package-ecosystem:", 1)[0]
            self.assertIn('interval: "weekly"', section)
        label = job(workflow("labeler"), "label")
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository", label)
        self.assertIn("github.actor != 'dependabot[bot]'", label)
        self.assertNotIn("run:", label)
