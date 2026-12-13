# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Import genuine scanner shapes and treat all uploaded fields as untrusted."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scorer import compare_pair, console_reports, verify, verify_compare

BASE, LEFT, RIGHT = "1" * 40, "2" * 40, "3" * 40
SHIPPING = Path(__file__).resolve().parents[1] / "examples/console/shipping.json"


class ConsoleReports(unittest.TestCase):
    def setUp(self):
        self.trees = {BASE: {}, LEFT: {}, RIGHT: {}}
        self.blobs = {}
        for target in (
                patch.object(verify_compare, "_commit", side_effect=lambda oid: oid),
                patch.object(verify_compare, "_tree", side_effect=self.tree),
                patch.object(verify_compare, "_git", side_effect=lambda *args: self.blobs[args[-1]]),
                patch.object(verify, "check_python", return_value=[])):
            target.start()
            self.addCleanup(target.stop)

    def tree(self, oid):
        if oid not in self.trees:
            raise OSError("private_detail")
        return self.trees[oid]

    def put(self, oid, path, text="{}", mode="100644"):
        data = text.encode("utf-8")
        sha = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
        self.trees[oid][path] = dict(path=path, type="blob", sha=sha, size=len(data), mode=mode)
        self.blobs[sha] = text

    def reject(self, report):
        with self.assertRaisesRegex(ValueError, "^Invalid or inconsistent local comparison report[.]$"):
            console_reports.summarize(report)

    def test_truncated_boundary_advice_keeps_limited_status_without_source(self):
        self.put(LEFT, "progress.py", "".join(
            f"def rate{i}(done, quota): return done * 100 / quota\n" for i in range(11)))
        report = verify_compare.compare(BASE, LEFT)
        self.assertEqual(report["status"], "limited")
        self.assertTrue(report["files"][0]["edge_checks_limited"])
        upload = console_reports.for_upload(report)
        self.assertNotIn("quota", str(upload))
        self.assertTrue(console_reports.summarize(upload)["limited"])
        report["files"][0]["edge_checks_limited"] = 1
        self.reject(report)

    def test_examples_finding_and_change_line_but_no_source(self):
        self.put(BASE, "price.py", "def free(total):\n    return total >= 50\n")
        self.put(LEFT, "price.py", "def free(total):\n    return total > 50\n")
        case = dict(file="price.py", function="free", args=[50], expected=True)
        for oid in (BASE, LEFT):
            self.put(oid, "anti-slop.contracts.json", json.dumps(dict(version=1, cases=[case])))
        report = verify_compare.compare(BASE, LEFT)
        item = report["files"][0]
        item["findings"][0].update(message="private_detail", source="private_detail")
        item["change"].update(patch="private_detail", sections=[{"text": "private_detail"}])
        result = console_reports.summarize(json.loads(json.dumps(report)))
        self.assertEqual(set(result), {"base", "status", "limited", "sides", "paths"})
        self.assertEqual((result["status"], result["paths"]), ("findings", {}))
        side, = result["sides"]
        self.assertEqual((side["head"], side["examples"], side["unscanned"]), (LEFT, 1, 0))
        self.assertEqual(side["base_examples"], [dict(case=1, result="mismatch")])
        file, = side["files"]
        self.assertEqual(file["findings"], [{"rule": "LOGIC001", "line": 2, "case": 1, "case_origin": "Base"}])
        self.assertEqual(file["line"], 2)
        self.assertIn("excludes equality", file["summary"])
        self.assertIn("threshold", file["check"])
        for value in ("private_detail", "return total", "problem", "definition", "sections"):
            self.assertNotIn(value, str(result))

    def test_same_number_in_each_manifest_stays_distinct_after_upload(self):
        self.put(BASE, "price.py", "def free(total): return total >= 50")
        self.put(LEFT, "price.py", "def free(total): return total > 100")
        for oid, total in ((BASE, 50), (LEFT, 60)):
            case = dict(file="price.py", function="free", args=[total], expected=True)
            self.put(oid, "anti-slop.contracts.json", json.dumps(dict(version=1, cases=[case])))
        report = verify_compare.compare(BASE, LEFT)
        summary = console_reports.summarize(report)
        self.assertEqual(console_reports.summarize(console_reports.for_upload(report)), summary)
        side, = summary["sides"]
        self.assertEqual(side["examples"], 2)
        self.assertEqual(side["base_examples"], [dict(case=1, result="mismatch")])
        self.assertEqual([issue for file in side["files"] for issue in file["findings"]],
                         [dict(rule="LOGIC001", line=1, case=1, case_origin=origin)
                          for origin in ("Base", "Proposed")])

    def test_explicit_results_survive_upload_without_filling_gaps(self):
        pair = json.loads(SHIPPING.read_text(encoding="utf-8"))
        left, right = pair["left"], pair["right"]
        left["context"]["base_examples"].reverse()
        del right["context"]["base_examples"]
        summary = console_reports.summarize(pair)
        a, b = summary["sides"]
        self.assertEqual(a["base_examples"], [dict(case=2, result="match"), dict(case=3, result="mismatch"),
                                              dict(case=4, result="match")])
        self.assertNotIn("base_examples", b)
        upload = console_reports.for_upload(pair)
        self.assertEqual(console_reports.summarize(upload), summary)
        self.assertNotIn("base_examples", upload["right"]["context"])
        left["context"]["base_examples"][0]["result"] = "private_detail"
        self.assertNotIn("private_detail", str(summary) + str(upload))
        right["context"]["base_examples"] = []
        self.assertEqual(console_reports.summarize(right)["sides"][0]["base_examples"], [])
        # A partial report can include an unknown case without spending an example check.
        right.update(status="incomplete", unscanned=1)
        right["context"]["base_examples"] = [dict(case=64, result="unknown")]
        summary = console_reports.summarize(console_reports.for_upload(right))
        self.assertEqual(summary["sides"][0]["base_examples"], [dict(case=64, result="unknown")])

    def test_base_outcomes_reject_invalid_shapes_counts_and_unexplained_mismatches(self):
        right = json.loads(SHIPPING.read_text(encoding="utf-8"))["right"]
        row = dict(case=1, result="match")
        for rows in (None, {}, [None], [row, row], [dict(row, case=True)], [dict(row, case=0)],
                     [dict(row, case=65)], [dict(row, result="private_detail")], [dict(row, args=[1])],
                     [dict(row, result="unknown")], [dict(row, result="mismatch")],
                     [dict(row, case=i) for i in range(1, 5)]):
            self.reject(dict(right, context=dict(right["context"], base_examples=rows)))
        right["context"]["examples"] = right["files"][0]["examples_checked"] = 64
        right["context"]["base_examples"] = [dict(row, case=i) for i in range(1, 65)]
        self.assertEqual(len(console_reports.summarize(right)["sides"][0]["base_examples"]), 64)
        right["context"]["base_examples"].append(row)
        self.reject(right)

    def test_only_a_base_finding_can_explain_a_base_mismatch(self):
        left = json.loads(SHIPPING.read_text(encoding="utf-8"))["left"]
        item = left["files"][0]
        issue = item["findings"][0]
        for problem in ("Proposed example 3 returns too little.", "Business example 3 returns too little.",
                        "Base example 2 returns too little."):
            issue["problem"] = problem
            self.reject(left)
        issue["problem"] = "Proposed example 3 returns too little."
        left["context"]["base_examples"][1]["result"] = "match"
        self.reject(left)  # The proposed example needs a fourth check.
        item["examples_checked"] = left["context"]["examples"] = 4
        upload = console_reports.for_upload(left)
        self.assertEqual(console_reports.summarize(upload), console_reports.summarize(left))
        self.assertEqual(upload["context"]["base_examples"][1], dict(case=3, result="match"))
        issue["problem"] = "Base example 3 returns too little."
        self.reject(left)
        del issue["case"]
        self.reject(left)
        issue["rule"] = "F821"
        self.assertEqual(console_reports.summarize(left)["sides"][0]["base_examples"][1]["result"], "match")

    def test_numbered_examples_check_bounds_without_guessing_the_manifest(self):
        self.put(LEFT, "bad.json", "{")
        report = verify_compare.compare(BASE, LEFT)
        item, = report["files"]
        finding, = item["findings"]
        finding.update(case="private_detail", case_origin="private_detail")
        self.assertNotIn("private_detail", str(console_reports.for_upload(report)))
        finding.update(rule="LOGIC001", case=64, problem="private_detail")
        del finding["case_origin"]
        self.reject(report)  # No example was checked.
        item["examples_checked"] = report["context"]["examples"] = 1
        # A file can have one checked example at position 64 in the project manifest.
        safe = console_reports.for_upload(report)
        self.assertEqual(safe["files"][0]["findings"], [dict(rule="LOGIC001", line=1, case=64)])
        self.assertNotIn("private_detail", str(safe))
        for origin in ("Base", "Proposed"):
            finding["problem"] = f"{origin} example 2 returns too little."
            self.reject(report)
        finding["problem"] = "Base example 64 returns too little."
        for value in (None, True, 0, 65, 1.5, "1", [], {}):
            finding["case"] = value
            self.reject(report)
        finding["case"] = 64
        for value in ("Proposed", "private_detail", [], None):
            finding["case_origin"] = value
            self.reject(report)

    def test_calls_and_untrusted_prose(self):
        self.put(LEFT, "task-implementation.py", "reply = requests.post(url)")
        report = verify_compare.compare(BASE, LEFT)
        file = console_reports.summarize(report)["sides"][0]["files"][0]
        self.assertEqual(file["summary"], "Added 1 HTTP request call.")
        report["files"][0]["change"].update(summary="private_detail()", check="Run private_detail()")
        result = console_reports.summarize(report)
        self.assertNotIn("private_detail", str(result))
        self.assertEqual(result["sides"][0]["files"][0]["summary"], "Added a source file.")

    def test_complete_pairs_and_identical_heads(self):
        for oid in (LEFT, RIGHT):
            self.put(oid, "same.json")
            self.put(oid, "changed.json", "1" if oid == LEFT else "2")
        self.put(LEFT, "new.json")
        self.put(RIGHT, "other.json")
        pair = compare_pair.compare(BASE, LEFT, RIGHT)
        result = console_reports.summarize(pair)
        self.assertEqual(result["paths"], dict(shared_same=["same.json"], shared_different=["changed.json"],
                                               left_only=["new.json"], right_only=["other.json"], unknown=[]))
        pair["paths"]["left_only"].clear()
        self.assertEqual(result["paths"]["left_only"], ["new.json"])
        self.assertEqual(result["status"], "passed")
        for oid in (LEFT, BASE):
            same = compare_pair.compare(BASE, oid, oid)
            left, right = console_reports.summarize(same)["sides"]
            self.assertEqual(left, right)
            self.assertEqual(left["status"], "passed" if oid == LEFT else "unchanged")

    def test_missing_revision_or_truncated_review_preserves_other_findings(self):
        self.put(LEFT, "z.json", "{")
        self.put(RIGHT, "a.json")
        self.put(RIGHT, "z.json")
        with patch.object(verify_compare, "MAX_FILES", 1):
            report = compare_pair.compare(BASE, LEFT, RIGHT)
        result = console_reports.summarize(report)
        self.assertEqual(result["sides"][1]["unscanned"], 1)
        self.assertEqual(result["paths"]["unknown"], ["z.json"])
        self.assertTrue(result["limited"])
        report["paths"].update(left_only=["z.json"], unknown=[])
        self.reject(report)
        del self.trees[RIGHT]
        report = compare_pair.compare(BASE, LEFT, RIGHT)
        report["right"]["error"] = "private_detail"
        result = console_reports.summarize(report)
        upload = console_reports.for_upload(report)
        self.assertEqual(console_reports.summarize(upload), result)
        self.assertNotIn("private_detail", str(upload))
        self.assertNotIn("private_detail", str(result))
        self.assertEqual([s["status"] for s in result["sides"]], ["findings", "incomplete"])
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["paths"]["unknown"], ["z.json"])
        # A revision lost after planning the page can hide some of its scheduled paths.
        self.reject(dict(report, right=dict(report["right"], context={"base_examples": []})))
        report["page"] = dict(number=1, count=1, size=2, total=2)
        upload = console_reports.for_upload(report)
        self.assertEqual(console_reports.summarize(upload), dict(result, page=report["page"]))
        report["right"]["finding_count"] = 1
        self.reject(report)

    def test_overlap_distinguishes_deletion_on_both_sides_from_a_modified_file(self):
        self.put(BASE, "gone.json")
        self.put(BASE, "changed.json")
        self.put(RIGHT, "changed.json", "[]")
        pair = compare_pair.compare(BASE, LEFT, RIGHT)
        paths = console_reports.summarize(pair)["paths"]
        self.assertEqual(paths["shared_different"], ["changed.json"])
        self.assertEqual(paths["shared_same"], ["gone.json"])
        pair["paths"].update(shared_same=["changed.json", "gone.json"], shared_different=[])
        self.reject(pair)
        pair["paths"].update(shared_same=[], shared_different=["changed.json", "gone.json"])
        self.reject(pair)

    def test_deleted_files_missing_objects_and_failed_context(self):
        self.put(BASE, "old.json")
        self.put(LEFT, "notes.md", "plain")
        report = verify_compare.compare(BASE, LEFT)
        self.assertEqual(console_reports.summarize(report)["status"], "limited")
        self.put(LEFT, "link", "private_detail", mode="120000")
        result = console_reports.summarize(verify_compare.compare(BASE, LEFT))
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["sides"][0]["files"][0]["status"], "incomplete")
        report["context"]["error"] = "private_detail"
        self.reject(report)
        report["status"] = "incomplete"
        self.assertNotIn("private_detail", str(console_reports.summarize(report)))

    def test_reject_inconsistent_pairs(self):
        self.put(LEFT, "x.json")
        self.put(RIGHT, "x.json")
        pair = compare_pair.compare(BASE, LEFT, RIGHT)
        for update in (dict(limited=1), dict(identical_heads=True), dict(status="incomplete"),
                       dict(head=LEFT), dict(base=RIGHT), dict(paths={}), dict(error="unexpected")):
            self.reject(dict(pair, **update))
        for group in (dict(shared_same=["y.json"]), dict(right_only=["x.json"]),
                      dict(shared_same=[]), dict(shared_same="x.json")):
            self.reject(dict(pair, paths=dict(pair["paths"], **group)))
        pair["paths"].update(shared_same=[], unknown=["x.json"])
        self.reject(pair)
        pair.update(status="incomplete", limited=True)
        self.assertEqual(console_reports.summarize(pair)["status"], "incomplete")

    def test_counts_types_lengths_and_path_safety(self):
        self.put(LEFT, "bad.json", "{")
        report = verify_compare.compare(BASE, LEFT)
        for malformed in (None, [], {}, {"status": "incomplete"}, {"base": BASE, "left": 2}):
            self.reject(malformed)
        for update in (dict(base="abc"), dict(head=BASE), dict(status="passed"), dict(limited=0),
                       dict(finding_count=True), dict(unscanned=-1), dict(removed=1), dict(incomplete_count=1),
                       dict(files=report["files"] * 2), dict(files=[{}] * 513), dict(context=[]),
                       dict(unscanned=5), dict(finding_count=0)):
            self.reject(dict(report, **update))
        for update in (dict(limited=True), dict(removed_examples=True), dict(examples=1),
                       dict(typescript={"limited": True}), dict(eligible=1, read=0), dict(error={})):
            self.reject(dict(report, context=dict(report["context"], **update)))
        item = report["files"][0]
        for name in ("../a", "C:/bad", "x\ny", "<script>", "a" * 513, "é" * 260,
                     "ghp_" + "Z" * 36, "sk-" + "Z" * 40, "asi_" + "Z" * 43, "api_key=value"):
            self.reject(dict(report, files=[dict(item, file=name)]))
        for update in (dict(status="passed"), dict(level="text"), dict(calls_limited=1),
                       dict(findings=[{}] * 4097), dict(change=None), dict(duplicates_limited=True)):
            self.reject(dict(report, files=[dict(item, **update)]))
        for update in (dict(rule="bad\n"), dict(rule={"message": "private_detail"}), dict(line=0),
                       dict(line=True), dict(line=10**14), dict(rule="sk-" + "Z" * 30)):
            copy = deepcopy(report)
            copy["files"][0]["findings"][0].update(update)
            self.reject(copy)
        for update in (dict(summary="a" * 161), dict(check="Bearer " + "A" * 40), dict(status="removed"),
                       dict(line=False), dict(line=0), dict(summary=None)):
            self.reject(dict(report, files=[dict(item, change=dict(item["change"], **update))]))
