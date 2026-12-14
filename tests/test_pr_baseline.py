# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Block only on findings a pull request introduces. Older findings stay visible."""
from collections import Counter
import json
import os
import re
import time
import unittest
from unittest.mock import Mock, patch

from scorer import pr_baseline, pr_bot, pr_comment, pr_scan, review_diff, verify
from test_pr_context import BASE, HEAD, Repository
from test_pr_scan import blob, snapshot

SHELL = b"import subprocess\n\n\ndef go(cmd):\n    return subprocess.run(cmd)\n\n\nLIMIT = 1\n"
SHELL_NEW = SHELL.replace(b"LIMIT = 1", b"LIMIT = 2")


def lint(source, suffix):
    """Flag each call to run and each bare call to an undefined function, like a linter would."""
    issues = []
    first = "# first run only" in source
    for number, text in enumerate(source.split("\n"), 1):
        if "run(" in text and not (first and issues):
            issues.append(dict(rule="S603", name="subprocess-without-shell-equals-true", line=number, column=5))
        name = re.fullmatch(r"(\w+)\(\)", text.strip())
        if name and f"def {name[1]}(" not in source:
            issues.append(dict(rule="F821", name="undefined-name", line=number, column=1))
    return issues


def fails_on_base(error):
    """Check the head normally. Fail on the base version, which still has LIMIT = 1."""
    def check(source, suffix):
        if "= 2" not in source:
            raise error
        return lint(source, suffix)
    return check


def github_patch(old, new, name):
    """Drop the file headers, as the pull request files API does."""
    body = review_diff.unified_patch(old.decode(), new.decode(), name).split("\n", 2)[2]
    rows = body.splitlines()
    return dict(patch=body, additions=sum(row.startswith("+") for row in rows),
                deletions=sum(row.startswith("-") for row in rows))


def oid(data):
    return Repository({}, {"x": data}).trees[f"git/trees/{HEAD}?recursive=1"]["tree"][0]["sha"]


class BaseFindings(unittest.TestCase):
    def scan(self, base, head, *, renamed=None, blocked=(), many=None, check=lint, raw=None):
        """Serve both snapshots through the same routes as the GitHub reader."""
        renamed = renamed or {}
        repo = Repository(base, head)
        entries = []
        for name in sorted(head):
            before = renamed.get(name, name)
            if base.get(before) == head[name] and before == name:
                continue
            item = dict(filename=name, sha=oid(head[name]))
            if before not in base:
                item["status"] = "added"
            else:
                item.update(github_patch(base[before], head[name], name),
                            status="renamed" if before != name else "modified")
                if before != name:
                    item["previous_filename"] = before
            entries.append(item)
        event = {**snapshot(len(entries), HEAD), "base": {"sha": BASE}}
        self.routes = []

        def get(route):
            self.routes.append(route)
            if route == "pulls/7":
                return event
            if route == "pulls/7/files?per_page=100":
                return entries
            if route.startswith("git/blobs/"):
                sha = route.rsplit("/", 1)[1]
                if sha in blocked:
                    raise OSError("private failure")
                return {**blob((raw or {}).get(sha, repo.blobs[sha])), "sha": sha}
            return repo.get(route)

        with patch.object(verify, "check_python", side_effect=check), \
                patch.object(verify, "check_js", return_value=[]):
            return pr_scan.scan(get, 7, read_many=many, with_context=True)

    def findings(self, report, index=0):
        return [(i["rule"], i["line"], i["scope"], i.get("preexisting", False))
                for i in report["files"][index]["findings"]]

    def test_old_finding_on_an_unchanged_line_no_longer_blocks(self):
        report = self.scan({"tool.py": SHELL}, {"tool.py": SHELL_NEW})
        self.assertEqual(self.findings(report), [("S603", 5, "context", True)])
        self.assertFalse(pr_comment.needs_review(report))
        self.assertNotIn("baseline", report)
        # The import graph already read the base tree. Reuse it.
        self.assertEqual(self.routes.count(f"git/trees/{BASE}?recursive=1"), 1)
        self.assertNotIn("subprocess.run", json.dumps(report))
        comment = pr_comment.render(report, 7)
        self.assertIn("<summary>Found before this pull request · does not block · 1 finding</summary>", comment)
        self.assertIn("1 finding · 1 found before this PR", comment)
        self.assertIn("1 finding on an unchanged line was already in the base version, "
                      "so the automated check leaves it out.", comment)
        self.assertNotIn("Findings require review", comment)
        self.assertNotIn("Automated check blocked", comment)
        self.assertNotIn("found no issues", comment)
        summary = "\n".join(pr_bot._summary_rows(report))
        self.assertIn("#### Found before this pull request · does not block", summary)
        self.assertIn("already in the base version", summary)

    def test_same_rule_on_an_unchanged_line_that_the_base_lacks_still_blocks(self):
        # Removing the definition makes the untouched call on line 5 fail. Line 6 failed before.
        old = b"def helper():\n    return 1\n\n\nhelper()\nother()\n"
        new = old.replace(b"def helper", b"def renamed")
        report = self.scan({"app.py": old}, {"app.py": new})
        self.assertEqual(self.findings(report), [("F821", 5, "context", False), ("F821", 6, "context", True)])
        self.assertTrue(pr_comment.needs_review(report))
        why = pr_comment._why_result(report)
        self.assertIn("Findings require review (1 outside the edited lines).", why)
        self.assertIn("1 finding on an unchanged line was already in the base version", why)
        comment = pr_comment.render(report, 7)
        self.assertIn("Automated check blocked", comment)
        offsets = [comment.index(text) for text in ("#### Elsewhere in the file", "app.py:5:1",
                                                    "<summary>Found before this pull request", "app.py:6:1")]
        self.assertEqual(offsets, sorted(offsets))

    def test_edited_line_blocks_even_when_the_base_has_the_same_rule_and_text(self):
        # Only the indentation changes, so the stripped text matches the base exactly.
        nested = SHELL.replace(b"    return subprocess.run(cmd)", b"    if cmd:\n        return subprocess.run(cmd)")
        report = self.scan({"tool.py": SHELL}, {"tool.py": nested})
        self.assertEqual(self.findings(report), [("S603", 6, "changed", False)])
        self.assertTrue(pr_comment.needs_review(report))
        # A copy of the old line is new. Only the unchanged original is from the base.
        copy = SHELL_NEW + b"\n\ndef again(cmd):\n    return subprocess.run(cmd)\n"
        report = self.scan({"tool.py": SHELL}, {"tool.py": copy})
        self.assertEqual(self.findings(report), [("S603", 5, "context", True), ("S603", 12, "changed", False)])
        self.assertTrue(pr_comment.needs_review(report))
        self.assertIn("(1 on edited lines)", pr_comment._why_result(report))

    def test_two_identical_new_findings_cannot_share_one_base_finding(self):
        # The edit on line 1 makes the checker flag a second unchanged copy of the same line.
        old = b"# first run only\nrun(cmd)\nrun(cmd)\n"
        report = self.scan({"jobs.py": old}, {"jobs.py": old.replace(b"first run only", b"every run")})
        self.assertEqual(self.findings(report), [("S603", 2, "context", True), ("S603", 3, "context", False)])
        self.assertTrue(pr_comment.needs_review(report))

    def test_renamed_file_is_compared_with_its_previous_path(self):
        report = self.scan({"old.py": SHELL}, {"new.py": SHELL_NEW}, renamed={"new.py": "old.py"})
        self.assertEqual(self.findings(report), [("S603", 5, "context", True)])
        self.assertFalse(pr_comment.needs_review(report))

    def test_added_file_and_unreadable_base_keep_blocking(self):
        report = self.scan({}, {"tool.py": SHELL})
        self.assertEqual(self.findings(report), [("S603", 5, "changed", False)])
        # An added file has no base version to read.
        self.assertEqual(sum(route.startswith("git/blobs/") for route in self.routes), 1)
        self.assertTrue(pr_comment.needs_review(report))
        old = SHELL.replace(b"LIMIT", b"LIMIT_")
        cases = {
            "unreadable": (dict(blocked=[oid(old)]), "read"),
            "different bytes": (dict(raw={oid(old): old + b"# other\n"}), "read"),
            "binary": (dict(raw={oid(old): old.replace(b"\n\n\n", b"\n\0\n")}), "read"),
            "checker missing": (dict(check=fails_on_base(FileNotFoundError)), "check"),
            "checker crash": (dict(check=fails_on_base(RuntimeError)), "check"),
        }
        for label, (options, reason) in cases.items():
            with self.subTest(label):
                report = self.scan({"tool.py": old}, {"tool.py": SHELL_NEW.replace(b"LIMIT", b"LIMIT_")},
                                   **options)
                self.assertEqual(self.findings(report), [("S603", 5, "context", False)])
                self.assertTrue(pr_comment.needs_review(report))
                # The comment says why the old finding could not be proven, without private detail.
                self.assertEqual(report["baseline"], {"unproven": {reason: 1}})
                comment = pr_comment.render(report, 7)
                self.assertIn("1 file could not be compared with the base version (1 because the base "
                              + ("version could not be read" if reason == "read" else "check did not finish")
                              + "), so its findings outside the edited lines still block.", comment)
                self.assertNotIn("private failure", comment)

    def test_lines_that_linters_could_number_differently_are_never_matched(self):
        for marker in ("\u2028", "\r", "\x0c"):
            with self.subTest(marker=repr(marker)):
                self.assertIsNone(pr_baseline.line_keys(f"a = 1 # x{marker}y\nb\n".encode(), {2}))
        self.assertIsNone(pr_baseline.line_keys(b"\xff\n", {1}))
        crlf = pr_baseline.line_keys(b"\xef\xbb\xbf  a = 1\r\n\r\n", [1, 2, 3, "1", True])
        self.assertEqual(crlf, pr_baseline.line_keys(b"a = 1\n\n", {1, 2}))
        self.assertEqual(sorted(crlf), [1, 2])
        self.assertEqual(pr_baseline.line_keys(b"", {1}), {})
        self.assertEqual(pr_baseline.line_keys(b"x\n  b", {2})[2], pr_baseline.line_keys(b"b\n", {1})[1])
        # A JavaScript parser would count the separator in this comment as a line break.
        old = SHELL.replace(b"import subprocess", b"import subprocess  # \xe2\x80\xa8")
        report = self.scan({"tool.py": old}, {"tool.py": old.replace(b"LIMIT = 1", b"LIMIT = 2")})
        self.assertEqual(self.findings(report), [("S603", 5, "context", False)])

    def test_batched_reads_fall_back_to_one_request_and_respect_the_file_budget(self):
        head = {f"m{i}.py": SHELL_NEW.replace(b"LIMIT", f"LIMIT{i}".encode()) for i in range(10)}
        base = {name: data.replace(b"= 2", b"= 1") for name, data in head.items()}
        repo = Repository(base, head)
        # The batch returns the wrong bytes for one base blob. Its own request recovers it.
        wrong = min(map(oid, base.values()))
        many = Mock(side_effect=lambda ids: {sha: b"wrong" if sha == wrong else repo.blobs[sha] for sha in ids})
        report = self.scan(base, head, many=many)
        self.assertTrue(all(self.findings(report, i) == [("S603", 5, "context", True)] for i in range(10)))
        self.assertFalse(pr_comment.needs_review(report))
        self.assertIn("10 found before this PR", pr_comment.render(report, 7))
        # Head blobs come from the batch reader. Only one base blob needed its own request.
        self.assertEqual(sum(route.startswith("git/blobs/") for route in self.routes), 1)
        with patch.object(pr_baseline, "MAX_FILES", 3):
            report = self.scan(base, head, many=many)
        self.assertEqual(sum(f["findings"][0].get("preexisting", False) for f in report["files"]), 3)
        self.assertTrue(pr_comment.needs_review(report))
        self.assertEqual(report["baseline"], {"unproven": {"limit": 7}})
        self.assertIn("7 files could not be compared with the base version (7 over the comparison limit)",
                      pr_comment.render(report, 7))
        with patch.object(pr_baseline, "MAX_BYTES", 2 * len(SHELL) + 2):
            report = self.scan(base, head, many=many)
        self.assertEqual(sum(f["findings"][0].get("preexisting", False) for f in report["files"]), 2)
        self.assertEqual(report["baseline"], {"unproven": {"limit": 8}})


class MarkDirectly(unittest.TestCase):
    def pending(self, data=SHELL_NEW, path="tool.py"):
        issue = dict(rule="S603", line=5, scope="context")
        entry = dict(filename="tool.py", status="modified")
        return issue, [pr_baseline.candidates(entry, data, [issue])], {path: (oid(SHELL), len(SHELL))}

    def test_candidates_need_a_modified_file_a_valid_path_and_an_unchanged_line(self):
        issue = dict(rule="S603", line=5, scope="context")
        for entry, findings in ((dict(filename="a.py", status="added"), [issue]),
                                (dict(filename="a.py", status="copied", previous_filename="b.py"), [issue]),
                                (dict(filename="a.py", status="modified"), [dict(issue, scope="changed")]),
                                (dict(filename="a.py", status="renamed", previous_filename="../b.py"), [issue]),
                                (dict(filename="a.py", status="renamed"), [issue]),
                                (dict(filename="a.py", status="modified"), [dict(issue, line=99)])):
            with self.subTest(entry=entry, findings=findings):
                self.assertIsNone(pr_baseline.candidates(entry, SHELL_NEW, findings))

    def test_tree_reads_and_size_limits_fail_closed(self):
        issue, pending, tree = self.pending()
        get = Mock(side_effect=OSError("private"))
        self.assertEqual(pr_baseline.mark(get, None, BASE, []), 0)
        self.assertEqual(pr_baseline.mark(get, None, BASE, pending, time.monotonic() - 1), 0)
        get.assert_not_called()
        self.assertEqual(pr_baseline.mark(get, None, BASE, pending), 0)
        get.assert_called_once_with(f"git/trees/{BASE}?recursive=1")
        for small in ({}, {"tool.py": (oid(SHELL), verify.LIMIT + 1)}):
            self.assertEqual(pr_baseline.mark(Mock(), None, BASE, pending, tree=small), 0)
        many = Mock(side_effect=ValueError)
        self.assertEqual(pr_baseline.mark(Mock(side_effect=OSError), many, BASE, pending, tree=tree), 0)
        self.assertNotIn("preexisting", issue)
        expired = Mock()
        self.assertEqual(pr_baseline.mark(expired, None, BASE, pending, time.monotonic() - 1, tree), 0)
        expired.assert_not_called()

    def test_compare_counts_each_file_it_could_not_compare_by_reason(self):
        issue, pending, tree = self.pending()
        late = time.monotonic() - 1
        failing = Mock(side_effect=OSError("private"))
        cases = [
            ((Mock(), None, BASE, []), {}),
            ((failing, None, BASE, pending, late), {"time": 1}),
            ((failing, None, BASE, pending), {"read": 1}),
            ((Mock(), None, BASE, pending, None, {}), {"read": 1}),
            ((Mock(), None, BASE, pending, None, {"tool.py": (oid(SHELL), verify.LIMIT + 1)}), {"limit": 1}),
            ((failing, Mock(side_effect=ValueError), BASE, pending, None, tree), {"read": 1}),
            ((Mock(), None, BASE, pending, late, tree), {"time": 1}),
            ((Mock(), None, BASE, pending * 3, None, tree), {"read": 3}),
        ]
        for args, expected in cases:
            with self.subTest(args=args[3:]):
                self.assertEqual(pr_baseline.compare(*args), (0, Counter(expected)))
        with patch.object(pr_baseline, "MAX_FILES", 0):
            self.assertEqual(pr_baseline.compare(Mock(), None, BASE, pending, None, tree), (0, Counter(limit=1)))
        # A read that failed in time stays a read failure, even when a slow base check of another file
        # passes the deadline before this file's turn comes.
        clock = [0.0]
        first = dict(issue)
        other = ("a.py", "a.py", [(first, b"k")])
        both = {**tree, "a.py": (oid(SHELL_NEW), len(SHELL_NEW))}

        def slow(name, data):
            clock[0] += 10
            return Counter()

        many = Mock(return_value={oid(SHELL_NEW): SHELL_NEW})
        with patch.object(time, "monotonic", lambda: clock[0]), patch.object(pr_baseline, "_base_findings", slow):
            self.assertEqual(pr_baseline.compare(failing, many, BASE, [other] + pending, 5, both),
                             (0, Counter(read=1)))
        # Blobs the deadline kept from being read count as time, in a later group or as a single request.
        clock[0] = 0.0
        ticking = Mock(side_effect=lambda ids: clock.__setitem__(0, 10) or {})
        with patch.object(time, "monotonic", lambda: clock[0]), patch.object(pr_baseline, "BATCH_SIZE", 1):
            self.assertEqual(pr_baseline.compare(failing, ticking, BASE, [other] + pending, 5, both),
                             (0, Counter(time=2)))
        repo = Repository({"tool.py": SHELL}, {})
        with patch.object(pr_baseline, "_base_findings", return_value=None):
            self.assertEqual(pr_baseline.compare(repo.get, repo.many, BASE, pending), (0, Counter(check=1)))
        with patch.object(verify, "check_python", side_effect=lint):
            self.assertEqual(pr_baseline.compare(repo.get, repo.many, BASE, pending), (1, Counter()))
        self.assertTrue(issue["preexisting"])

    def test_tree_read_and_batch_success(self):
        repo = Repository({"tool.py": SHELL}, {})
        issue, pending, _ = self.pending()
        with patch.object(verify, "check_python", side_effect=lint):
            self.assertEqual(pr_baseline.mark(repo.get, repo.many, BASE, pending), 1)
        self.assertTrue(issue["preexisting"])
        _, pending, tree = self.pending()
        with patch.object(verify, "check_python", side_effect=lint):
            self.assertEqual(pr_baseline.mark(Mock(), Mock(return_value=None), BASE, pending, tree=tree), 0)

    def test_base_numbering_doubt_or_incomplete_text_proves_nothing(self):
        odd = SHELL.replace(b"import subprocess", b"import subprocess\rimport os")
        with patch.object(verify, "check_python", side_effect=lint):
            self.assertIsNone(pr_baseline._base_findings("tool.py", odd))
            self.assertEqual(pr_baseline._base_findings("tool.py", SHELL), Counter(
                {("S603", pr_baseline.line_keys(SHELL, {5})[5]): 1}))
        with patch.object(verify, "review_bytes", return_value=dict(status="passed", level="partial",
                                                                    findings=[], tool="x")):
            self.assertIsNone(pr_baseline._base_findings("tool.txt", SHELL))

    def test_match_ignores_findings_that_left_the_unchanged_lines(self):
        key = b"k"
        claims = [(dict(rule="S603", scope="changed"), key), (dict(rule="S603", scope="context"), key),
                  (dict(rule="F821", scope="context"), key)]
        self.assertEqual(pr_baseline.match(claims, Counter({("S603", key): 2})), 1)
        self.assertEqual([issue.get("preexisting") for issue, _ in claims], [None, True, None])


class GateAndComment(unittest.TestCase):
    def report(self, *issues, status="findings", **extra):
        item = dict(file="tool.py", tool="ruff", status=status, findings=list(issues))
        return {"sha": "f" * 40, "files": [item], "removed": 0, "unscanned": 0, **extra}

    def issue(self, scope, line=5, **extra):
        return verify.explain("ruff", dict(rule="S603", name="subprocess-without-shell-equals-true",
                                           line=line, column=5, scope=scope, **extra))

    def test_only_a_proven_old_finding_on_an_unchanged_line_leaves_the_gate(self):
        old = self.issue("context", preexisting=True)
        self.assertFalse(pr_comment.needs_review(self.report(old)))
        for mark in ("changed", "unknown", None):
            with self.subTest(scope=mark):
                self.assertTrue(pr_comment.needs_review(self.report(old, self.issue(mark, preexisting=True))))
        self.assertTrue(pr_comment.needs_review(self.report(self.issue("context", preexisting="true"))))
        self.assertTrue(pr_comment.needs_review(self.report()))
        # Every other reason to block stays.
        for options in (dict(unscanned=1), dict(context={"error": "Stopped."})):
            with self.subTest(options=options):
                report = self.report(old, **options)
                self.assertTrue(pr_comment.needs_review(report))
                self.assertIn("Required evidence is missing", pr_comment._why_result(report))
        incomplete = self.report(old, status="incomplete", reason="Partial.", next_step="Check locally.")
        self.assertTrue(pr_comment.needs_review(incomplete))
        self.assertIn("Required evidence is missing", pr_comment._why_result(incomplete))
        self.assertFalse(pr_comment.needs_review(self.report(old, status="passed")))
        self.assertTrue(pr_comment.needs_review(self.report(old, status="unknown")))

    def test_reason_for_a_missing_comparison_is_checked_and_shown_only_with_findings_outside_edits(self):
        gaps = {"time": 1, "read": 2, "limit": 3, "check": 4}
        report = self.report(self.issue("context"), baseline={"unproven": gaps})
        why = pr_comment._why_result(report)
        self.assertIn("10 files could not be compared with the base version (1 because the review ran out "
                      "of time; 2 because the base version could not be read; 3 over the comparison limit; "
                      "4 because the base check did not finish), so their findings outside the edited lines "
                      "still block.", why)
        self.assertNotIn("could not be compared", pr_comment._why_result(
            self.report(self.issue("changed"), baseline={"unproven": gaps})))
        self.assertNotIn("could not be compared", pr_comment._why_result(self.report(self.issue("context"))))
        for bad in ({"other": 1}, {"read": 0}, {"read": True}, {"read": "1"}, {"read": 10**12}, ["read"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                pr_comment.render(self.report(self.issue("context"), baseline={"unproven": bad}), 7)

    @patch.dict(os.environ, GITHUB_REPOSITORY="team/project")
    def test_comment_groups_old_findings_last_and_counts_them_in_the_reason(self):
        old = [self.issue("context", line=n, preexisting=True) for n in (7, 8)]
        report = self.report(self.issue("changed", line=2), *old,
                             advice=[dict(self.issue("context", line=3), rule="PY-ZERO001")])
        report["files"][0]["advice"] = report.pop("advice")
        comment = pr_comment.render(report, 7, "team/project")
        summary = "\n".join(pr_bot._summary_rows(report))
        for text in (comment, summary):
            self.assertIn("Findings require review (1 on edited lines).", text)
            self.assertIn("2 findings on unchanged lines were already in the base version, "
                          "so the automated check leaves them out.", text)
            # The comment collapses the older group. The Actions summary keeps a heading.
            older = "<summary>" if text is comment else "#### "
            offsets = [text.index(part) for part in ("#### On changed lines", "tool.py:2:5",
                                                     older + "Found before this pull request · does not block",
                                                     "tool.py:7:5", "tool.py:8:5")]
            self.assertEqual(offsets, sorted(offsets))
            self.assertIn("Suggestions need confirmation", text)
        self.assertIn("3 findings · 2 found before this PR · 1 suggestion", comment)
        self.assertIn("Automated check blocked", comment)
        answer = pr_comment.render(report, 7, "team/project", question="explain")
        self.assertIn("On changed lines · [`tool.py:2:5`]", answer)
        only_old = self.report(*old)
        answer = pr_comment.render(only_old, 7, "team/project", question="explain")
        self.assertIn("No blocking finding in this scan", answer)
        self.assertNotIn("Automated check blocked", answer)


if __name__ == "__main__":
    unittest.main()
