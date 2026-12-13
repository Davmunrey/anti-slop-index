# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check both sides of the comparison independently of Git and Actions."""

import unittest

from scorer import pair_summary

BASE, LEFT, RIGHT = "a" * 40, "b" * 40, "c" * 40
REPO = "team/project.js"


def item(name):
    return {
        "file": name,
        "status": "passed",
        "findings": [],
        "source": "private text",
        "change": {"summary": "Changed a source file.", "check": "Review the caller.", "patch": "private text"},
    }


def review():
    def side(head):
        return {
            "head": head,
            "base": BASE,
            "status": "passed",
            "limited": False,
            "files": [item("src/order.py")],
            "finding_count": 0,
            "incomplete_count": 0,
            "unscanned": 0,
        }

    return {
        "base": BASE,
        "status": "passed",
        "limited": False,
        "left": side(LEFT),
        "right": side(RIGHT),
        "paths": {
            "shared_different": ["src/order.py"],
            "shared_same": [],
            "left_only": [],
            "right_only": [],
            "unknown": [],
        },
    }


def render(report):
    return pair_summary.render(report, REPO, 15, 20)


class PairSummary(unittest.TestCase):
    def test_links_overlap_and_repair_on_both_heads(self):
        data = review()
        data.update(status="findings", limited=True)
        for side in ("left", "right"):
            result = data[side]
            result.update(status="findings", finding_count=1)
            path = result["files"][0]
            path["change"].update(line=2, added=1, removed=1)
            path["findings"].append(
                {
                    "rule": "PY-CALL001",
                    "line": 3,
                    "column": 7,
                    "problem": "Missing argument.",
                    "fix": "Pass the discount.",
                    "message": "private text",
                    "caller": {"file": "src/cart.py", "line": 8},
                }
            )
        data["left"]["limited"] = True
        data["left"]["files"].insert(0, item("a.py"))
        data["paths"]["left_only"].append("a.py")
        text = render(data)
        for target in ("pull/15", "pull/20", "commit/" + BASE, "commit/" + LEFT, "commit/" + RIGHT):
            self.assertIn(f"https://github.com/{REPO}/{target}", text)
        for sha in (LEFT, RIGHT):
            self.assertIn(f"/blob/{sha}/src/order.py#L3", text)
            self.assertIn(f"/blob/{sha}/src/cart.py#L8", text)
            self.assertIn(f"/blob/{sha}/src/order.py#L2", text)
        self.assertIn("findings · limited | 1 | 0 | 0", text)
        self.assertIn("Limited review", text)
        self.assertLess(text.index("src/order.py"), text.index("Only #15 · 1"))
        changes = text.split("#### What changed")[1]
        self.assertLess(changes.index("src/order.py"), changes.index("a.py"))
        self.assertIn("Review the caller.", changes)
        self.assertEqual(text.count("PY-CALL001"), 2)
        self.assertEqual(text.count("Pass the discount."), 2)
        self.assertNotIn("private", text)

    def test_evidence_keeps_removed_inputs_and_context_errors_visible(self):
        data = review()
        data["left"]["context"] = {
            "examples": 4,
            "removed_examples": 1,
            "assertions": 2,
            "calls": 3,
            "typescript": {"calls": 5},
        }
        data["right"]["context"] = {"error": "Check the policy."}
        text = render(data)
        self.assertIn("**#15** · Business examples checked 4 · Removed inputs 1", text)
        self.assertIn("Assertions compared 2 · Related Python calls 3 · TypeScript calls 5", text)
        self.assertIn("#20 repository checks incomplete", text)
        self.assertIn("Check the policy.", text)
        data["left"]["context"]["assertions"] = "invalid"
        with self.assertRaises(ValueError):
            render(data)

    def test_identical_commits_keep_both_pr_links_and_one_detail(self):
        data = review()
        data["right"] = data["left"]
        data["paths"].update(shared_same=["src/order.py"], shared_different=[])
        text = render(data)
        self.assertIn("Same result · 1", text)
        self.assertIn("same commit", text)
        self.assertIn("/pull/20", text)
        self.assertEqual(text.count("Review the caller."), 1)
        self.assertNotIn("#### Findings", text)

    def test_missing_revisions_do_not_turn_into_zero_findings(self):
        data = review()
        data["status"] = "incomplete"
        data["paths"].update(unknown=["src/order.py"], shared_different=[])
        data["left"] = {
            "base": BASE,
            "head": LEFT,
            "files": [],
            "status": "incomplete",
            "limited": True,
            "error": "private",
        }
        data["right"].update(status="incomplete", incomplete_count=1, unscanned=2)
        data["right"]["files"][0].update(status="incomplete", next_step="Install the linter.")
        text = render(data)
        self.assertIn("— | — | —", text)
        self.assertIn("0 | 1 | 2", text)
        self.assertIn("Unknown · 1", text)
        self.assertIn("Install the linter.", text)
        self.assertNotIn("private", text)
        failed = render({"status": "incomplete", "error": "private"})
        self.assertIn("Comparison incomplete", failed)
        self.assertNotIn("private", failed)

    def test_odd_paths_and_details_do_not_create_markup(self):
        data = review()
        name = "x|\x60@person\n<br>](javascript:bad).py"
        data["paths"]["shared_different"] = [name]
        for side in ("left", "right"):
            row = item(name)
            row["change"].update(line=7, summary="### @person\n<p>", check="|comment\x60")
            row["findings"].append(
                {"rule": "\x60@person", "line": 5, "column": 2, "problem": "<img>", "fix": "\n<body>"}
            )
            data[side].update(files=[row], status="findings", finding_count=1)
        text = render(data)
        for raw in ("<", "@person", "javascript:", "private", "\x60|", "|comment"):
            self.assertNotIn(raw, text)
        self.assertIn("%0A%3Cbr%3E", text)

    def test_caps_preview_and_stops_on_a_whole_row(self):
        data = review()
        paths = ["é" * 90 + f"/file-{i}.py" for i in range(512)]
        data["paths"]["shared_different"] = paths
        for side in ("left", "right"):
            data[side]["files"] = [item(name) for name in paths]
        text = render(data)
        self.assertIn("507 more shared paths differ", text)
        self.assertLessEqual(len(text.encode()), 128 * 1024)
        self.assertIn("Summary truncated", text)
        self.assertTrue(text.split("\n**Summary truncated")[0].rstrip().endswith("Review the caller."))

    def test_invalid_metadata_never_builds_links_or_exposes_errors(self):
        for repo, a, b in (
            ("t/..", 1, 2),
            ("t/r)\nprivate", 1, 2),
            (REPO, 1, 1),
            (REPO, True, 2),
            (REPO, 0, 3),
            (REPO, 3, 10**12),
        ):
            with self.assertRaises(ValueError):
                pair_summary.render(review(), repo, a, b)
        for group, edits in (
            ("left", {"head": "private"}),
            ("right", {"base": LEFT}),
            ("left", {"status": "private"}),
            ("right", {"unscanned": False}),
            ("paths", {"unknown": "private"}),
            ("left", {"error": "private"}),
        ):
            data = review()
            data[group].update(edits)
            with self.assertRaises(ValueError) as raised:
                render(data)
            self.assertNotIn("private", str(raised.exception))

    def test_examples_are_aligned_by_explicit_base_id_only(self):
        data = review()
        data["left"]["context"] = dict(examples=2, base_examples=[
            dict(case=3, result="mismatch"), dict(case=5, result="match")])
        data["right"]["context"] = dict(examples=1, base_examples=[
            dict(case=5, result="unknown"), dict(case=3, result="match"), dict(case=64, result="unknown")])
        text = render(data)
        self.assertIn("/blob/" + BASE + "/anti-slop.contracts.json", text)
        self.assertIn("| 3 | mismatch | match |\n| 5 | match | unknown |\n| 64 | not checked | unknown |", text)
        data["left"]["context"] = dict(examples=20)
        self.assertIn("| 3 | not checked | match |", render(data))
        row = dict(case=1, result="match")
        for bad in ([row, row], [row] * 65, [dict(row, result="private")], [dict(row, case=True)],
                    [dict(row, case=0)], [dict(row, case=65)], {}, [None], [dict()]):
            data["left"]["context"] = dict(base_examples=bad)
            with self.assertRaises(ValueError):
                render(data)
