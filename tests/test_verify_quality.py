# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Lexical findings should have narrow scope and never echo private source."""
import json
import unittest

from scorer.verify_quality import inspect_quality


class Quality(unittest.TestCase):
    def clean(self, suffix, source):
        label, findings, advice = inspect_quality("src/file." + suffix, source)
        self.assertTrue(label.endswith(" lexical checks"))
        self.assertEqual((findings, advice), ([], []))

    def issue(self, suffix, source, rule, line=1, column=None):
        label, findings, advice = inspect_quality("src/file." + suffix, source)
        self.assertTrue(label.endswith(" lexical checks"))
        items, empty = (findings, advice) if rule == "QUALITY001" else (advice, findings)
        self.assertEqual(empty, [])
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(set(item), {"name", "problem", "fix", "line", "column", "rule", "reference"})
        self.assertEqual((item["rule"], item["line"]), (rule, line))
        self.assertGreater(item["column"], 0)
        if column is not None:
            self.assertEqual(item["column"], column)
        self.assertIsNone(item["reference"])
        self.assertNotIn("privateValue", json.dumps(item))

    def test_scope_and_extension_aliases(self):
        for name in ("README", "ref.md", "f.py", "a.ts", "src/main.go.txt"):
            self.assertIsNone(inspect_quality(name, "if (x = y) {}"))
        for suffix, name in (("CC", "C++"), ("csx", "C#"), ("kts", "Kotlin"), ("rake", "Ruby"),
                             ("phtml", "PHP"), ("sc", "Scala"), ("bash", "Shell"), ("h", "C")):
            self.assertEqual(inspect_quality("file." + suffix, ""), (name + " lexical checks", [], []))

    def test_duplicate_integer_cases_require_the_same_switch(self):
        self.issue("go", "switch privateValue {\r\ncase 7: f()\r\n  case 7: g()\r\n}", "QUALITY001", 3, 3)
        self.issue("java", "switch (x) { case -2 -> a();\r case -2 -> b(); }", "QUALITY001", 2, 2)
        for source in (
            "switch (x) { case 1: a(); } switch (y) { case 1: b(); }",
            "switch (x) { case 1: switch (y) { case 1: b(); } }",
            "switch (x) { case 1: a(); /* case 1: b(); */ }",
            'switch (x) { case 1: println("case 1:"); }',
            "case 1: case 1: }",
            "switch (x) { case 1: a(); case 11: b(); }",
        ):
            for suffix in ("java", "go"):
                self.clean(suffix, source)
        self.clean("java", r"switch (x) { case 1: a(); \u002f\u002f case 1: b();" + "\n}")
        self.clean("go", "switch x { case 1: fmt.Print(`case 1:`) }")
        self.clean("go", "switch f(x) { case 1: a()\ncase 1: b() }")

    def test_nested_blocks_and_resource_bounds(self):
        self.issue("scala", "if (ok) {\n" * 6 + "run()\n" + "}" * 6, "QUALITY002", 6, 1)
        self.issue("kt", "while (ok) { for (x in xs) {" * 3 + "f()" + "}}" * 3, "QUALITY002")
        self.clean("swift", "if ok {" * 5 + "}" * 5 + "if ready { f() }")
        self.clean("java", "{" * 129 + "}" * 129)
        self.clean("go", "switch x {" + "".join(f"case {i}:\n" for i in range(4097)) + "}")
        self.clean("go", "if " + " " * 200000 + "condition {}")

    def test_empty_handlers_and_documented_intent(self):
        for suffix, text in (
            ("go", "if err != nil {}"), ("go", "if err := write(); err != nil {\n}"),
            ("rs", "if let Err(_) = commit() { }"), ("rs", "if let Err(e) = f() {}"),
            ("rb", "rescue IOError\nend"), ("rb", "  rescue\nend"),
            ("java", "catch (IOException privateValue) {\n}"), ("cs", "catch {}"),
            ("swift", "catch {}"), ("kt", "catch (e: Exception) {}"),
            ("dart", "catch (e, stack) {}"), ("php", "catch (Exception $e) {}"),
            ("cpp", "catch (...) {}"),
        ):
            with self.subTest(suffix=suffix, text=text):
                self.issue(suffix, text, "QUALITY003")
        for suffix, text in (
            ("go", "if err != nil { return err }"), ("rs", "if let Err(e) = f() { log(e); }"),
            ("rb", "rescue\n  # file is optional\nend"), ("java", "catch (Exception e) { /* optional */ }"),
            ("cs", "catch { throw; }"), ("swift", "catch { print(error) }"),
            ("kt", "catch (e: Exception) {\n// best effort\n}"), ("dart", "catch (e) { rethrow; }"),
            ("php", "catch (Exception $e) { throw $e; }"), ("cpp", "catch (...) { throw; }"),
        ):
            self.clean(suffix, text)

    def test_condition_assignments_skip_comparisons_and_calls(self):
        self.issue("c", "if (a = privateValue) {}", "QUALITY004", 1, 7)
        self.issue("php", "if ($ok = 1) {}", "QUALITY004")
        self.issue("rb", "if (ok = true)\nrun\nend", "QUALITY004")
        self.issue("cs", "if (ok = true) {}", "QUALITY004")
        for suffix in ("c", "cpp", "cs", "php", "java", "rb"):
            for expr in ("a == b", "a != b", "(a = b)", "a = read()", "a = flags.ok"):
                self.clean(suffix, "if (" + expr + ") {}")

    def test_identical_simple_returns(self):
        self.issue("swift", "if ok { return 7 } else {\n  return 7\n}", "QUALITY005", 2, 3)
        self.issue("php", "if ($ok) { return $privateValue; } else { return $privateValue; }", "QUALITY005")
        self.issue("scala", "if (ok) { return -1 } else { return -1 }", "QUALITY005")
        self.clean("java", "if (ok) { return 7; } else { return 70; }")
        self.clean("swift", "if ok { return f() } else { return f() }")
        self.clean("kt", "if (ok) { return 1 } else { return 2 }")
        self.clean("scala", "if (ok) { return a } else { return b }")

    def test_sql_null_only_in_predicates(self):
        self.issue("sql", "WHERE deleted_at = NULL", "QUALITY006", 1, 18)
        for keyword in ("and", "OR", "Having", "ON", "WHEN"):
            for operator in ("<>", "!=", "="):
                self.issue("sql", keyword + " (t.privateValue " + operator + " null)", "QUALITY006")
        for statement in (
            "UPDATE t SET deleted_at = NULL", "WHERE x IS NULL", "WHERE x IS NOT NULL",
            "WHERE x = NULLABLE", "WHERE " + " " * 200000 + "x > 0",
            "SELECT 'WHERE x = NULL'; -- WHERE x = NULL",
            "SELECT $quote$WHERE x = NULL$quote$, $$AND id != NULL$$",
        ):
            self.clean("sql", statement)

    def test_shell_length_test(self):
        self.issue("sh", "if [ -n $privateValue ]; then run; fi", "QUALITY007", 1, 9)
        for start in ("", "elif ", "run && ", "run || ", "while ", "until "):
            self.issue("bash", start + "[ -n ${name} ]", "QUALITY007")
        self.issue("sh", "[ -n $1 ]", "QUALITY007")
        for expr in ('[ -n "$x" ]', "[[ -n $x ]]", "echo if [ -n $x ]", "echo '[ -n $x ]'", "# [ -n $x ]"):
            self.clean("sh", expr)

    def test_comments_strings_and_unterminated_regions_do_not_report(self):
        for suffix, text in (
            ("c", "#define TEST if (a=b)\n/* if (a=b) */"),
            ("cpp", 'R"tag(a " if (a=b))tag"'), ("cpp", 'R"(if (a=b)'),
            ("java", r'"a \" if (x=2)"'), ("java", '"if (x=2)'),
            ("java", '"""\ncatch {}\n"""'), ("dart", "'''catch {}'''"),
            ("rs", 'r##" " if let Err(e) = f() {} "##'),
            ("rs", "/* outer /* nested */ if let Err(e) = f() {} */"),
            ("kt", "/* outer /* nested */ catch (e: Exception) {} */"),
            ("c", "/* /* if (x=2) */"), ("cs", "/* catch {}"),
            ("rb", "=begin\nrescue\nend\n=end"), ("rb", "doc = <<~TEXT\nrescue\nend\nTEXT"),
            ("php", "$s = <<<'DOC'\ncatch {}\nDOC;"),
            ("sh", "cat <<'EOF'\n[ -n $x ]\nEOF"), ("sh", "cat <<EOF\n[ -n $x ]"),
            ("sh", "'[ -n $x ]'"), ("go", "`if err != nil {}"),
        ):
            with self.subTest(suffix=suffix, text=text):
                self.clean(suffix, text)
        self.issue("rs", "fn save<'a>(s: &'a str) { if let Err(e) = f(s) {} }", "QUALITY003")
        self.issue("sh", "cat <<EOF\n[ -n $x ]\nEOF\n[ -n $y ]", "QUALITY007", 4)
        self.issue("rb", "items << item\nrescue\nend", "QUALITY003", 2)
        self.issue("php", "$a = $b << $c;\ncatch (Exception $e) {}", "QUALITY003", 2)

    def test_first_occurrence_per_rule_keeps_source_order(self):
        source = "if (a=b) {}\ncatch (Exception e) {}\nif (x=y) {}\ncatch (Exception f) {}"
        _, findings, advice = inspect_quality("file.java", source)
        self.assertEqual(findings, [])
        self.assertEqual([(i["rule"], i["line"]) for i in advice], [("QUALITY004", 1), ("QUALITY003", 2)])
