# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Engine tests. Rule content is tested by scripts/validate.py against each rule's own examples."""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scorer"))
import slop_score  # noqa: E402


def ruleset(unit, *rules):
    for rule in rules:
        rule.setdefault("title", rule["id"])
        rule["_re"] = slop_score.compile_rule(rule)
    return {"domain": "test", "unit": unit, "rules": list(rules)}


class ProseView(unittest.TestCase):
    def test_code_urls_and_comments_are_hidden_but_lines_survive(self):
        text = "One delve.\n```\ndelve\n```\nSee `delve` and https://x.dev/delve\n<!-- delve -->\nlast"
        view = slop_score.prose_view(text)
        self.assertEqual(view.count("delve"), 1)
        self.assertEqual(view.count("\n"), text.count("\n"))

    def test_ignore_block(self):
        text = "a\n<!-- slop-ignore-start -->\ndelve\n<!-- slop-ignore-end -->\nb"
        self.assertNotIn("delve", slop_score.prose_view(text))
        self.assertNotIn("delve", slop_score.raw_view(text))

    def test_curly_quotes_are_straightened(self):
        self.assertIn("it's", slop_score.prose_view("it’s"))


class Rules(unittest.TestCase):
    def test_phrase_stem_and_boundaries(self):
        rule = {"id": "T001", "phrases": ["delv*", "rich tapestry"]}
        pattern = slop_score.compile_rule(rule)
        self.assertEqual(len(pattern.findall("Delving into a rich\n tapestry, she delved.")), 3)
        self.assertFalse(pattern.search("The undelved self-delving"))

    def test_regex_rule_defaults_to_case_insensitive(self):
        pattern = slop_score.compile_rule({"id": "T002", "regex": r"^in conclusion\b"})
        self.assertTrue(pattern.search("x\nIn conclusion, y"))

    def test_allowance_forgives_hits_in_proportion_to_length(self):
        rules = ruleset("words", {"id": "T003", "regex": "—", "allowance": 2, "weight": 1})
        text = ("word " * 1000) + "— — —"
        result = slop_score.score_text(text, "test", rules)
        self.assertEqual(result["findings"][0]["hits"], 3)
        self.assertAlmostEqual(result["weighted_hits"], 1.0, places=1)

    def test_weight_and_line_numbers(self):
        rules = ruleset("lines", {"id": "T004", "regex": r"except:\s*pass", "weight": 3})
        text = "\n".join(["x = 1"] * 99 + ["try: f()", "except: pass"])
        result = slop_score.score_text(text, "test", rules)
        self.assertEqual(result["findings"][0]["examples"][0]["line"], 101)
        self.assertAlmostEqual(result["score"], 3 / 1.01, places=1)

    def test_tiny_input_does_not_explode(self):
        rules = ruleset("words", {"id": "T005", "phrases": ["delve"]})
        self.assertEqual(slop_score.score_text("delve", "test", rules)["score"], 5.0)

    def test_code_rules_see_code_that_prose_rules_skip(self):
        raw = ruleset("lines", {"id": "T006", "regex": "TODO"})
        prose = ruleset("words", {"id": "T007", "regex": "TODO"})
        text = "```\nTODO\n```"
        self.assertEqual(len(slop_score.score_text(text, "test", raw)["findings"]), 1)
        self.assertEqual(len(slop_score.score_text(text, "test", prose)["findings"]), 0)


class CommandLine(unittest.TestCase):
    def setUp(self):
        if "writing" not in slop_score.available_domains():
            self.skipTest("no writing rules yet")

    def run_cli(self, *argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = slop_score.main(list(argv))
        return code, buffer.getvalue()

    def test_clean_file_passes_and_sloppy_file_fails_the_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            clean = Path(folder, "clean.md")
            clean.write_text("The build takes four minutes. Caching the vendor folder cuts it to one.\n" * 20)
            sloppy = Path(folder, "sloppy.md")
            sloppy.write_text("In today's fast-paced world, let's delve into the rich tapestry of "
                              "innovation. It's not just a tool, it's a game-changer.\n" * 5)
            self.assertEqual(self.run_cli(str(clean), "--max-score", "5")[0], 0)
            code, output = self.run_cli(str(sloppy), "--max-score", "5")
            self.assertEqual(code, 1)
            self.assertIn("[writing]", output)

    def test_domain_is_guessed_from_extension(self):
        self.assertEqual(slop_score.detect_domains(Path("a.md"), "hello"), ["writing"])

    def test_code_files_also_get_the_shipping_checks(self):
        if "shipping" not in slop_score.available_domains():
            self.skipTest("no shipping rules")
        self.assertEqual(slop_score.detect_domains(Path("server.js"), "x"), ["code", "shipping"])
        self.assertEqual(slop_score.detect_domains(Path("Page.tsx"), "x"), ["code", "design", "shipping"])
        result = slop_score.score_text("app.use(cors());\n" + "const a = 1;\n" * 30, "shipping")
        self.assertEqual([f["id"] for f in result["findings"]], ["P001"])



SPANISH = ("El equipo revisó la propuesta durante la mañana y decidió que la versión nueva saldrá en marzo. "
           "Los cambios son pequeños, pero corrigen dos errores que los usuarios habían señalado. ")
ENGLISH = ("The team read the proposal in the morning and decided that the new version will ship in March. "
           "The changes are small, but they fix two bugs that users had reported. ")


class LanguageGuess(unittest.TestCase):
    def setUp(self):
        if "writing-es" not in slop_score.available_domains():
            self.skipTest("no Spanish writing rules")

    def test_spanish_prose_gets_the_spanish_rules(self):
        self.assertEqual(slop_score.guess_language(SPANISH * 3), "es")
        self.assertEqual(slop_score.detect_domains(Path("a.md"), SPANISH * 3), ["writing-es"])

    def test_english_prose_and_short_texts_keep_the_english_rules(self):
        self.assertEqual(slop_score.detect_domains(Path("a.md"), ENGLISH * 3), ["writing"])
        self.assertEqual(slop_score.detect_domains(Path("a.md"), SPANISH[:120]), ["writing"])

    def test_a_spanish_page_with_english_code_is_still_spanish(self):
        text = SPANISH * 3 + "\n```\n" + "the value of the key is in the table and it is not set\n" * 10 + "```\n"
        self.assertEqual(slop_score.guess_language(text), "es")

    def test_areas_without_a_spanish_file_are_left_alone(self):
        self.assertEqual(slop_score.detect_domains(Path("a.py"), SPANISH * 3), ["code", "shipping"])

    def test_an_explicit_domain_wins(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "nota.md")
            path.write_text(SPANISH * 3)
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                slop_score.main([str(path), "--domain", "writing"])
            self.assertIn("[writing]", buffer.getvalue())
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                slop_score.main([str(path)])
            self.assertIn("[writing-es]", buffer.getvalue())


class Notices(unittest.TestCase):
    def test_an_unscored_rule_is_listed_and_does_not_count(self):
        rules = ruleset("words",
                        {"id": "T1", "regex": r"\[gap\]", "scored": False},
                        {"id": "T2", "regex": r"\bdelve\b", "weight": 2})
        result = slop_score.score_text("We delve into it. Fill in [gap] and [gap].", "test", rules)
        self.assertEqual([f["id"] for f in result["findings"]], ["T2"])
        self.assertEqual(result["notices"][0]["id"], "T1")
        self.assertEqual(result["notices"][0]["hits"], 2)
        alone = slop_score.score_text("Fill in [gap] and [gap].", "test", rules)
        self.assertEqual(alone["score"], 0)
        self.assertIn("(not scored)", slop_score.format_report("x.md", alone, 12))


class IgnorePattern(unittest.TestCase):
    def test_a_hit_inside_an_ignore_match_does_not_count(self):
        rule = {"id": "T1", "regex": "\u2014", "ignore": "^Term[^\\n]*$"}
        rules = ruleset("words", rule)
        text = "Term \u2014 what it means\nIt works \u2014 mostly."
        hits = slop_score.find_hits(text, rule, "words")
        self.assertEqual([text.count("\n", 0, h.start()) for h in hits], [1])
        self.assertEqual(slop_score.score_text(text, "test", rules)["findings"][0]["hits"], 1)

    def test_a_bad_ignore_pattern_fails_when_the_rule_is_compiled(self):
        with self.assertRaises(Exception):
            slop_score.compile_rule({"id": "T1", "regex": "x", "ignore": "("})


if __name__ == "__main__":
    unittest.main()
