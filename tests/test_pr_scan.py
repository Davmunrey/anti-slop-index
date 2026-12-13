# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review mocked pull request blobs with no network, checkout or installed linters."""
import base64
import json
import os
from http.client import HTTPException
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
    def test_context_describes_valid_patches_including_deletions_without_extra_requests(self):
        event = dict(snapshot(2), base={"sha": "c" * 40})
        source = b"package shop\nfunc free(private int) bool {\n return private > 50\n}\n"
        change = dict(entry("shipping.go"), additions=1, deletions=1,
                      patch="@@ -3 +3 @@\n- return private >= 50\n+ return private > 50")
        removal = dict(entry("old.md", "removed"), additions=0, deletions=1,
                       patch="@@ -1 +0,0 @@\n-private")
        get = Mock(side_effect=[event, [removal, change], blob(source), event])
        result = pr_scan.scan(get, 23, with_context=True)
        deleted, modified = [item["change"] for item in result["files"]]
        self.assertEqual((deleted["status"], deleted["added"], deleted["removed"]), ("removed", 0, 1))
        self.assertEqual((modified["status"], modified["line"], modified["hunks"]), ("modified", 3, 1))
        self.assertIn("excludes equality", modified["summary"])
        self.assertIn("threshold", modified["check"])
        self.assertNotIn("private", json.dumps(result))
        self.assertEqual(get.call_count, 4)

    def test_incomplete_patches_get_path_only_explanations(self):
        valid = dict(entry("shipping.go"), additions=1, deletions=1,
                     patch="@@ -3 +3 @@\n- return private >= 50\n+ return private > 50")
        for item in (dict(valid, truncated=True), dict(valid, additions=2), dict(valid, patch=None),
                     dict(valid, patch="x" * 65537), dict(valid, patch=valid["patch"][:-22])):
            change = pr_scan._describe(item)
            self.assertEqual(change["status"], "modified")
            self.assertNotIn("added", change)
            self.assertNotIn("line", change)
            self.assertNotIn("private", json.dumps(change))

    def test_batch_of_deletions_has_a_check_per_path_and_reads_no_blobs(self):
        event = dict(snapshot(10), base={"sha": "c" * 40})
        entries = [entry(f"docs/old-{i}.md", "removed") for i in range(10)]
        get = Mock(side_effect=[event, entries, event])
        batch = Mock()
        report = pr_scan.scan(get, 2, read_many=batch, with_context=True)
        batch.assert_not_called()
        self.assertEqual(report["removed"], 10)
        for item in report["files"]:
            self.assertIn("deleted path", item["change"]["check"])

    def test_whole_files_go_to_static_tools_by_blob_id_and_only_labels_keep_original_paths(self):
        files = [entry("folder/spec.PY", "renamed"), entry("nested/app.tsx", "added", "c" * 40),
                 entry("old.js", "removed")]
        source = b"# unchanged header\n" * 10 + b"print(example)\n"
        get = Mock(side_effect=[snapshot(3), files, blob(source), blob(b"const x = 1;"), snapshot(3)])
        finding = {"rule": "F821", "name": "undefined-name", "line": 11, "column": 7}
        with patch.object(verify, "check_python", return_value=[finding]) as python, \
                patch.object(verify, "check_js", return_value=[]) as js, \
                patch.object(verify, "review_bytes", wraps=verify.review_bytes) as review:
            report = pr_scan.scan(get, 123)
        python.assert_called_once_with(source.decode(), ".py")
        js.assert_called_once_with("const x = 1;", ".tsx")
        self.assertEqual(review.call_args_list, [
            call("folder/spec.PY", source), call("nested/app.tsx", b"const x = 1;"),
        ])
        if os.environ.get("ANTI_SLOP_AST") == "1":
            self.assertEqual(report["files"][1].pop("checks"), ["Tree-sitter literal returns"])
        self.assertEqual(report, {
            "sha": "a" * 40, "removed": 1, "unscanned": 0,
            "files": [
                {"file": "folder/spec.PY", "tool": "ruff", "status": "findings",
                 "findings": [dict(verify.explain("ruff", finding), scope="unknown")]},
                {"file": "nested/app.tsx", "tool": "oxlint", "status": "passed", "findings": []},
                {"file": "old.js", "tool": "deletion", "status": "removed", "findings": []},
            ],
        })
        self.assertEqual(get.call_args_list, [
            call("pulls/123"), call("pulls/123/files?per_page=100"), call("git/blobs/" + "b" * 40),
            call("git/blobs/" + "c" * 40), call("pulls/123"),
        ])

    def scopes(self, change):
        get = Mock(side_effect=[snapshot(1), [change], blob(b"print(name)\n" * 6 + b"\n"), snapshot(1)])
        issues = [dict(rule="F821", name="undefined-name", line=n, column=7) for n in range(1, 7)]
        with patch.object(verify, "check_python", return_value=issues):
            report = pr_scan.scan(get, 1)
        findings = report["files"][0]["findings"]
        self.assertEqual([item["line"] for item in findings], list(range(1, 7)))
        return [item["scope"] for item in findings]

    def test_context_and_file_header_lookalikes_are_counted_inside_the_hunk(self):
        change = dict(entry("résumé.py", "renamed"), additions=3, deletions=2, patch=(
            "@@ -1,3 +1,4 @@ café\n line 1\n--- old\n+++ added\n+line 3\u2028more text\n line 4\n"
            "@@ -5 +6 @@\n-old\n\\ No newline at end of file\n+new\n\\ No newline at end of file\n"))
        self.assertEqual(self.scopes(change), ["context", "changed", "changed", "context", "context", "changed"])

    def test_new_file_and_zero_length_hunk_ranges(self):
        self.assertEqual(self.scopes(entry("new.py", "added")), ["changed"] * 6)
        deletion = dict(entry("old.py"), additions=0, deletions=1, patch="@@ -2 +1,0 @@\n-old")
        self.assertEqual(self.scopes(deletion), ["context"] * 6)
        insertion = dict(entry("old.py"), additions=1, deletions=0, patch="@@ -0,0 +1 @@\n+")
        self.assertEqual(self.scopes(insertion), ["changed"] + ["context"] * 5)
        # An addition with no finding must still count toward the patch totals.
        extra = dict(insertion, additions=2, patch=insertion["patch"] + "\n@@ -5,0 +7 @@\n+")
        self.assertEqual(self.scopes(extra), ["changed"] + ["context"] * 5)

    def test_missing_truncated_or_inconsistent_patches_never_hide_a_finding(self):
        valid = dict(entry("file.py"), additions=1, deletions=1, patch="@@ -1 +1 @@\n-old\n+new")
        for change in (entry("file.py"), dict(valid, patch=None), dict(valid, truncated=True),
                       dict(valid, additions=2), dict(valid, deletions=0), dict(valid, additions=True),
                       dict(valid, patch="@@ -1,2 +1,2 @@\n-old\n+new"),
                       dict(valid, patch="@@ -1 +1 @@\n-old\n@@ -2 +2 @@\n+new"),
                       dict(valid, patch="@@ -2 +3 @@\n-old\n+new"),
                       dict(valid, patch="@@ -1 +1 @@\n same", additions=0, deletions=0),
                       dict(valid, patch="@@ broken @@\n-old\n+new"),
                       dict(valid, patch="@@ -1 +1 @@\n-old\n+new\n extra"),
                       dict(valid, patch="not a unified diff")):
            with self.subTest(change=change):
                self.assertEqual(self.scopes(change), ["unknown"] * 6)

    def test_all_types_reach_byte_review_in_order_without_local_paths(self):
        items = [("Makefile", b"all:\n"), ("dir/read me.txt", b"notes"), ("assets/icon.png", b"\x89PNG\x00"),
                 ("assets/unknown", b"\xff\x00")]
        entries = [entry(name, sha=str(i) * 40) for i, (name, _) in enumerate(items)]
        get = Mock(side_effect=[snapshot(4), entries, *[blob(data) for _, data in items], snapshot(4)])
        with patch.object(verify, "review_bytes", wraps=verify.review_bytes) as review:
            report = pr_scan.scan(get, 9)
        self.assertEqual(review.call_args_list, [call(*item) for item in items])
        self.assertEqual([item["status"] for item in report["files"]], ["passed", "passed", "findings", "incomplete"])
        self.assertEqual(report["files"][2]["findings"][0]["scope"], "unknown")
        self.assertEqual(report["files"][3]["bytes_read"], 2)
        self.assertEqual(report["unscanned"], 0)

    def test_next_page_is_fetched_after_all_first_page_files_without_a_review_cap(self):
        files = [entry(f"{i}.py") for i in range(111)]
        blobs = [blob(f"n = {i}".encode()) for i in range(111)]
        get = Mock(side_effect=[snapshot(112), files[:100], *blobs[:100],
                                files[100:] + [entry("old.ts", "removed")], *blobs[100:],
                                snapshot(112)])
        with patch.object(verify, "check_python", return_value=[]) as check:
            report = pr_scan.scan(get, 7)
        self.assertEqual(get.call_args_list[102], call("pulls/7/files?per_page=100&page=2"))
        self.assertEqual(check.call_count, 111)
        self.assertEqual([item["file"] for item in report["files"]], [f["filename"] for f in files] + ["old.ts"])
        self.assertEqual((report["removed"], report["unscanned"]), (1, 0))

    def test_equal_blobs_get_independent_reports_and_keep_per_path_checks(self):
        source = b"def percent(done, total) -> int: return 100 * done // total\n"
        files = [entry(f"{i}.py", "added") for i in range(3)]
        get = Mock(side_effect=[snapshot(3), files, *[blob(source)] * 3, snapshot(3)])
        with patch.object(verify, "check_python", return_value=[]) as check:
            reports = pr_scan.scan(get, 7)["files"]
        check.assert_called_once_with(source.decode(), ".py")
        for i, report in enumerate(reports):
            self.assertEqual(report["file"], f"{i}.py")
            self.assertEqual(report["checks"], ["Python literal returns"])
            self.assertEqual(report["advice"][0]["rule"], "PY-ZERO001")
            self.assertEqual(report["findings"], [])
            report["checks"].clear()
            report["advice"].clear()
            report["findings"].append({})

    def test_linter_reuse_requires_same_review_bytes_suffix_and_parser_mode(self):
        inputs = verify.ReviewInputs()
        with patch.object(verify, "check_js", return_value=[]) as check, \
                patch.object(verify, "MAX_CLEAN_BLOBS", 2), patch.dict(os.environ, ANTI_SLOP_AST="0"):
            for name in ("a.js", "b.js", "c.ts"):
                verify.check_input(name, b"one", inputs)
            self.assertEqual(check.call_count, 2)
            for name in ("d.js", "e.js"):
                verify.check_input(name, b"two", inputs)
            self.assertEqual(check.call_count, 4)
            verify.check_input("f.js", b"one", inputs)
            self.assertEqual(check.call_count, 4)
            os.environ["ANTI_SLOP_AST"] = "1"
            verify.check_input("g.js", b"one", inputs)
            self.assertEqual(check.call_count, 5)
            os.environ["ANTI_SLOP_AST"] = "0"
            verify.check_input("h.js", b"one", verify.ReviewInputs())
            self.assertEqual(check.call_count, 6)
            inputs.finish([])
            self.assertEqual(inputs._clean, {})

    def test_incomplete_and_flagged_blobs_never_supply_cached_results(self):
        source = b"def cost(): return 'free'\ndef total() -> int: return cost()\n"
        inputs = verify.ReviewInputs()
        with patch.object(verify, "check_python", side_effect=[FileNotFoundError(), [], []]) as check:
            results = [verify.check_input(name, source, inputs) for name in ("a.py", "b.py", "c.py")]
        self.assertEqual(check.call_count, 3)
        self.assertEqual([r["status"] for r in results], ["incomplete", "findings", "findings"])
        for result in results:
            self.assertEqual(result["findings"][0]["definition"]["file"], result["file"])

    def test_short_or_failed_page_keeps_results_and_counts_every_missing_file(self):
        first = [entry(f"{i}.txt", "removed") for i in range(100)]
        for partial in ([], [entry("extra", "removed")], OSError(), ValueError(), HTTPException()):
            with self.subTest(page=partial):
                get = Mock(side_effect=[snapshot(215), first, partial, snapshot(215)])
                report = pr_scan.scan(get, 7)
                read = 101 if isinstance(partial, list) and partial else 100
                self.assertEqual((len(report["files"]), report["removed"]), (read, read))
                self.assertEqual(report["unscanned"], 215 - read)
                get.assert_called_with("pulls/7")
        get = Mock(side_effect=[snapshot(8), OverflowError(), OverflowError(), OverflowError(), snapshot(8)])
        self.assertEqual(pr_scan.scan(get, 7)["unscanned"], 8)

    def test_api_limit_is_explicit_and_never_asks_for_page_31(self):
        pages = [[entry(f"{i}-{j}.txt", "removed") for j in range(100)] for i in range(30)]
        get = Mock(side_effect=[snapshot(3100), *pages, snapshot(3100)])
        report = pr_scan.scan(get, 7)
        self.assertEqual(get.call_args_list[-2], call("pulls/7/files?per_page=100&page=30"))
        self.assertEqual((len(report["files"]), report["unscanned"]), (3000, 100))

    def test_malformed_second_page_or_repeated_filename_prevents_an_all_clear(self):
        first = [entry(f"{i}.py", "removed") for i in range(100)]
        for bad in ([first[0]], [None], {}, [entry("a"), entry("b")]):
            with self.subTest(page=bad), self.assertRaises(ValueError):
                pr_scan.scan(Mock(side_effect=[snapshot(101), first, bad]), 7)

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
        for item in report["files"][:-2]:
            self.assertEqual(item["tool"], "unreadable")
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

    def test_raw_retry_for_failed_requests_never_overrides_inconsistent_metadata(self):
        files = [entry(f"{i}.txt", sha=str(i) * 40) for i in range(6)]
        get = Mock(side_effect=[snapshot(6), files, OSError(), ValueError(), HTTPException(),
                                {"sha": "a" * 40}, {"size": -1}, dict(blob(b"x"), size=2), snapshot(6)])
        raw = Mock(side_effect=[dict(file=f"{i}.txt", tool="stream", status="passed",
                                     findings=[]) for i in range(3)])
        report = pr_scan.scan(get, 1, raw)
        self.assertEqual(raw.call_args_list, [call(f"{i}.txt", str(i) * 40) for i in range(3)])
        self.assertEqual([r["status"] for r in report["files"]], ["passed"] * 3 + ["incomplete"] * 3)

    def test_streaming_oversized_blobs_requires_valid_ids(self):
        entries = [entry(f"{i}.txt", "added", str(i) * 40) for i in range(4)]
        entries.append(entry("bad-id", sha="invalid"))
        get = Mock(side_effect=[snapshot(5), entries, OverflowError(), {"size": 6},
                                dict(blob(b"1234567"), size=None), dict(blob(b"123456"), size=None),
                                snapshot(5)])
        large = Mock(side_effect=[dict(file=f"{i}.txt", tool="stream", status="findings",
                                       findings=[{"line": 2}]) for i in range(4)])
        with patch.object(verify, "LIMIT", 5):
            report = pr_scan.scan(get, 1, read_large=large)
        self.assertEqual(large.call_args_list, [call(f"{i}.txt", str(i) * 40) for i in range(4)])
        for item in report["files"][:-1]:
            self.assertEqual(item["findings"][0]["scope"], "changed")
        self.assertEqual(report["files"][-1]["tool"], "unreadable")

    def test_closed_changed_or_unreadable_head_never_publishes_stale_results(self):
        for final in (snapshot(1, "d" * 40), snapshot(2), dict(snapshot(1), state="closed"), OSError()):
            get = Mock(side_effect=[snapshot(1), [entry("note.md", "removed")], final])
            with self.subTest(final=final), self.assertRaises((ValueError, OSError)):
                pr_scan.scan(get, 1)

    def test_invalid_metadata_does_not_become_a_successful_empty_report(self):
        with self.assertRaises(ValueError):
            pr_scan.scan(Mock(), 0)
        file = entry("one.md")
        for payload in ([None], [snapshot(-1)], [snapshot(1, "unknown")], [dict(snapshot(1), head=None)],
                        [snapshot(1), {}], [snapshot(0), [file]], [snapshot(2), [file, file]],
                        [snapshot(1), [None]], [snapshot(1), [entry("")]], [snapshot(1), [entry("one.py", None)]]):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                pr_scan.scan(Mock(side_effect=payload), 1)


    def test_large_pages_retry_without_repeating_the_previous_page(self):
        files = [entry(f"{i}.txt", "removed") for i in range(111)]
        get = Mock(side_effect=[snapshot(111), files[:100], OverflowError(), files[100:110],
                                OverflowError(), files[110:], snapshot(111)])
        report = pr_scan.scan(get, 7)
        self.assertEqual(len(report["files"]), 111)
        self.assertEqual(get.call_args_list[3], call("pulls/7/files?per_page=10&page=11"))
        self.assertEqual(get.call_args_list[5], call("pulls/7/files?per_page=1&page=111"))

    def test_only_missing_batch_entries_use_the_individual_reader(self):
        files = [entry(f"{i}.txt", sha=f"{i:040x}") for i in range(23)]
        files += [entry("copy.txt", sha=files[-1]["sha"]), entry("old.txt", "removed")]
        get = Mock(side_effect=[snapshot(25), files, blob(b"recovered"), snapshot(25)])
        bulk = Mock(side_effect=lambda keys: {key: b"" for key in keys if key != files[2]["sha"]})
        report = pr_scan.scan(get, 7, read_many=bulk)
        self.assertEqual([len(c.args[0]) for c in bulk.call_args_list], [20, 3])
        self.assertEqual(len(report["files"]), 25)
        self.assertEqual(get.call_args_list[2], call("git/blobs/" + files[2]["sha"]))
        self.assertEqual(report["files"][-1]["status"], "removed")
        self.assertTrue(all(f["status"] == "passed" for f in report["files"][:-1]))

    def test_time_budget_returns_partial_results_and_still_checks_head(self):
        files = [entry("one.txt"), entry("two.txt")]
        get = Mock(side_effect=[snapshot(2), files, blob(b"ok"), snapshot(2)])
        with patch("scorer.pr_scan.time.monotonic", side_effect=[0, 1, 2]):
            report = pr_scan.scan(get, 7, deadline=2)
        self.assertEqual(report["unscanned"], 1)
        get.assert_called_with("pulls/7")
        get = Mock(side_effect=[snapshot(2), snapshot(2)])
        self.assertEqual(pr_scan.scan(get, 7, deadline=0)["unscanned"], 2)
        with self.assertRaisesRegex(ValueError, "different"):
            pr_scan.scan(Mock(return_value=snapshot(2)), 7, expected="d" * 40)
