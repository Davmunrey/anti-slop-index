# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the release guardrails with local data and a stand-in for the GitHub CLI."""
import json
from pathlib import Path
import re
import subprocess
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")


class Release(unittest.TestCase):
    def test_release_metadata_and_install_commands_agree(self):
        version = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn(f'version: "{version}"', citation)
        date = re.search(r'date-released: "([0-9-]+)"', citation).group(1)
        self.assertIn(f"## {version} ({date})", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertIn(f'version = "{version}"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        for path in ["README.md", "scorer/README.md", f"releases/v{version}.md"]:
            self.assertIn(f"anti-slop-index@v{version}", (ROOT / path).read_text(encoding="utf-8"))

    def step(self, job, **env):
        body = WORKFLOW.split(f"\n  {job}:\n", 1)[1].split("\n  publish:\n", 1)[0]
        script = textwrap.dedent(body.split("run: |\n", 1)[1])
        stand_in = """
        gh() {
          if [[ "$1" == api ]]; then
            echo "$2" >&2
            printf '%s\\n' "$REPLY"
          else
            echo "$*"
          fi
        }
        """
        return subprocess.run(["bash", "-ec", textwrap.dedent(stand_in) + script], cwd=ROOT,
                              capture_output=True, text=True, timeout=5,
                              env=dict(GITHUB_REPOSITORY="owner/demo", GITHUB_SHA="abc123", **env))

    def test_only_success_on_the_push_commit_allows_publication(self):
        for result in ("success", "failure", "cancelled", "skipped"):
            run = self.step("checks", REPLY=result)
            self.assertIn("workflows/ci.yml/runs?event=push&branch=main&head_sha=abc123", run.stderr)
            self.assertEqual(run.returncode == 0, result == "success", run.stderr)

    def test_publication_requires_new_notes_a_new_tag_and_trusted_main(self):
        publish = WORKFLOW.split("\n  publish:\n", 1)[1]
        self.assertIn("needs: [package, checks]", publish)
        self.assertIn("github.event_name == 'push' && github.ref == 'refs/heads/main'", publish)
        self.assertIn("needs.package.outputs.publish == 'yes'", publish)
        self.assertNotIn("actions/checkout", publish)
        self.assertEqual(WORKFLOW.count("contents: write"), 1)
        self.assertIn("--diff-filter=A", WORKFLOW)
        for tag, reply in [("v1.2.3", "refs/tags/v1.2.3"), ("latest", "")]:
            run = self.step("publish", TAG=tag, REPLY=reply)
            self.assertNotEqual(run.returncode, 0)
            self.assertNotIn("release create", run.stdout)
        run = self.step("publish", TAG="v1.2.3", REPLY="refs/tags/v1.2.30")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("release create v1.2.3 --repo owner/demo --target abc123", run.stdout)
