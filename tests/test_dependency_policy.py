# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review automation must be auditable without installing dependencies."""
import json
import re
import unittest

from test_workflows import WORKFLOWS, workflow


class DependencyPolicy(unittest.TestCase):
    def test_scans_use_the_same_release_and_never_build_the_patch(self):
        flow = workflow("codeql")
        refs = re.findall(r"github/codeql-action/(?:init|analyze)@([0-9a-f]{40})", flow)
        self.assertEqual(len(refs), 2)
        self.assertEqual(refs[0], refs[1])
        self.assertIn("language: [actions, javascript-typescript, python]", flow)
        self.assertIn("queries: security-extended", flow)
        self.assertIn("build-mode: none", flow)
        self.assertIn("security-events: write", flow)
        self.assertIn("pull_request:", flow)
        for unsafe in ("pull_request_target", "contents: write", "secrets.", "run: "):
            self.assertNotIn(unsafe, flow)

    def test_updates_cover_ci_tools_and_require_scans(self):
        policy = (WORKFLOWS.parent / "dependabot.yml").read_text()
        for eco in ("npm", "pip", "github-actions", "docker"):
            self.assertEqual(policy.count(f'package-ecosystem: "{eco}"'), 1)
        self.assertEqual(policy.count('directories: ["/", "/.github/tools"]'), 2)
        rules = json.loads((WORKFLOWS.parent / "main-rules.json").read_text())
        checks, = [rule["parameters"]["required_status_checks"] for rule in rules["rules"]
                   if rule["type"] == "required_status_checks"]
        self.assertLessEqual({"Analyze actions", "Analyze python", "Analyze javascript-typescript",
                              "Owner approval", "CI required", "Review result"},
                             {item["context"] for item in checks})
