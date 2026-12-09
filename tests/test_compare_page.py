# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Tests for the blind comparison page: scripts/compare_page.py and its tally."""
import hashlib
import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "evals"))
import blind_sheet  # noqa: E402
import compare_page  # noqa: E402


class Markdown(unittest.TestCase):
    def test_blocks(self):
        out = compare_page.markdown(
            "# Title\n\nOne line\nand the next\n\n- a\n  - nested\n- b\n\n1. one\n2. two\n\n"
            "| Name | Count |\n|---|--:|\n| x | 2 |\n\n> said\n\n---\n\n```html\n<b>bold</b>\n```")
        self.assertIn("<h1>Title</h1>", out)
        self.assertIn("<p>One line<br>\nand the next</p>", out)
        self.assertIn("<ul><li>a\n<ul><li>nested</li></ul></li><li>b</li></ul>", out)
        self.assertIn("<ol><li>one</li><li>two</li></ol>", out)
        self.assertIn('<th style="text-align:right">Count</th>', out)
        self.assertIn("<blockquote><p>said</p></blockquote>", out)
        self.assertIn("<hr>", out)
        self.assertIn("<pre><code>&lt;b&gt;bold&lt;/b&gt;</code></pre>", out)

    def test_items_apart_make_a_loose_list_and_keep_their_code(self):
        out = compare_page.markdown("1. one\n\n2. two\n\n   ```\n   code\n   ```\n3. three")
        self.assertIn("<li><p>two</p>\n<pre><code>code</code></pre></li>", out)
        self.assertEqual(out.count("<li>"), 3)

    def test_inline_marks(self):
        self.assertEqual(compare_page.inline("**Run `git add` first.**"),
                         "<strong>Run <code>git add</code> first.</strong>")
        self.assertEqual(compare_page.inline("`a*b*c`, *one*, snake_case_name, 2 * 3"),
                         "<code>a*b*c</code>, <em>one</em>, snake_case_name, 2 * 3")
        self.assertEqual(compare_page.inline("[site](https://x.org/?a=1&b=2) and [docs](docs/)"),
                         '<a href="https://x.org/?a=1&amp;b=2" rel="noopener noreferrer" target="_blank">'
                         'site</a> and <span class="link">docs</span>')

    def test_prose_escapes_every_tag(self):
        out = compare_page.markdown('<script>alert(1)</script>\n\n<img src=x onerror="alert(2)">')
        self.assertNotIn("<script", out)
        self.assertNotIn("<img", out)
        self.assertIn("&lt;script&gt;", out)

    def test_a_deck_drops_front_matter_and_notes_and_splits_outside_code(self):
        deck = ("---\nmarp: true\ntheme: default\n---\n\n# One\n\n<!-- _class: lead -->\n\n---\n\n"
                "# Two\n\n```\n---\n```\n\n<div style=\"display:flex\">\n<div>\n\n## 41\n\n</div>\n</div>")
        slides = compare_page.slides(deck)
        self.assertEqual(len(slides), 2)
        self.assertNotIn("marp", slides[0])
        self.assertNotIn("_class", slides[0])
        self.assertIn("<pre><code>---</code></pre>", slides[1])
        self.assertIn('<div style="display:flex">\n<div>', slides[1])
        doc, count = compare_page.deck_document(deck)
        self.assertEqual(count, 2)
        self.assertEqual(doc.count("<section>"), 2)

    def test_script_json_cannot_end_the_script(self):
        text = compare_page.json_for_script({"doc": "</script><script>alert(1)</script><!--"})
        self.assertNotIn("<", text)
        self.assertEqual(json.loads(text)["doc"], "</script><script>alert(1)</script><!--")


def make_runs(root: Path) -> Path:
    files = {
        "old/writing/post.baseline.1.md": "In today's fast-paced world, remote work matters.",
        "old/writing/post.skill.1.md": "Remote work saves a small team its office rent.",
        "old/writing/lonely.baseline.1.md": "Only one arm answered.",
        "old/writing/same.baseline.1.md": "Identical.",
        "old/writing/same.skill.1.md": "Identical.",
        "old/dataviz/chart.baseline.1.py": "import matplotlib",
        "old/dataviz/chart.skill.1.py": "import matplotlib",
        "old/dataviz/web.baseline.1.html": "<canvas></canvas>",
        "old/dataviz/web.skill.1.html": "<svg></svg>",
        "old/slides/deck.baseline.1.md": "# A deck",
        "old/slides/deck.skill.1.md": "# Old look",
        "new/slides/deck.skill.1.md": "# New look\n\n---\n\n# Second",
    }
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    config = root / "compare.json"
    config.write_text(json.dumps({"run": 1, "areas": [
        {"domain": "writing", "baseline": str(root / "old"), "skill": str(root / "old")},
        {"domain": "dataviz", "baseline": str(root / "old"), "skill": str(root / "old")},
        {"domain": "slides", "baseline": str(root / "old"), "skill": str(root / "new")},
    ]}), encoding="utf-8")
    return config


class Page(unittest.TestCase):
    def test_pairs_need_both_arms_and_differ_and_chart_scripts_wait(self):
        with tempfile.TemporaryDirectory() as tmp:
            pairs = blind_sheet.compare_pairs(make_runs(Path(tmp)))
            self.assertEqual([(p["domain"], p["prompt"]) for p in pairs],
                             [("writing", "post"), ("dataviz", "web"), ("slides", "deck")])
            deck = pairs[2]
            self.assertEqual(deck["files"]["skill"].parent.parent.name, "new")
            self.assertEqual(deck["ids"]["skill"],
                             hashlib.sha256(b"# New look\n\n---\n\n# Second").hexdigest()[:10])

    def test_the_page_data_says_nothing_about_the_arms(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = compare_page.page_data(make_runs(Path(tmp)))
            text = compare_page.json_for_script(data)
            for word in ("baseline", "skill", ".md", tmp):
                self.assertNotIn(word, text)
            for pair in data["pairs"]:
                ids = [r["id"] for r in pair["replies"]]
                self.assertEqual(ids, sorted(ids))
            kinds = {p["pair"]: {r["kind"] for r in p["replies"]} for p in data["pairs"]}
            self.assertEqual(kinds, {"writing/post": {"text"}, "dataviz/web": {"page"},
                                     "slides/deck": {"deck"}})
            self.assertEqual([a["id"] for a in data["areas"]], ["writing", "dataviz", "slides"])

    def test_the_built_page_in_docs_is_blind_and_current(self):
        page = (ROOT / "docs" / "compare" / "index.html").read_text(encoding="utf-8")
        script = re.search(r'<script type="application/json" id="data">(.*?)</script>', page, re.S).group(1)
        for word in ('"baseline"', '"skill"', ".baseline.", ".skill.", "evals/results"):
            self.assertNotIn(word, script)
        self.assertEqual(len(json.loads(script)["pairs"]), len(blind_sheet.compare_pairs()))


class Tally(unittest.TestCase):
    def test_answers_pasted_in_an_issue_map_back_to_the_arms(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_runs(Path(tmp))
            ids = {f"{p['domain']}/{p['prompt']}": p["ids"] for p in blind_sheet.compare_pairs(config)}
            post, web = ids["writing/post"], ids["dataviz/web"]
            issue = Path(tmp) / "issue.md"
            issue.write_text(
                "### Your answers\n\n```text\n"
                '"rater","page","pair","a","b","choice","reason"\n'
                f'"ab","v1","writing/post","{post["skill"]}","{post["baseline"]}","A","Says, ""something"""\n'
                f'"ab","v1","dataviz/web","{web["baseline"]}","{web["skill"]}","none","Both fine"\n'
                f'"ab","v1","slides/deck","x","y","A","Old page"\n'
                f'"ab","v1","code/none","x","y","A","No such pair"\n'
                "```\n\n### Did you write or edit any of the skills?\n\nNo\n", encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = blind_sheet.main(["--tally", str(config), str(issue)])
            report = buffer.getvalue()
            self.assertEqual(code, 0)
            self.assertIn('| writing | post | writing/post | ab | skill | Says, "something" |', report)
            self.assertIn("| all | 1 | 0 | 1 | 2 |", report)
            self.assertIn("2 answers from 1 rater. The reply shown as A was chosen once, "
                          "the one shown as B 0 times.", report)
            self.assertIn("slides/deck shows replies 'x' and 'y'", report)
            self.assertIn("unknown pair 'code/none'", report)


if __name__ == "__main__":
    unittest.main()
