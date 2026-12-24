# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check this repository's workflow layout and run the status step with a local gh stub."""
import re
import subprocess
import textwrap
import unittest
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def workflow(name):
    return (WORKFLOWS / f"{name}.yml").read_text(encoding="utf-8")


def job(source, name):
    body = source.split(f"\n  {name}:\n", 1)[1]
    return re.split(r"^  [\w-]+:$", body, maxsplit=1, flags=re.M)[0]


class Workflows(unittest.TestCase):
    def test_external_actions_are_pinned_and_checkouts_discard_credentials(self):
        for path in WORKFLOWS.glob("*.y*ml"):
            source = path.read_text(encoding="utf-8")
            for step in re.split(r"^      - ", source, flags=re.M):
                for ref in re.findall(r"^ *uses: *(.+)$", step, re.M):
                    if ref.startswith("./"):
                        continue
                    with self.subTest(path=path.name, action=ref):
                        self.assertRegex(ref, r"^[\w.-]+/[\w./-]+@[0-9a-f]{40} +# v\d+\.\d+\.\d+$")
                        if ref.startswith("actions/checkout@"):
                            values = re.findall(r"^ +persist-credentials: *(.+)$", step, re.M)
                            self.assertEqual(values, ["false"])

    def test_one_line_values_hold_no_mapping(self):
        # An unquoted colon and space, as in "--only-binary=:all: ruff", makes GitHub reject the whole file.
        for path in WORKFLOWS.glob("*.y*ml"):
            source = re.sub(r"^( *)(?:- )?[\w-]+: *[|>][+-]?\n(?:\1 +.*\n|\n)+", "", path.read_text(encoding="utf-8"),
                            flags=re.M)
            for number, value in enumerate(re.findall(r"^ *(?:- )?[\w-]+: +([^'\"\[{#|>\s].*)$", source, re.M)):
                with self.subTest(path=path.name, value=number):
                    self.assertNotRegex(value.split(" #")[0], r":\s")

    def test_only_dispatched_ci_can_publish_statuses(self):
        ci = workflow("ci")
        self.assertIn("\npermissions:\n  contents: read\n\njobs:", ci)
        for name in ("validate", "browser", "tools"):
            self.assertNotIn("permissions:", job(ci, name))
        report = job(ci, "report")
        self.assertIn("needs: validate", report)
        self.assertIn("if: always() && github.event_name == 'workflow_dispatch'", report)
        self.assertIn("permissions:\n      statuses: write\n    steps:", report)
        self.assertNotRegex(report, r"(?m)^ +(?:- )?uses:")
        for key in ("py39", "current"):
            self.assertIn("result: " + key, job(ci, "validate"))
            self.assertIn("steps.result.outputs." + key, job(ci, "validate"))
            self.assertIn("needs.validate.outputs." + key, report)

    def test_dispatch_preserves_both_check_names_and_fails_closed(self):
        script = textwrap.dedent(job(workflow("ci"), "report").split("run: |", 1)[1])
        stub = 'gh() { printf "%s\\n" "$*"; }\n'
        for first, second, expected in (
            ("success", "failure", ("success", "failure")),
            ("cancelled", "success", ("failure", "success")),
            ("", "", ("failure", "failure")),
        ):
            with self.subTest(py39=first, current=second):
                env = dict(PY39=first, CURRENT=second, GITHUB_REPOSITORY="owner/project",
                           GITHUB_SHA="abc", GITHUB_RUN_ID="42", GITHUB_SERVER_URL="https://github.com")
                result = subprocess.run(["bash", "-ec", stub + script], env=env, check=True,
                                        capture_output=True, text=True, timeout=5)
                lines = result.stdout.splitlines()
                self.assertEqual(len(lines), 2)
                for line, version, state in zip(lines, ("3.9", "3.x"), expected):
                    self.assertIn("api repos/owner/project/statuses/abc ", line)
                    self.assertIn(f"context=validate (Python {version}) ", line)
                    self.assertIn(f"state={state} ", line)

    def test_refresh_dispatch_is_separate_and_only_runs_for_changed_prs(self):
        source = workflow("refresh")
        self.assertIn("\npermissions: {}\n", source)
        refresh, dispatch = job(source, "refresh"), job(source, "dispatch")
        self.assertNotIn("actions: write", refresh)
        self.assertIn("operation: ${{ steps.pr.outputs.pull-request-operation }}", refresh)
        self.assertIn("branch: bot/refresh-stats", refresh)
        self.assertIn("needs: refresh", dispatch)
        self.assertIn("if: needs.refresh.outputs.operation == 'created' || "
                      "needs.refresh.outputs.operation == 'updated'", dispatch)
        self.assertIn("permissions:\n      actions: write\n    steps:", dispatch)
        self.assertNotRegex(dispatch, r"(?m)^ +(?:- )?uses:")
        self.assertIn('gh workflow run ci.yml --repo "$GITHUB_REPOSITORY" --ref bot/refresh-stats', dispatch)

    def test_labeler_skips_forks_and_does_not_check_out_code(self):
        source = workflow("labeler")
        self.assertIn("\non:\n  pull_request:\n", source)
        self.assertIn("\npermissions: {}\n", source)
        self.assertIn("if: github.event.pull_request.head.repo.full_name == github.repository", source)
        self.assertNotIn("actions/checkout", source)
