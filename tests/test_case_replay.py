# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify local pairs, scope of analysis and the exact fields safe to export."""
import io
import json
import os
import tempfile
import unittest
import uuid
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scorer import business, case_replay, web


def pair():
    return {"version": 1,
            "example": {"file": "fixture_only/merchant.py", "function": "merchant_total", "args": [1000017],
                        "kwargs": {"fee": 6001}, "expected": 994016},
            "original": "def merchant_total(n, *, fee):\n    return n + fee",
            "corrected": "def merchant_total(n, *, fee):\n    return n - fee"}


class Replay(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.path = Path(scratch.name) / "merchant-file.json"
        self.args = ["--replay", str(self.path)]

    def cli(self, *args, status=0, error=False):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(web.code_main(["cases", *args]), status, err.getvalue())
        self.assertEqual(bool(err.getvalue()), error)
        self.assertEqual(bool(out.getvalue()), not error)
        text = out.getvalue() + err.getvalue()
        inspected = text
        if not error and "--replay" in args and "--json" in args:
            data = json.loads(text)
            self.assertRegex(data.pop("replay_id"), "^[a-f0-9]{32}$")
            inspected = json.dumps(data)
        for secret in ("merchant", "fixture_only", "n - fee", "n + fee", "1000017", "994016", "\x1b"):
            self.assertNotIn(secret, inspected)
        return text

    def write(self, data):
        self.path.write_text(json.dumps(data), encoding="utf-8")

    def test_templates_replay_the_same_contracts(self):
        cases = json.loads(self.cli("--rule", "LOGIC001", "--json"))["cases"]
        self.assertEqual(len(cases), 12)
        for case in cases:
            raw = self.cli("--template", "--id", case["id"])
            self.assertEqual(json.loads(raw), {"version": 1, "example": case["example"],
                                                "original": case["source"], "corrected": case["corrected"]})
            self.path.write_text(raw, encoding="utf-8")
            data = json.loads(self.cli(*self.args, "--json"))
            self.assertEqual(data["status"], "matched")
            self.assertEqual(data["original"]["findings"][0]["line"], case["line"])

    def test_local_shipping_helper_replay_keeps_the_invoice_private(self):
        fixture = Path(__file__).resolve().parents[1] / "examples/maintenance/invoice.json"
        self.path.write_bytes(fixture.read_bytes())
        with patch.object(web, "existing_file", wraps=web.existing_file) as opened, \
                patch("subprocess.Popen", side_effect=AssertionError), patch("socket.socket", side_effect=AssertionError):
            data = json.loads(self.cli(*self.args, "--json"))
        opened.assert_called_once()
        self.assertEqual(data["status"], "matched")
        self.assertEqual(data["original"]["findings"], [{"rule": "LOGIC001", "case": 1, "line": 5}])
        self.assertEqual(data["corrected"]["result"], "match")
        data.pop("replay_id")
        for private in ("invoice", "free", "threshold", "5000", "399"):
            self.assertNotIn(private, json.dumps(data))

    def test_summary_is_an_allowlist_and_draft_is_local(self):
        self.write(pair())
        with patch("subprocess.Popen", side_effect=AssertionError), patch("socket.socket", side_effect=AssertionError):
            parsed, check = case_replay.replay(self.path)
            self.assertEqual(parsed, pair())
            self.assertIn("problem", check["original"]["findings"][0])
            data = json.loads(self.cli(*self.args, "--json"))
            token = data.pop("replay_id")
            self.assertEqual((uuid.UUID(hex=token).version, len(token)), (4, 32))
            self.assertNotEqual(token, json.loads(self.cli(*self.args, "--json"))["replay_id"])
            self.assertEqual(data, {
                "version": 1, "scope": "business-replay", "status": "matched",
                "original": {"status": "findings", "examples_checked": 1, "result": "mismatch",
                             "findings": [{"rule": "LOGIC001", "case": 1, "line": 2}]},
                "corrected": {"status": "passed", "examples_checked": 1, "result": "match", "findings": []}})
            summary = self.cli(*self.args)
            draft = self.cli(*self.args, "--report")
            self.assertIn(summary, draft)
            self.assertIn("Nothing was sent", draft)
            self.assertIn("Original LOGIC001 on line 2", draft)
            self.assertIn("Correction no findings", draft)

    def test_unexpected_and_unsupported_results_are_distinct(self):
        data = pair()
        for change in ({"original": data["corrected"]}, {"corrected": data["original"]},
                       {"original": data["corrected"], "corrected": data["original"]}):
            self.write(dict(data, **change))
            self.assertEqual(json.loads(self.cli(*self.args, "--json", status=1))["status"], "mismatch")
        for side in ("original", "corrected"):
            self.write(dict(data, **{side: "def merchant_total(n, *, fee): return unknown(n)"}))
            result = json.loads(self.cli(*self.args, "--json", status=2))
            self.assertEqual(result["status"], "incomplete")
            self.assertEqual(result[side], {"status": "incomplete", "result": "unknown",
                                            "examples_checked": 0, "findings": []})
            self.assertIn("incomplete", self.cli(*self.args, "--report", status=2))

    def test_no_execution_or_project_file_lookup(self):
        data = pair()
        marker = self.path.with_name("unexpected")
        data["original"] = f'open({str(marker)!r}, "w").close()\n' + data["original"]
        self.write(data)
        with patch.object(web, "existing_file", wraps=web.existing_file) as opened:
            self.assertIn("LOGIC001 on line 3", self.cli(*self.args))
            opened.assert_called_once()
            self.assertEqual(opened.call_args.args[0], self.path)
        self.assertFalse(marker.exists())

    def test_strict_envelope_and_shared_example_grammar(self):
        data = pair()
        for change in ({"version": True}, {"version": 1.0}, {"version": 2}, {"extra": "merchant"},
                       {"example": []}, {"example": dict(data["example"], file="../merchant.py")},
                       {"example": dict(data["example"], expected=float("nan"))},
                       {"example": dict(data["example"], expected="merchant")},
                       {"original": []}, {"corrected": " "}, {"original": "\ud801"}, {"corrected": "\0"}):
            self.write(dict(data, **change))
            self.cli(*self.args, "--json", status=2, error=True)
        blob = json.dumps(data).encode()
        for raw in (b"[]", b"\xff", b"[" * 2000, b'{"version":1,' + blob[1:],
                    blob.replace(b'"fee":', b'"fee":6001,"fee":'), blob.ljust(business.LIMIT + 1)):
            self.path.write_bytes(raw)
            self.cli(*self.args, "--report", status=2, error=True)
        self.path.write_bytes((b"\xef\xbb\xbf" + blob).ljust(business.LIMIT))
        self.cli(*self.args)
        with patch.object(web, "existing_file", return_value=io.BytesIO(blob.ljust(business.LIMIT + 1))):
            self.cli(*self.args, status=2, error=True)

    def test_regular_files_only(self):
        self.cli(*self.args, status=2, error=True)
        self.cli("--replay", str(self.path.parent), status=2, error=True)
        if hasattr(os, "mkfifo"):
            os.mkfifo(self.path)
            with patch.object(web, "existing_file", side_effect=AssertionError):
                self.cli(*self.args, status=2, error=True)
            self.path.unlink()
        self.write(pair())
        link = self.path.with_name("alias.json")
        link.symlink_to(self.path)
        self.cli("--replay", str(link), status=2, error=True)
        link.unlink()
        os.link(self.path, link)
        self.cli(*self.args, status=2, error=True)

    def test_options_are_exclusive_and_never_echo_inputs(self):
        self.write(pair())
        template = ["--template", "--id", "discount-example"]
        for extra in (["--language", "py"], ["--check"], ["--rule", "LOGIC001"], ["--keyword", "discount"],
                      ["--outcome", "detected"], ["--id", "discount-example"], ["--template"], self.args):
            for command in (template, self.args):
                self.cli(*command, *extra, status=2, error=True)
        for command in (["--template"], ["--template", "--id", "discount"], [*template, "--json"],
                        [*template, "--report"], [*self.args, "--json", "--report"],
                        ["--replay", "merchant\x1b[31m", "--merchant"]):
            self.cli(*command, status=2, error=True)
