# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Tests for evals/blind_sheet.py."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "evals"))
import blind_sheet  # noqa: E402


def make_run(folder: Path) -> None:
    files = {
        "writing/post.baseline.1.md": "In today's fast-paced world, remote work matters.",
        "writing/post.skill.1.md": "Remote work saves a small team its office rent.",
        "writing/lonely.baseline.1.md": "Only one arm answered this prompt.",
        "design/page.baseline.1.html": "<h1>Unlock your potential</h1>",
        "design/page.skill.1.html": "<h1>Time sheets in one click</h1><script>1</script>",
        "dataviz/chart.baseline.1.py": "import matplotlib",
        "dataviz/chart.skill.1.py": "import matplotlib",
        "writing/post.baseline.2.md": "A second run.",
        "writing/post.skill.2.md": "Another second run.",
    }
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")


def build(run: Path, out: Path, *extra: str) -> str:
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        blind_sheet.main([str(run), "--out", str(out), "--seed", "3", *extra])
    return buffer.getvalue()


class Sheet(unittest.TestCase):
    def test_pairs_need_both_arms_and_chart_scripts_wait_to_be_rendered(self):
        with tempfile.TemporaryDirectory() as tmp:
            run, out = Path(tmp) / "run", Path(tmp) / "out"
            make_run(run)
            self.assertTrue(build(run, out).startswith("2 pairs."))
            key = json.loads((out / "key.json").read_text())
            self.assertEqual(sorted(p["prompt"] for p in key["pairs"].values()), ["page", "post"])
            for pair in key["pairs"].values():
                self.assertEqual({pair["A"], pair["B"]}, {"baseline", "skill"})
            self.assertTrue(build(run, Path(tmp) / "all", "--run", "1,2", "--with-code-charts")
                            .startswith("4 pairs."))

    def test_the_sheet_does_not_say_which_reply_had_the_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            run, out = Path(tmp) / "run", Path(tmp) / "out"
            make_run(run)
            build(run, out)
            sheet = (out / "sheet.html").read_text()
            for word in ("baseline", "skill", ".md", str(run)):
                self.assertNotIn(word, sheet)
            self.assertIn('sandbox="allow-scripts" srcdoc="&lt;h1&gt;Time sheets', sheet)
            self.assertIn("remote work matters.", sheet)


class Tally(unittest.TestCase):
    def test_answers_are_mapped_back_to_the_arms_and_every_answer_is_listed(self):
        with tempfile.TemporaryDirectory() as tmp:
            run, out = Path(tmp) / "run", Path(tmp) / "out"
            make_run(run)
            build(run, out)
            key = json.loads((out / "key.json").read_text())["pairs"]
            skill_side = {pid: "A" if p["A"] == "skill" else "B" for pid, p in key.items()}
            p1, p2 = sorted(key)
            answers = Path(tmp) / "answers.csv"
            answers.write_text(
                "rater,pair,choice,reason\n"
                f'ab,{p1},{skill_side[p1]},"Shorter, and it says something"\n'
                f"ab,{p2},none,Both fine\n"
                f"cd,{p1},{'B' if skill_side[p1] == 'A' else 'A'},Warmer\n"
                f"cd,{p2},,\n"
                "cd,P99,A,Not a pair\n", encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                blind_sheet.main(["--tally", str(out / "key.json"), str(answers)])
            report = buffer.getvalue()
            self.assertIn("| all | 1 | 1 | 1 | 3 |", report)
            self.assertIn("Shorter, and it says something", report)
            self.assertIn("3 answers from 2 raters.", report)
            self.assertIn("unknown pair 'P99'", report)


if __name__ == "__main__":
    unittest.main()
