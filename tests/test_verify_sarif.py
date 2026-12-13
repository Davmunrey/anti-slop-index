# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Caller-selected SARIF data can add advice, never grant approval or invoke a tool."""
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scorer import verify_sarif as sarif
from scorer.verify import main


def result(name="src/main.py", line=2, **extra):
    return {"ruleId": "PRIVATE-ID", "message": {"text": "PRIVATE-MESSAGE"},
            "locations": [{"physicalLocation": {
                "artifactLocation": {"uri": name},
                "region": {"startLine": line, "snippet": {"text": "PRIVATE-CONTENT"}}}}],
            **extra}


def run(name="CodeQL", **extra):
    return {"tool": {"driver": {"name": name}}, "results": [result()], **extra}


def document(*runs):
    return {"version": "2.1.0", "runs": list(runs)}


class SarifTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        Path("src").mkdir()
        self.path = Path("src/main.py")
        self.path.write_bytes("# PRIVATE-SOURCE\r\n😀b\r\n".encode())
        self.report = {"file": "./src/main.py", "status": "passed", "findings": []}
        self.reports = [self.report]

    def write(self, data, path="review.sarif"):
        Path(path).write_text(json.dumps(data), encoding="utf-8")
        return path

    def reject(self, files, stale=False):
        with self.assertRaises(ValueError) as raised:
            sarif.apply(files, self.reports)
        self.assertEqual(str(raised.exception), sarif._STALE if stale else sarif._INVALID)
        self.assertNotIn("advice", self.report)

    def test_multiple_reports_preserve_decision_deduplicate_and_hide_all_input_text(self):
        a = self.write(document(run("GITLeaks"), run("PRIVATE-TOOL"), run("Gitleaks")))
        b = self.write(document(run("jscpd"), run("CodeQL")), "other.json")
        self.report.update(status="incomplete", findings=[1], advice=["existing"])
        self.assertEqual(sarif.apply([a, b], self.reports), 4)
        self.assertEqual((self.report["status"], self.report["findings"]), ("incomplete", [1]))
        self.assertNotIn("PRIVATE", str(self.report))
        existing, *items = self.report["advice"]
        self.assertEqual(existing, "existing")
        for position, label in enumerate(("Gitleaks", "An external tool", "jscpd", "CodeQL")):
            item = items[position]
            self.assertEqual((item["line"], item["column"], item["rule"]), (2, 1, "SARIF001"))
            self.assertTrue(item["external"] and item["fix"] and item["problem"].startswith(label))
            self.assertIsNone(item["reference"])

    def test_explicit_targets_only_and_no_locations_for_clean_or_suppressed_results(self):
        other = Path("src/other file.c")
        other.write_bytes(b"test")
        second = dict(file=str(other.absolute()), status="passed", findings=[])
        self.reports.append(second)
        skip = [result("missing-secret.c"), result(kind="pass"), result(baselineState="absent"),
                result(suppressions=[{"status": "accepted"}])]
        self.assertEqual(sarif.apply([], self.reports), 0)
        clean = self.write(document(run(results=[]), run(results=skip)))
        self.assertEqual(sarif.apply([clean], self.reports), 0)
        self.assertNotIn("advice", self.report)
        selected = result("./src/other%20file.c", 1, suppressions=[{"status": "rejected"}])
        selected["locations"].extend(result()["locations"])
        path = self.write(document(run("clang", results=[selected], invocations=[{"executionSuccessful": True}])))
        self.assertEqual(sarif.apply([path], self.reports), 2)
        self.assertEqual([report["advice"][0]["line"] for report in self.reports], [2, 1])

    def test_gcc_working_directory_and_ruff_absolute_uri_must_match_local_root(self):
        item = result()
        location = item["locations"][0]["physicalLocation"]["artifactLocation"]
        location["uriBaseId"] = "PWD"
        source = run("GNU C++17", results=[item], originalUriBaseIds={"PWD": {"uri": "file:///unrelated/"}})
        self.reject([self.write(document(source))])
        source["originalUriBaseIds"]["PWD"]["uri"] = Path.cwd().as_uri() + "/"
        ruff = run("ruff", results=[result(self.path.absolute().as_uri())])
        self.assertEqual(sarif.apply([self.write(document(source, ruff))], self.reports), 2)
        self.assertEqual([a["problem"].split()[0] for a in self.report["advice"]], ["GCC", "Ruff"])
        self.assertNotIn("PRIVATE", str(self.report))
        del self.report["advice"]
        location["uriBaseId"] = "unrecognized"
        self.reject([self.write(document(source))])
        for uri in ("file:///unrelated/main.py", Path.cwd().as_uri() + "/%2E%2E/outside.py"):
            self.reject([self.write(document(run(results=[result(uri)])))])

    def test_indexed_artifacts_verify_digest_and_source_root(self):
        item = result()
        location = item["locations"][0]["physicalLocation"]
        location["artifactLocation"] = {"index": 0}
        hashes = {"sha-256": hashlib.sha256(self.path.read_bytes()).hexdigest()}
        artifact = {"location": {"uri": "src/main.py", "uriBaseId": "%SRCROOT%"}, "hashes": hashes}
        data = document(run(results=[item], artifacts=[artifact]))
        for index in (-1, 1, False, "0"):
            location["artifactLocation"]["index"] = index
            self.reject([self.write(data)])
        location["artifactLocation"] = {"uri": "src/wrong.py", "index": 0}
        self.reject([self.write(data)])
        location["artifactLocation"] = {"index": 0}
        digest = hashes["sha-256"]
        hashes["sha-256"] = "0" * 64
        self.reject([self.write(data)], stale=True)
        hashes["sha-256"] = digest
        self.assertEqual(sarif.apply([self.write(data)], self.reports), 1)

    def test_reject_unsafe_unresolvable_or_ambiguous_locations(self):
        for path in ("/src/main.py", "src/../main.py", "src/%2e%2e/main.py", "src\\main.py",
                     "C:/main.py", "", "a%GG.c", "https://example.org/a", "a%00", "x%ff", "src//main.py"):
            self.reject([self.write(document(run(results=[result(path)])))])
        for line in (0, -1, True, "2", 1.5):
            self.reject([self.write(document(run(results=[result(line=line)])))])
        self.reports.append(dict(file="src/main.py"))
        self.reject([self.write(document(run()))])

    def test_reject_unreadable_truncated_and_malformed_inputs_atomically(self):
        good = self.write(document(run()), "valid.sarif")
        for bad in (None, {}, document(), document(run("")), document(run(results={})),
                    document(run(columnKind="other")), document(run(artifacts={})),
                    document(run(results=[None])), document(run(results=[result(locations=[])])),
                    document(run(results=[result(kind="unknown")])), document(run(results=[result(), {}])),
                    document(run(invocations=[{"executionSuccessful": False}])),
                    document(run(externalPropertyFileReferences={"results": [{}]})),
                    {"version": "2.0", "runs": [run()]}):
            self.reject([good, self.write(bad)])
        for raw in (b"", b"\xff", b'{"a":1,"a":2}', b'{"a":NaN}', b"[" * 2000, b"9" * 30):
            Path("bad").write_bytes(raw)
            self.reject([good, "bad"])
        self.reject([good, "missing"])
        self.reject([good, "src"])

    def test_line_and_column_bounds_follow_the_column_kind_in_each_run(self):
        item = result()
        region = item["locations"][0]["physicalLocation"]["region"]
        region.update(startColumn=4)
        self.reject([self.write(document(run(results=[item], columnKind="unicodeCodePoints")))], stale=True)
        self.reject([self.write(document(run(results=[result(line=3)])))], stale=True)
        self.assertEqual(sarif.apply([self.write(document(run(results=[item])))], self.reports), 1)
        self.assertEqual(self.report["advice"][0]["column"], 4)

    def test_refuse_nontext_missing_or_oversized_sources(self):
        path = self.write(document(run()))
        with patch.object(sarif, "_SOURCE_BYTES", 1):
            self.reject([path], stale=True)
        self.path.write_bytes(b"binary\n\0")
        self.reject([path], stale=True)
        self.path.unlink()
        self.reject([path], stale=True)

    def test_limits_apply_to_whole_import(self):
        path = self.write(document(run()))
        self.reject([path] * 17)
        with patch.object(sarif, "_REPORT_BYTES", Path(path).stat().st_size):
            self.reject([path, path])
        with patch.object(sarif, "_MAX_LOCATIONS", 1):
            self.reject([path, path])

    def test_cli_shows_advice_and_fails_on_stale_input_without_losing_existing_review(self):
        target = Path("sample.go")
        target.write_bytes(b"package sample\n")
        data = self.write(document(run("jscpd", results=[result("sample.go", 1)])))
        args = ["--sarif", data, "--sarif", data, "sample.go"]
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(args), 0)
        self.assertIn("SARIF001", output.getvalue())
        self.assertNotIn("PRIVATE", output.getvalue())
        for contents, status in ((b"package sample\n", 0), (b"", 2)):
            target.write_bytes(contents)
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main(["--json", *args]), status)
            report = json.loads(output.getvalue())
            self.assertEqual(report["sarif_locations"], int(status == 0))
            self.assertEqual(report["files"][0]["file"], "sample.go")
            self.assertNotIn("PRIVATE", output.getvalue())
