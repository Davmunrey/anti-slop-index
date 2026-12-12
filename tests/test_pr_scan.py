# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review mocked pull request blobs with no network, checkout or installed linters."""
import base64
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, call, patch

from scorer import pr_scan, verify


def snapshot(count, sha="a" * 40):
    return {"state": "open", "head": {"sha": sha}, "changed_files": count}


def entry(filename, status="modified", sha="b" * 40):
    return {"filename": filename, "status": status, "sha": sha}


def blob(data):
    return {"size": len(data), "encoding": "base64", "content": base64.encodebytes(data).decode("ascii")}


class PullRequestScan(unittest.TestCase):
    def test_whole_files_go_to_static_tools_by_blob_id_and_only_labels_keep_original_paths(self):
        files = [entry("folder/spec.PY", "renamed"), entry("nested/app.tsx", "added", "c" * 40),
                 entry("old.js", "removed"), entry("notes.txt")]
        source = b"# unchanged header\n" * 10 + b"print(example)\n"
        get = Mock(side_effect=[snapshot(4), files, blob(source), blob(b"const x = 1;"), snapshot(4)])
        finding = {"rule": "F821", "name": "undefined-name", "line": 11, "column": 7}
        with patch.object(verify, "check_python", return_value=[finding]) as python, \
                patch.object(verify, "check_js", return_value=[]) as js, \
                patch.object(verify, "review", wraps=verify.review) as review:
            report = pr_scan.scan(get, 123)
        python.assert_called_once_with(source.decode(), ".py")
        js.assert_called_once_with("const x = 1;", ".tsx")
        paths = [Path(c.args[0]) for c in review.call_args_list]
        self.assertEqual([p.name for p in paths], ["input.py", "input.tsx"])
        self.assertTrue(all(not p.parent.exists() for p in paths))
        self.assertEqual(report, {
            "sha": "a" * 40, "removed": 1, "unsupported": 1, "unscanned": 0,
            "files": [
                {"file": "folder/spec.PY", "tool": "ruff", "status": "findings",
                 "findings": [verify.explain("ruff", finding)]},
                {"file": "nested/app.tsx", "tool": "oxlint", "status": "passed", "findings": []},
            ],
        })
        self.assertEqual(get.call_args_list, [
            call("pulls/123"), call("pulls/123/files?per_page=100"), call("git/blobs/" + "b" * 40),
            call("git/blobs/" + "c" * 40), call("pulls/123"),
        ])

    def test_page_and_review_caps_do_not_hide_skipped_work(self):
        files = [entry(f"{i}.py") for i in range(98)] + [entry("old.ts", "removed"), entry("README.md")]
        get = Mock(side_effect=[snapshot(112), files, *[blob(b"pass") for _ in range(25)], snapshot(112)])
        with patch.object(verify, "check_python", return_value=[]) as check:
            report = pr_scan.scan(get, 7)
        self.assertEqual(check.call_count, 25)
        self.assertEqual(len(report["files"]), 25)
        self.assertEqual(report["unscanned"], 73 + 12)
        self.assertEqual((report["removed"], report["unsupported"]), (1, 1))

    def test_invalid_or_unreadable_blobs_keep_paths_and_do_not_stop_the_review(self):
        bad = [OSError("private"), ValueError("private"), None, {"sha": "e" * 40}, {"size": -1},
               {"encoding": "utf-8"}, dict(blob(b""), truncated=True), dict(blob(b""), content="!"),
               dict(blob(b"x"), size=2)]
        files = [entry("bad-id.py", sha="invalid")] + [entry(f"{i}.py") for i in range(len(bad))]
        files += [entry("binary.py"), entry("last.mjs")]
        pr = snapshot(len(files))
        get = Mock(side_effect=[pr, files, *bad, blob(b"\x00"), blob(b"let name;"), pr])
        with patch.object(verify, "check_js", side_effect=FileNotFoundError("private")):
            report = pr_scan.scan(get, 1)
        self.assertNotIn("private", json.dumps(report))
        self.assertNotIn(call("git/blobs/invalid"), get.call_args_list)
        self.assertEqual([item["file"] for item in report["files"]], [f["filename"] for f in files])
        for item in report["files"]:
            self.assertEqual(item["status"], "incomplete")
            self.assertTrue(item["reason"] and item["next_step"])
            self.assertFalse(item["findings"])
        self.assertIn("UTF-8", report["files"][-2]["reason"])
        self.assertIn("Install oxlint", report["files"][-1]["next_step"])

    def test_limits_apply_to_api_responses_and_decoded_bytes(self):
        files = [entry(f"{i}.py") for i in range(5)]
        get = Mock(side_effect=[snapshot(5), files, OverflowError(), {"size": 6},
                                dict(blob(b"1234567"), size=None), dict(blob(b"123456"), size=None),
                                blob(b"12345"), snapshot(5)])
        with patch.object(verify, "LIMIT", 5), patch.object(verify, "check_python", return_value=[]) as tool:
            report = pr_scan.scan(get, 1)
        tool.assert_called_once_with("12345", ".py")
        for i, item in enumerate(report["files"][:4]):
            self.assertEqual(item["file"], f"{i}.py")
            self.assertEqual(item["status"], "incomplete")
            self.assertIn("exceeds", item["reason"])
        self.assertEqual(report["files"][-1]["status"], "passed")

    def test_closed_changed_or_unreadable_head_never_publishes_stale_results(self):
        for final in (snapshot(1, "d" * 40), snapshot(2), dict(snapshot(1), state="closed"), OSError()):
            get = Mock(side_effect=[snapshot(1), [entry("note.md")], final])
            with self.subTest(final=final), self.assertRaises((ValueError, OSError)):
                pr_scan.scan(get, 1)

    def test_invalid_metadata_does_not_become_a_successful_empty_report(self):
        with self.assertRaises(ValueError):
            pr_scan.scan(Mock(), 0)
        file = entry("one.md")
        for payload in ([None], [snapshot(-1)], [snapshot(1, "unknown")], [dict(snapshot(1), head=None)],
                        [snapshot(1), {}], [snapshot(0), [file]], [snapshot(2), [file, file]],
                        [snapshot(1), [None]], [snapshot(1), [entry("")]]):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                pr_scan.scan(Mock(side_effect=payload), 1)
