# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the actual composite step in an unrelated checkout, without a GitHub runner."""
import json
import os
import re
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTION = (ROOT / "action.yml").read_text(encoding="utf-8")
RUN = textwrap.dedent(ACTION.split("run: |", 1)[1])


class Action(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.checkout = self.root / "project"
        self.checkout.mkdir()

    def step(self, expected, **inputs):
        summary, output = self.root / "summary", self.root / "output"
        summary.write_text("")
        output.write_text("")
        env = dict(os.environ, GITHUB_ACTION_PATH=str(ROOT), RUNNER_TEMP=str(self.root),
                   GITHUB_STEP_SUMMARY=str(summary), GITHUB_OUTPUT=str(output))
        keys = re.findall(r"^        (SLOP_\w+): \$\{\{ inputs\.([a-z-]+) \}\}", ACTION, re.M)
        self.assertEqual(len(keys), 6)
        for key, name in keys:
            env[key] = inputs.pop(name.replace("-", "_"), {"paths": ".", "sarif": "false"}.get(name, ""))
        self.assertEqual(inputs, {})
        run = subprocess.run(["bash", "-ec", RUN], cwd=self.checkout, env=env,
                             capture_output=True, text=True, timeout=15)
        self.assertEqual(run.returncode, expected, (run.stdout, run.stderr))
        self.assertFalse(run.stderr)
        self.log = run.stdout
        self.summary = summary.read_text(encoding="utf-8")
        self.outputs = dict(line.split("=", 1) for line in output.read_text().splitlines())

    def test_existing_paths_and_distinct_file_count(self):
        for name in ("notes.md", "a.js", "b.md"):
            (self.checkout / name).write_text("The box is blue.")
        self.step(0, paths="notes.md  a.js\nb.md")
        self.assertEqual(self.outputs["files-scored"], "3")
        self.assertEqual(float(self.outputs["worst-score"]), 0)
        self.assertEqual(self.outputs["sarif-file"], "")
        self.assertIn("[shipping]", self.summary)
        self.assertIn("[code]", self.summary)

    def test_report_and_outputs_survive_a_failed_gate_without_echoing_source(self):
        name = "Release notes.js"
        key = "sk_live_" + "1234567890example"
        (self.checkout / name).write_text(f'const key = "{key}"\n')
        self.step(1, paths=json.dumps([name]), max_score="0", sarif="true")
        path = Path(self.outputs["sarif-file"])
        self.assertEqual(path.parent.parent, self.root)
        data = path.read_text(encoding="utf-8")
        self.assertNotIn(key, self.summary + self.log + data)
        self.assertIn("P003", self.summary)
        self.assertIn("L1", self.summary)
        self.assertGreater(float(self.outputs["worst-score"]), 0)
        self.assertEqual(self.outputs["files-scored"], "1")
        result = json.loads(data)["runs"][0]["results"][0]
        self.assertEqual(result["ruleId"], "P003")
        location = result["locations"][0]["physicalLocation"]
        self.assertEqual(location["artifactLocation"]["uri"], "Release%20notes.js")

    def test_ignored_rules_affect_the_gate_and_sarif(self):
        (self.checkout / "api.py").write_text("DEBUG = True\napp.use(cors());\n")
        self.step(1, max_score="0", domain="shipping")
        self.step(0, max_score="0", domain="shipping", ignore_rules="P001, p004", sarif="true")
        report = json.loads(Path(self.outputs["sarif-file"]).read_text())
        self.assertEqual(report["runs"][0]["results"], [])
        self.assertEqual(report["runs"][0]["properties"]["ignoredRules"], ["P001", "P004"])
        self.assertEqual(float(self.outputs["worst-score"]), 0)

    def test_values_are_data_and_workflow_commands_are_disabled(self):
        name = "--list-rules"
        (self.checkout / name).write_text("The box is blue.")
        self.step(0, paths=name, domain="writing")
        self.assertEqual(self.outputs["files-scored"], "1")
        self.step(0, paths=json.dumps(["missing\n````\n::warning::filename.md"]))
        token = self.log.splitlines()[0].split("::")[-1]
        self.assertTrue(self.log.startswith(f"::stop-commands::{token}\n"))
        self.assertTrue(self.log.endswith(f"::{token}::\n"))
        self.assertEqual(self.summary.count("```"), 2)
        self.assertIn("skipped", self.summary)

    def test_changed_since_uses_the_files_repository(self):
        def git(*args):
            subprocess.run(["git", *args], cwd=self.checkout, check=True, capture_output=True)
        git("init")
        file = self.checkout / "api.py"
        file.write_text("DEBUG = True\n")
        git("add", "api.py")
        git("-c", "user.name=ci", "-c", "user.email=ci@example.invalid", "commit", "-m", "base")
        self.step(0, changed_since="HEAD", max_score="0")
        self.assertEqual(self.outputs["files-scored"], "0")
        file.write_text("DEBUG = True\nx = 3\n")
        self.step(0, changed_since="HEAD", max_score="0")
        self.assertEqual(self.outputs["files-scored"], "1")
        self.assertNotIn("P004", self.summary)

    def test_invalid_inputs_exit_two(self):
        for inputs in (dict(paths="[]"), dict(paths='["x", 3]'), dict(sarif="yes"),
                       dict(max_score="nan"), dict(ignore_rules="W999"), dict(changed_since="--help")):
            with self.subTest(**inputs):
                self.step(2, **inputs)
                self.assertIn("Slop score", self.summary)
                self.assertFalse(self.outputs)


if __name__ == "__main__":
    unittest.main()
