# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review static import paths without running project code or requesting GitHub data."""
from copy import deepcopy
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import quote

from scorer import impact, pr_bot, pr_comment

SHA = "a" * 40
REPO = "shop/demo"
BASE = f"https://github.com/{REPO}/blob/{SHA}"
ROOT = "fees.ts"


def review(*traces, **overrides):
    graph = dict(roots=[ROOT], scanned=len(traces), eligible=len(traces), limited=False,
                 unresolved=0, traces=list(traces), omitted=0)
    graph.update(overrides)
    item = dict(file=ROOT, status="passed", tool="oxlint", findings=[])
    return dict(sha=SHA, files=[item], removed=0, unscanned=0, impact=graph)


def trace(name, line=7):
    return [{"file": ROOT}, {"file": name, "line": line}]


def summary(data):
    with patch.dict(os.environ, GITHUB_REPOSITORY=REPO):
        return "\n".join(pr_bot._summary_rows(data))


class ImpactDisplay(unittest.TestCase):
    def test_importers_link_to_the_head_and_test_candidates_precede_regular_modules(self):
        blobs, tree = {}, {}
        for path, data in {
                ROOT: b"export const fee = 300;",
                "cart.ts": b"// Cart\nexport {fee} from './fees';",
                "cart.spec.ts": b"// Cart boundary\n\nimport {fee} from './cart';",
                "store.ts": b"import {fee} from './fees';"}.items():
            oid = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
            blobs[oid] = data
            tree[path] = dict(sha=oid, size=len(data), mode="100644")
        other = {path: entry for path, entry in tree.items() if path != ROOT}
        graph = impact.analyze(other, tree, [ROOT], lambda keys: {key: blobs[key] for key in keys}, 0)
        data = review(**graph)
        original = deepcopy(data)
        for text in (pr_comment.render(data, 7, REPO), pr_comment.render(data, 7, REPO, question="tests"),
                     summary(data)):
            self.assertIn("3/3 unchanged files scanned", text)
            self.assertIn("3 potential dependents", text)
            self.assertNotIn("Partial import graph", text)
            self.assertIn("Test candidate", text)
            # The diagram names the same files first. Read the linked list below it.
            chains = text.split("Arrows follow static imports.")[1]
            first = next(line for line in chains.splitlines() if "cart.spec.ts" in line)
            self.assertLess(first.index(f"{BASE}/cart.spec.ts#L3"), first.index(f"{BASE}/cart.ts#L2"))
            self.assertIn("`fees.ts`", first)
            self.assertNotIn("export const", text)
            self.assertLess(chains.index("cart.spec.ts"), chains.index("store.ts"))
        self.assertFalse(pr_comment.needs_review(data))
        self.assertEqual(data, original)

    def test_partial_graph_discloses_omissions_without_blocking_a_clean_scan(self):
        data = review(trace("app.ts"), omitted=5, scanned=8, eligible=12, limited=True, unresolved=1)
        self.assertFalse(pr_comment.needs_review(data))
        for text in (pr_comment.render(data, 8), summary(data)):
            for label in ("8/12 unchanged files scanned", "6 potential dependents", "Partial import graph",
                          "4 files not scanned", "1 unresolved reference", "5 traces omitted"):
                self.assertIn(label, text)
            self.assertNotIn("Automated check blocked", text)
            self.assertNotIn("found no issues", text)
        self.assertIn("Manual review required", pr_comment.render(data, 8))
        self.assertIn("Import gaps", pr_comment.render(data, 8))
        data["unscanned"] = 1
        self.assertTrue(pr_comment.needs_review(data))

    def test_empty_graph_and_absent_graph_are_distinct(self):
        data = review()
        body = pr_comment.render(data, 5)
        self.assertIn("0/0 unchanged files scanned", body)
        self.assertIn("0 potential dependents", body)
        self.assertNotIn("Test candidate", body)
        del data["impact"]
        for text in (pr_comment.render(data, 5), summary(data)):
            self.assertNotIn("Import impact", text)

    def test_deletion_and_hostile_labels_never_link_to_an_absent_root_or_untrusted_url(self):
        name = "tests/é #3/`|](javascript:bad)@team\n<!--\u202e.ts"
        root = "old\n@name.ts"
        data = review([dict(file=root), dict(file=name, line=5)], roots=[root])
        data["removed"] = 1
        data["files"][0].update(file=root, status="removed", tool="deletion")
        for text in (pr_comment.render(data, 7, REPO), summary(data)):
            self.assertIn(f"{BASE}/{quote(name)}#L5", text)
            self.assertNotIn(f"{BASE}/{quote(root)}", text)
            for raw in ("@team", "@name", "\u202e", "javascript:bad"):
                self.assertNotIn(raw, text)

    def test_preview_cap_and_summary_cap_are_independent(self):
        files = [trace(f"view{i}.ts") for i in range(37)]
        data = review(*files, trace("tests/checkout.ts"), trace("tax.spec.tsx"), trace("test_prices.py"))
        body = pr_comment.render(data, 7, REPO)
        self.assertIn("Showing 3 of 40", body)
        self.assertEqual(body.count("**Test candidate**"), 3)
        # The text list stops at three paths. The diagram has its own cap of 15 files.
        self.assertNotIn("view0.ts", body.split("Arrows follow static imports.")[1])
        self.assertIn("The diagram shows 14 of 40 import paths.", body)
        self.assertIn('"view10.ts"', body)
        self.assertNotIn("view11.ts", body)
        full = summary(data)
        self.assertIn("view36.ts", full)
        self.assertIn("tests/checkout.ts", full)
        self.assertEqual(full.count("#L7"), 40)
        self.assertLess(full.index("</details>"), full.index("tests/checkout.ts"))
        self.assertNotIn("Showing 3", full)

    def test_comment_budget_retains_diagnostics_before_optional_traces(self):
        long = "x" * 480 + ".ts"
        paths = [[dict(file=ROOT)] + [dict(file=f"{i}{j}" + long, line=5) for j in range(4)] for i in range(3)]
        data = review(*paths)
        issue = dict(line=1, column=1, rule="F821", problem="Unknown.", fix="Resolve.")
        data["files"][0].update(status="findings", findings=[issue])
        for budget in (1400, 4700, 55_000):
            with patch.object(pr_comment, "COMMENT_BYTES", budget):
                body = pr_comment.render(data, 9)
            self.assertLessEqual(len(body.encode("utf-8")), budget)
            self.assertIn("Automated check blocked", body)
            self.assertIn("F821", body)
            self.assertIn("File coverage", body)
            self.assertIn("3 potential dependents", body)
            self.assertEqual(body.count("#L5") % 4, 0)
        self.assertEqual(body.count("#L5"), 12)

    def test_header_and_footer_survive_when_even_the_notice_would_overflow(self):
        data = review(trace("tests/test_shop.ts"))
        with patch.object(pr_comment, "COMMENT_BYTES", 750):
            body = pr_comment.render(data, 42)
        self.assertLessEqual(len(body.encode("utf-8")), 750)
        self.assertIn("1 potential dependent", body)
        self.assertTrue(body.endswith("`github-actions[bot]`"))
        self.assertNotIn("import paths", body)
        self.assertNotIn("tests/test_shop.ts", body)

    def test_summary_never_splits_import_routes_at_the_step_limit(self):
        name = "a" * 450
        route = [dict(file=ROOT)] + [dict(file=f"{name}{i}.js", line=i) for i in range(1, 5)]
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "summary.md"
            out.write_bytes(b"x" * (1024 * 1024 - 1500))
            with patch.dict(os.environ, GITHUB_REPOSITORY=REPO, GITHUB_STEP_SUMMARY=str(out)):
                pr_bot.write_summary(review(route))
            text = out.read_text(encoding="utf-8")
            self.assertIn("Summary truncated.", text)
            self.assertNotIn("#L1", text)
            self.assertLess(out.stat().st_size, 1024 * 1024)
