# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the optional viewer stack offline, including its resolved header policy."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "infra/amplify"
TEMPLATE = json.loads((GUIDE / "viewer.json").read_text(encoding="utf-8"))
RESOURCES = TEMPLATE["Resources"]


class AmplifyInfrastructure(unittest.TestCase):
    def test_only_manual_static_hosting_without_credentials_or_builds(self):
        self.assertEqual(set(TEMPLATE), {"AWSTemplateFormatVersion", "Description", "Resources", "Outputs"})
        self.assertEqual(TEMPLATE["AWSTemplateFormatVersion"], "2010-09-09")
        self.assertEqual(set(RESOURCES), {"Viewer", "Preview"})
        for name, kind in (("Viewer", "App"), ("Preview", "Branch")):
            resource = RESOURCES[name]
            self.assertEqual(set(resource), {"Type", "Properties"})
            self.assertEqual(resource["Type"], "AWS::Amplify::" + kind)
        app = RESOURCES["Viewer"]["Properties"]
        self.assertEqual(set(app), {"Name", "Platform", "CustomHeaders"})
        self.assertEqual(app["Name"], {"Ref": "AWS::StackName"})
        self.assertEqual(app["Platform"], "WEB")
        branch = RESOURCES["Preview"]["Properties"]
        self.assertEqual(set(branch), {"BranchName", "AppId", "EnableAutoBuild", "EnablePullRequestPreview", "Stage"})
        self.assertEqual(branch["BranchName"], "preview")
        self.assertEqual(branch["AppId"], {"Fn::GetAtt": ["Viewer", "AppId"]})
        self.assertEqual(branch["Stage"], "DEVELOPMENT")
        self.assertIs(branch["EnableAutoBuild"], False)
        self.assertIs(branch["EnablePullRequestPreview"], False)

    def test_all_paths_get_the_same_headers_as_the_reviewed_viewer(self):
        policy = RESOURCES["Viewer"]["Properties"]["CustomHeaders"]
        self.assertEqual(set(policy), {"Fn::Join"})
        separator, lines = policy["Fn::Join"]
        actual = separator.join(lines)
        reviewed = (ROOT / "examples/amplify/customHttp.yml").read_text(encoding="utf-8")
        self.assertEqual(actual, reviewed)
        for rule in ("pattern: '**'", "connect-src 'none'", "frame-ancestors 'none'", "must-revalidate"):
            self.assertIn(rule, actual)

    def test_outputs_use_deployed_identifiers_and_https_with_the_trailing_slash(self):
        outputs = TEMPLATE["Outputs"]
        self.assertEqual(set(outputs), {"AppId", "BranchName", "ViewerUrl"})
        self.assertEqual(outputs["AppId"]["Value"], RESOURCES["Preview"]["Properties"]["AppId"])
        self.assertEqual(outputs["BranchName"]["Value"], {"Fn::GetAtt": ["Preview", "BranchName"]})
        self.assertEqual(outputs["ViewerUrl"]["Value"], {
            "Fn::Sub": "https://${Preview.BranchName}.${Viewer.DefaultDomain}/"})
        guide = (GUIDE / "README.md").read_text(encoding="utf-8")
        for key in outputs:
            self.assertIn(f"`{key}`", guide)
        self.assertIn("file://infra/amplify/viewer.json", guide)
        self.assertIn("AMPLIFY_HEADERS=1", guide)
