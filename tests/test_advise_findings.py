# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep a model finding only when its quoted evidence occurs in the reviewed code."""
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scorer import advise, ai_transport, review_bench, web

SOURCE = """def total(cents, discount):
    if discount > cents:
        return 0
    due = cents + discount
    return due
"""
LOCAL = ["--provider", "ollama", "--model", "local:small", "--findings", "cost.py"]
VALUE = "mock-" + "credential-9274"
GOOD = {"id": 1, "line": 3, "severity": "bug", "claim": "The discount is added instead of subtracted.",
        "evidence": "due = cents + discount", "test": "Expect 850 for 1000 cents with 150 off."}


def answer(*rows):
    return json.dumps({"findings": list(rows)})


class Findings(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        env = patch.dict(os.environ, {"OPENAI_API_KEY": VALUE}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        Path("cost.py").write_text(SOURCE)
        mock = patch.object(ai_transport, "request", return_value=answer(GOOD))
        self.send = mock.start()
        self.addCleanup(mock.stop)

    def cli(self, args, expected=0, plain=False):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = web.code_main(["advise", *args] + ([] if plain else ["--json"]))
        text = out.getvalue() + err.getvalue()
        self.assertEqual(code, expected, text)
        self.assertNotIn(VALUE, text)
        return text if plain else json.loads(text)

    def send_with(self, args):
        return self.cli(args + ["--send", self.cli(args)["preview_id"]])

    def test_preview_is_separate_from_advice_and_makes_no_request(self):
        findings = self.cli(LOCAL + ["--show-request"])
        advice = self.cli([a for a in LOCAL if a != "--findings"])
        self.assertEqual(findings["mode"], "findings")
        self.assertEqual(advice["mode"], "advice")
        self.assertNotEqual(findings["preview_id"], advice["preview_id"])
        self.assertIn("evidence", findings["request"]["messages"][0]["content"])
        self.assertIn("mismatch", self.cli(LOCAL + ["--send", advice["preview_id"]], 2)["error"])
        self.send.assert_not_called()

    def test_grounded_finding_is_relocated_to_its_quote(self):
        result = self.send_with(LOCAL + ["--case", "pr-7"])
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["rejected"], [])
        [finding] = result["findings"]
        self.assertEqual((finding["file"], finding["line"], finding["end_line"]), ("cost.py", 4, 4))
        self.assertEqual((finding["model_line"], finding["case"]), (3, "pr-7"))
        self.assertNotIn("changed", finding)
        display = self.cli(LOCAL + ["--send", self.cli(LOCAL)["preview_id"]], plain=True)
        self.assertIn('"cost.py":4 · bug · The discount is added', display)
        self.assertIn("Evidence · due = cents + discount", display)

    def test_invented_or_trivial_evidence_is_dropped(self):
        self.send.return_value = answer(dict(GOOD, evidence="due = cents - discount"),
                                        dict(GOOD, evidence="due", line=4), GOOD)
        result = self.send_with(LOCAL)
        self.assertEqual(len(result["findings"]), 1)
        self.assertEqual([r["model_line"] for r in result["rejected"]], [3, 4])
        self.assertTrue(all("evidence not found" in r["reason"] for r in result["rejected"]))
        display = self.cli(LOCAL + ["--send", self.cli(LOCAL)["preview_id"]], plain=True)
        self.assertIn("Dropped 2 findings", display)

    def test_empty_list_is_a_valid_answer(self):
        self.send.return_value = answer()
        result = self.send_with(LOCAL)
        self.assertEqual((result["findings"], result["rejected"]), ([], []))
        display = self.cli(LOCAL + ["--send", self.cli(LOCAL)["preview_id"]], plain=True)
        self.assertIn("No grounded findings", display)

    def test_malformed_or_injected_answers_are_rejected_whole(self):
        items = [{"id": 1, "file": "cost.py", "source": SOURCE}]
        for rows in ([dict(GOOD, id=0)], [dict(GOOD, id=True)], [dict(GOOD, line=0)], [dict(GOOD, severity="style")],
                     [dict(GOOD, claim="see https://example.org")], [dict(GOOD, claim="x\n::error::escape")],
                     [dict(GOOD, test=VALUE)], [dict(GOOD, evidence="x" * 301)], [dict(GOOD, extra=1)],
                     [{k: v for k, v in GOOD.items() if k != "test"}], [GOOD] * 101):
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "findings list"):
                advise._findings(answer(*rows), items, VALUE)
        for raw in ("[]", "{}", '{"findings":null}', '{"findings":[],"findings":[]}', "bad"):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, "findings list"):
                advise._findings(raw, items, VALUE)
        self.send.return_value = answer(dict(GOOD, claim=VALUE))
        with patch.dict(os.environ, {"ANTI_SLOP_LOCAL_KEY": VALUE}):
            digest = self.cli(LOCAL)["preview_id"]
            self.assertIn("No automatic retry", self.cli(LOCAL + ["--send", digest], 2)["error"])

    def test_salvage_drops_only_the_malformed_finding(self):
        items = [{"id": 1, "file": "cost.py", "source": SOURCE}]
        for bad in (dict(GOOD, line=0), dict(GOOD, claim="see https://example.org"), dict(GOOD, extra=1), "text", None,
                    dict(GOOD, claim="x\n::error::escape"), dict(GOOD, severity=[])):
            with self.subTest(bad=bad):
                kept, rejected = advise._findings(answer(bad, GOOD), items, VALUE, salvage=True)
                self.assertEqual(([f["claim"] for f in kept], [(r["claim"], r["reason"]) for r in rejected]),
                                 ([GOOD["claim"]], [("", "malformed finding")]))
        for text in (answer(dict(GOOD, test=VALUE), GOOD), "bad", "[]", answer(*[GOOD] * 101)):
            with self.subTest(text=text[:40]), self.assertRaisesRegex(ValueError, "findings list"):
                advise._findings(text, items, VALUE, salvage=True)

    def test_salvage_repairs_a_quote_but_never_invents_one(self):
        patch = ("@@ -1,3 +1,4 @@\n def total(rows):\n-    count = len(rows)\n+    count = len(rows) - 1\n"
                 "+    limit = count * 2\n     return count\n")
        items = [{"id": 1, "file": "a.py", "patch": patch},
                 {"id": 2, "file": "b.py", "patch": "@@ -1 +1 @@\n+other_name = 1\n"}]
        long = "    count = len(rows) - 1\n" + "    unknown = 0\n" * 40
        for quote, place in (
                ("+    count = len(rows) - 1", ("a.py", 2)),
                ("-    count = len(rows)\n+    count = len(rows) - 1", ("a.py", 2)),
                ("count = len(rows) - 1\\n    limit = count * 2", ("a.py", 2)),
                (long, ("a.py", 2)),
                ("other_name = 1", ("b.py", 1)),
                ("+    }", None), ("return x", None), ("made_up_call(rows, 1)", None)):
            with self.subTest(quote=quote[:40]):
                row = dict(GOOD, line=2, evidence=quote)
                kept, rejected = advise._findings(answer(row), items, "", salvage=True)
                self.assertEqual([(f["file"], f["line"]) for f in kept], [place] if place else [])
                self.assertEqual(len(rejected), 0 if place else 1)
                if place:
                    self.assertLessEqual(len(kept[0]["evidence"]), 300)
        both = [dict(item, patch=items[1]["patch"]) for item in items] + [items[0] | {"id": 3}]
        kept, _ = advise._findings(answer(dict(GOOD, id=3, line=1, evidence="other_name = 1")), both, "", salvage=True)
        self.assertEqual(kept, [])  # Two items hold the quote, so nothing says which one it means.

    def test_nearest_quote_wins_and_fenced_answers_are_read(self):
        source = "a = load(1)\nb = 2\nc = 3\nd = 4\na = load(1)\n"
        items = [{"id": 1, "file": "x.py", "source": source}]
        for hint, expected in ((1, 1), (2, 1), (4, 5), (9, 5)):
            fenced = "```json\n" + answer(dict(GOOD, line=hint, evidence="a = load(1)")) + "\n```"
            kept, _ = advise._findings(fenced, items, "")
            self.assertEqual(kept[0]["line"], expected)

    def test_limits_and_unknown_items_drop_single_findings(self):
        items = [{"id": 1, "file": "cost.py", "source": SOURCE}]
        # A small model may count findings in the id field. With one item, the quote check still applies.
        kept, rejected = advise._findings(answer(dict(GOOD, id=2), dict(GOOD, id=3, evidence="made up code")), items, "")
        self.assertEqual(([f["line"] for f in kept], [r["reason"] for r in rejected]),
                         ([4], ["evidence not found in the new version"]))
        kept, rejected = advise._findings(answer(*[dict(GOOD, line=n) for n in range(1, 5)]), items, "")
        self.assertEqual((len(kept), rejected[0]["reason"]), (3, "over the limit of 3 for an item or 12 in total"))
        two = items + [{"id": 2, "file": "other.py", "source": SOURCE}]
        kept, rejected = advise._findings(answer(dict(GOOD, id=2), dict(GOOD, id=3)), two, "")
        self.assertEqual(([f["file"] for f in kept], [(r["file"], r["reason"]) for r in rejected]),
                         (["other.py"], [(None, "unknown item")]))
        many = [dict(GOOD, id=n) for n in range(1, 5) for _ in range(3)] + [dict(GOOD, id=5)]
        kept, rejected = advise._findings(answer(*many), items * 5, "")
        self.assertEqual((len(kept), len(rejected)), (12, 1))

    def test_quotes_may_span_blank_lines_and_follow_git_line_breaks(self):
        source = "def f(x):\n    y = x + 1\n\n    return y / 0\n"
        items = [{"id": 1, "file": "x.py", "source": source}]
        kept, rejected = advise._findings(answer(dict(GOOD, line=2, evidence="y = x + 1\n\n    return y / 0")), items, "")
        self.assertEqual((kept[0]["line"], kept[0]["end_line"], rejected), (2, 4, []))
        lone = [{"id": 1, "file": "x.py", "source": "a = 1 \r b = 2\nc = 3\r\ntotal = 4\n"}]
        self.assertEqual(advise._new_side(lone[0])[0], {1: "a = 1 \r b = 2", 2: "c = 3", 3: "total = 4"})
        kept, _ = advise._findings(answer(dict(GOOD, evidence="total = 4")), lone, "")
        self.assertEqual(kept[0]["line"], 3)

    def test_a_chunk_keeps_the_line_numbers_of_its_file(self):
        items = [{"id": 1, "file": "x.py", "source": "keep = 1\nfee = rate * 3", "first_line": 400}]
        kept, _ = advise._findings(answer(dict(GOOD, line=401, evidence="fee = rate * 3")), items, "")
        self.assertEqual(kept[0]["line"], 401)

    def test_case_label_requires_findings_mode(self):
        self.assertIn("--case", self.cli([a for a in LOCAL if a != "--findings"] + ["--case", "x"], 2)["error"])
        self.assertIn("--case", self.cli(LOCAL + ["--case", "a\tb"], 2)["error"])
        self.assertIn("--case", self.cli(LOCAL + ["--case", ""], 2)["error"])
        self.send.assert_not_called()

    def test_patch_lines_follow_the_new_version_and_mark_changes(self):
        item = {"id": 1, "file": "x.py", "patch": "--- a/x.py\n+++ b/x.py\n@@ -10,4 +10,5 @@\n keep = 1\n"
                "-old = 2\n+new = old_total + 3\n same = 4\n tail = 5\n+extra = tail * 2\n"}
        lines, added = advise._new_side(item)
        self.assertEqual(lines, {10: "keep = 1", 11: "new = old_total + 3", 12: "same = 4", 13: "tail = 5",
                                 14: "extra = tail * 2"})
        self.assertEqual(added, {11, 14})
        row = dict(GOOD, line=40, evidence="same = 4\n tail = 5")
        kept, rejected = advise._findings(answer(row, dict(GOOD, evidence="old = 2")), [item], "")
        self.assertEqual((kept[0]["line"], kept[0]["end_line"], kept[0]["changed"]), (12, 13, False))
        self.assertEqual(len(rejected), 1)
        kept, _ = advise._findings(answer(dict(GOOD, evidence="new = old_total")), [item], "")
        self.assertTrue(kept[0]["changed"])

    def test_report_feeds_the_benchmark_directly(self):
        result = self.send_with(LOCAL + ["--case", "pr-7"])
        tool, findings = review_bench.load_findings(result)
        self.assertEqual(tool, "anti-slop findings ollama/local:small")
        truth = review_bench.load_truth({"defects": [{"id": "d", "case": "pr-7", "file": "cost.py", "lines": [4]}]})
        report = review_bench.score(truth, findings, tolerance=0, tool=tool)
        self.assertEqual((report["recall"], report["precision"]), (1.0, 1.0))
        self.assertEqual(report["by_kind"], {"bug": {"findings": 1, "matched": 1}})


if __name__ == "__main__":
    unittest.main()
