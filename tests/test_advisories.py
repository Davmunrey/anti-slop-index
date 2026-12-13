# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep public tool versions in sync and exercise advisory checks with synthetic replies."""
import http.client
import io
import json
import os
import re
import runpy
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from scorer import advisories, web

ROOT = Path(__file__).resolve().parents[1]


class PublicToolPins(unittest.TestCase):
    def sync(self, root, *args):
        script = str(root / ".github/tools/sync.py")
        with patch.object(sys, "argv", [script, *args]), redirect_stdout(io.StringIO()):
            runpy.run_path(script, run_name="__main__")

    def test_dependabot_manifests_match_the_workflows_and_advisory_pins(self):
        self.sync(ROOT)

    def test_sync_checks_before_writing_and_rejects_ranges(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for folder in (".github/tools", ".github/workflows"):
                shutil.copytree(ROOT / folder, root / folder)
            (root / "scorer").mkdir()
            shutil.copyfile(ROOT / "scorer/advisories.py", root / "scorer/advisories.py")
            requirements = root / ".github/tools/requirements.txt"
            requirements.write_text(re.sub(r"ruff==.*", "ruff==123.4.5", requirements.read_text()))
            review = root / ".github/workflows/review.yml"
            before = review.read_bytes()
            with self.assertRaisesRegex(SystemExit, "sync.py --write"):
                self.sync(root)
            self.assertEqual(review.read_bytes(), before)
            self.sync(root, "--write")
            self.assertIn(b"ruff==123.4.5", review.read_bytes())
            self.assertIn(b'"ruff", "123.4.5"', (root / "scorer/advisories.py").read_bytes())
            self.sync(root)
            package = root / ".github/tools/package.json"
            data = json.loads(package.read_bytes())
            data["devDependencies"]["oxlint"] = "^1.0.0"
            package.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "exact version for oxlint"):
                self.sync(root, "--write")

    def test_exact_pins_match_workflow_tools_and_the_optional_trazum_cli(self):
        # Match package pins, including scoped npm names, without treating action SHAs as packages.
        packages = re.compile(r"(?<![\w@./-])((?:@[\w.-]+/)?[\w.-]+)(==|@)(\d+\.\d[\w.+-]*)")
        expected = set()
        for workflow in (ROOT / ".github/workflows").glob("*.yml"):
            for name, separator, version in packages.findall(workflow.read_text(encoding="utf-8")):
                expected.add(("PyPI" if separator == "==" else "npm", name, version))
        guide = (ROOT / "examples/console/trazum.md").read_text(encoding="utf-8")
        cli = re.findall(r"TrazumAPP/Trazum/tree/v(\d+\.\d+\.\d+)/packages/cli\b", guide)
        cli.extend(re.findall(r"@trazum/cli@(\d+\.\d+\.\d+)\b", guide))
        self.assertTrue(cli)
        expected.update(("npm", "@trazum/cli", version) for version in cli)
        self.assertCountEqual(advisories.PINS, expected)


def batch(first):
    return {"results": [first] + [{} for _ in advisories.PINS[1:]]}


class AdvisoryChecks(unittest.TestCase):
    def setUp(self):
        secure = patch("http.client.HTTPSConnection")
        self.https = secure.start()
        self.addCleanup(secure.stop)
        self.conn = self.https.return_value
        self.reply = self.conn.getresponse.return_value
        self.reply.status = 200
        self.headers = {}
        self.reply.getheader.side_effect = self.headers.get

    def cli(self, expected, *args):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(web.code_main(["advisories", *args]), expected)
        self.assertEqual(err.getvalue(), "")
        self.assertNotIn("private_marker", out.getvalue())
        return json.loads(out.getvalue()) if "--json" in args else out.getvalue()

    def test_preview_and_invalid_options_make_no_connections(self):
        self.assertIn("Offline preview", self.cli(0))
        data = self.cli(0, "--json")
        self.assertEqual(data, {"status": "preview", "tools": [
            {"ecosystem": system, "name": name, "version": version} for system, name, version in advisories.PINS]})
        for option in ("--ref", "--package", "--url"):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as result:
                advisories.main(["--refresh", option])
            self.assertEqual(result.exception.code, 2)
        self.https.assert_not_called()

    def test_only_fixed_public_versions_go_to_the_two_services(self):
        pins = advisories.PINS
        self.reply.read.side_effect = [json.dumps(batch({})).encode()] + [b"[]"] * len(pins)
        with patch.dict(os.environ, {"GH_TOKEN": "private_marker", "GITHUB_TOKEN": "private_marker"}):
            result = self.cli(0, "--refresh", "--json")
        self.assertEqual(result["status"], "no_matches")
        self.assertEqual(datetime.fromisoformat(result["checked_at"]).utcoffset(), timedelta(0))
        self.assertEqual(len(result["tools"]), len(pins))
        for tool in result["tools"]:
            self.assertEqual((tool["osv"], tool["github"]), ([], []))
        self.assertEqual([call.args for call in self.https.call_args_list],
                         [("api.osv.dev",)] + [("api.github.com",)] * len(pins))
        self.assertEqual(self.conn.close.call_count, len(pins) + 1)
        requests = self.conn.request.call_args_list
        self.assertEqual(len(requests), len(pins) + 1)
        headers = {"User-Agent": "anti-slop-maintenance", "Accept": "application/json"}
        method, path, body, sent = requests[0].args
        self.assertEqual((method, path, sent), ("POST", "/v1/querybatch", {**headers, "Content-Type": "application/json"}))
        self.assertEqual(json.loads(body), {"queries": [
            {"package": {"ecosystem": system, "name": name}, "version": version} for system, name, version in pins]})
        for index, (system, name, version) in enumerate(pins, start=1):
            method, path, body, sent = requests[index].args
            parts = urlsplit(path)
            self.assertEqual((method, parts.path, body, sent), ("GET", "/advisories", None, headers))
            self.assertEqual(parse_qs(parts.query), {
                "ecosystem": ["pip" if system == "PyPI" else "npm"], "affects": [f"{name}@{version}"],
                "type": ["reviewed"], "is_withdrawn": ["false"], "per_page": ["100"]})

    def test_matches_preserve_each_source_but_only_print_each_link_once(self):
        shared = "GHSA-p222-m333-w444"
        osv = batch({"vulns": [{"id": shared}, {"id": "OSV-222"}, {"id": shared}]})
        github = [{"ghsa_id": shared, "summary": "private_marker"}]
        replies = [osv, github] + [[] for _ in advisories.PINS[1:]]
        with patch.object(advisories, "_request", side_effect=replies):
            data = self.cli(1, "--refresh", "--json")
        self.assertEqual(data["status"], "review")
        self.assertEqual(data["tools"][0]["osv"], [shared, "OSV-222"])
        self.assertEqual(data["tools"][0]["github"], [shared])
        with patch.object(advisories, "_request", side_effect=replies):
            text = self.cli(1, "--refresh")
        self.assertIn("https://github.com/advisories/" + shared, text)
        self.assertEqual(text.count(shared), 1)
        self.assertIn("https://osv.dev/vulnerability/OSV-222", text)

    def test_unavailable_source_keeps_other_results_and_overrides_match_status(self):
        osv = batch({"vulns": [{"id": "OSV-987"}]})
        failures = [http.client.BadStatusLine("private_marker"), TimeoutError("private_marker")]
        responses = [osv, *failures] + [[] for _ in advisories.PINS[2:]]
        with patch.object(advisories, "_request", side_effect=responses):
            result = self.cli(2, "--refresh", "--json")
        self.assertEqual(result["status"], "incomplete")
        first, second, third = result["tools"][:3]
        self.assertEqual(first["osv"], ["OSV-987"])
        self.assertIsNone(first["github"])
        self.assertIsNone(second["github"])
        self.assertEqual(third["github"], [])
        replies = [OSError("private_marker"), [{"ghsa_id": "GHSA-123"}]] + [[] for _ in advisories.PINS[1:]]
        with patch.object(advisories, "_request", side_effect=replies):
            text = self.cli(2, "--refresh")
        self.assertIn("osv unavailable", text)
        self.assertIn("https://github.com/advisories/GHSA-123", text)

    def test_partial_or_malformed_batch_never_means_no_matches(self):
        for raw in ([], {}, {"results": []}, batch(None), dict(batch({}), error="invalid"), batch({"next_page_token": 0}), batch({"error": "private_marker"}),
                    batch({"next_page_token": "private_marker"}), batch({"vulns": {}}),
                    batch({"vulns": [1]}), batch({"vulns": [{"id": "../private_marker"}]})):
            replies = [raw] + [[] for _ in advisories.PINS]
            with self.subTest(raw=raw), patch.object(advisories, "_request", side_effect=replies):
                result = self.cli(2, "--refresh", "--json")
            for tool in result["tools"]:
                self.assertIsNone(tool["osv"])
                self.assertEqual(tool["github"], [])

    def test_no_redirects_retries_or_partial_page_results(self):
        for status, headers in ((200, {"Transfer-Encoding": "chunked", "Content-Length": "2"}), (301, {}), (403, {}), (429, {}), (503, {}), (200, {"Content-Range": "bytes 0-1/4"}),
                                (200, {"Link": '<https://other.invalid/>; rel="next"'})):
            self.reply.status = status
            self.headers.clear()
            self.headers.update(headers)
            with self.subTest(status=status, headers=headers), self.assertRaises(ValueError):
                advisories._github(*advisories.PINS[0])
            self.https.assert_called_once()
            self.conn.close.assert_called_once()
            self.reply.read.assert_not_called()
            self.https.reset_mock()

    def test_response_limits_duplicate_fields_and_invalid_identifiers(self):
        limit = advisories._LIMIT
        self.reply.read.return_value = b"[]".ljust(limit)
        self.headers["Content-Length"] = str(limit)
        self.assertEqual(advisories._github(*advisories.PINS[0]), [])
        self.reply.read.assert_called_once_with(limit + 1)
        self.headers.clear()
        for data, length in ((b"[]", "3"), (b"[]".ljust(limit + 1), None), (b"\xff", None),
                             (b'[{"ghsa_id":"A1","ghsa_id":"A2"}]', None), (b"[NaN]", None),
                             (b'[{"ghsa_id":"bad/path"}]', None), (b'[{"id":"OSV-1"}]', None)):
            self.reply.read.return_value = data
            self.headers["Content-Length"] = length
            with self.subTest(size=len(data), length=length), self.assertRaises(ValueError):
                advisories._github(*advisories.PINS[0])


class DailyMaintenance(unittest.TestCase):
    def test_schedule_has_only_read_access_and_retains_partial_reports(self):
        flow = (ROOT / ".github/workflows/maintenance.yml").read_text(encoding="utf-8")
        for marker in ('cron: "23 6 * * *"', "contents: read", "persist-credentials: false",
                       "refs/heads/main", "advisories.report(True)", "scripts/bug_reports.py", "retention-days: 30"):
            self.assertIn(marker, flow)
        for marker in (": write", "pull_request", "secrets.", "continue-on-error", "github.token"):
            self.assertNotIn(marker, flow)
        self.assertEqual(flow.count("if: always() && steps.versions.outcome != 'skipped'"), 2)
