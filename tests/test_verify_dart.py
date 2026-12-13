# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Evidence and controls for a nullable call followed by a Dart fallback."""
import base64
import json
import os
import unittest
from unittest.mock import patch

from scorer import pr_comment, pr_scan, verify
from scorer.verify_calls import MAX_MODULE

SOURCE = """Future<String> agenda() async {
  final Event? item = await store!.lookup();
  final int? slot = item?.hour;
  // A missing event also lacks a time.
  if (slot == null || item!.cancelled) {
    return show(label: item!.title ?? 'privateLabel');
  }
  return 'Ready';
}"""

DIRECT = """String status() {
  final Result? response = fetch();
  if (response == null) {
    return response!.message ?? 'Unavailable';
  }
  return 'OK';
}"""


def review(code):
    return verify.review_bytes("schedule.dart", code.encode())


class BasicDart(unittest.TestCase):
    def test_parser_missing_or_disabled_preserves_lexical_checks(self):
        for enabled in ("0", "1"):
            with patch.dict(os.environ, ANTI_SLOP_AST=enabled), patch.dict("sys.modules", ast_grep_py=None):
                report = review(SOURCE + "\nvoid log() { try { run(); } catch (e) {} }")
                self.assertEqual(report["level"], "text")
                self.assertNotIn("checks", report)
                self.assertEqual([i["rule"] for i in report["advice"]], ["QUALITY003"])


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class DartFlow(unittest.TestCase):
    def test_nullable_receiver_and_field(self):
        nested = SOURCE.replace("return show(", "out.send(Label(").replace("'privateLabel');", "'privateLabel'));")
        for src, line, name in ((SOURCE, 6, "item"), (DIRECT, 4, "response"), (nested, 6, "item"),
                                (DIRECT + "\nResult? fetch() => null;", 4, "response")):
            with self.subTest(src=src):
                report = review(src.replace("\n", "\r\n"))
                self.assertEqual((report["status"], report["findings"], report["level"]), ("passed", [], "text"))
                self.assertIn("Tree-sitter Dart null fallback", report["checks"])
                issue, = report["advice"]
                self.assertEqual((issue["rule"], issue["line"]), ("DART001", line))
                self.assertEqual(issue["column"], src.splitlines()[line - 1].index(name + "!.") + 1)
                self.assertIn("fallback", issue["problem"])
                self.assertIn("null", issue["fix"])
                self.assertNotIn("privateLabel", json.dumps(report))

    def test_awaited_nullable_result(self):
        fetch = "Future<Row?> fetch() async => null;\n"
        use = ("Future<String> render() async {\n"
               "  final Row? word = await fetch();\n"
               "  if (word == null) { return word!.label ?? 'empty'; }\n"
               "  return 'ok';\n}")
        model = "class Row { String? label; }\n"
        for code in (fetch + use, "class Report { " + fetch + use + " }"):
            note, = review(model + code)["advice"]
            self.assertEqual((note["rule"], note["line"]), ("DART001", 5))
            self.assertNotIn("advice", review(model + code.replace("word!", "word?")))
        for code in (
                "Future<Row> fetch() async => Row();\n" + use,
                "Future<List<String?>> fetch() async => [];\n"
                + use.replace("Row?", "List<String?>?").replace("word!.label", "word!.first"),
                "extension Info on Future<Row?> { String? get label => null; }\n" + fetch
                + use.replace("await fetch()", "fetch()").replace("Row?", "Future<Row?>?"),
                use.replace("final Row?", fetch + "final Row?"),
                fetch + use.replace("render()", "render(Future<Row> Function() fetch)"),
                fetch + use.replace("final Row?", "final fetch = () async => Row(); final Row?"),
                "class Remote { Future<Row> fetch() async => Row(); }\n" + fetch
                + use.replace("render()", "render(Remote other)").replace("await fetch()", "await other.fetch()"),
                fetch + "class Other { Future<Row> fetch() async => Row(); }\n" + use,
                "class Report { " + fetch + " }\n" + use,
                "class Future<T> {}\n" + fetch + use,
                "typedef Future<T> = List<T>;\n" + fetch + use,
        ):
            with self.subTest(code=code):
                report = review(model + code)
                self.assertIn("Tree-sitter Dart null fallback", report["checks"])
                self.assertNotIn("advice", report)

    def test_guarded_and_unrelated_reads(self):
        for before, after in (
            ("item!.title", "item?.title"), ("item!.title", "other!.title"),
            ("item!.title", "item.title"), ("item!.title", "item!.label.text"),
            ("item!.title", "item == null ? 'Missing' : item!.title"),
            ("item!.title", "(() => item!.title)()"), ("item!.title", "'item!.title'"),
            ("item!.title", "item?.title /* item!.title ?? fallback */"),
            ("slot == null || item!.cancelled", "slot != null"),
            ("slot == null || item!.cancelled", "slot == null && item != null"),
            ("slot == null || item!.cancelled", "item?.hour == null"),
            ("slot == null || item!.cancelled", "slot == null case false"),
            ("slot == null || item!.cancelled", "closed"), ("slot == null || item!.cancelled", "slot == 0"),
            ("item?.hour", "other?.hour"), ("item?.hour", "list.first?.hour"),
            ("item?.hour", "item?.hour ?? 9"), ("item?.hour", "item?.hour.toInt()"),
            ("final Event?", "Event?"), ("final int?", "final int"), ("final int?", "int?"),
            ("await store!.lookup()", "Event()"), ("await store!.lookup()", "current"),
            ("await store!.lookup()", "await value"), ("await store!.lookup()", "await store?.lookup()"),
            ("return show", "if (item == null) return 'Empty'; return show"),
            ("return show", "return ui?.show"), ("return show", "return ui?.page.show"),
            ("return show(", "return show(visible, "), ("return show(", "return show(() => "),
            ("if (slot", "if (item == null) return 'Empty'; if (slot"),
            ("if (slot", "log(); if (slot"),
        ):
            with self.subTest(after=after):
                self.assertNotIn("advice", review(SOURCE.replace(before, after)))

    def test_scopes_and_limits(self):
        for src in (
            DIRECT + "\nResult fetch() => Result();",
            DIRECT.replace("fetch()", "make() ?? Result()"),
            DIRECT.replace("response!.message", "another!.result!.message"),
            DIRECT.replace("response!.message ?? 'Unavailable'", "wrap(x(y(response!.message ?? 'N/A')))"),
            DIRECT.replace("response!.message ?? 'Unavailable'", "wrap((response) => response!.message ?? 'N/A')"),
            DIRECT.replace("response == null) {", "response == null) { return 'N/A'; } else {"),
            DIRECT.replace("return response!", "throw response!"),
            DIRECT.replace("return response!", "return matched || response!"),
            DIRECT.replace("response == null", "response != null"),
            DIRECT.replace("if (response", "if (response != null) return 'ok'; if (response"),
            "/*" + DIRECT + "*/", "const sample = r'''" + DIRECT + "''';",
            DIRECT + "\nvoid broken() { ?; }", DIRECT + " " * MAX_MODULE,
        ):
            with self.subTest(src=src[:80]):
                self.assertNotIn("advice", review(src))

    def test_changed_line_visible_in_pr_and_fixed_control(self):
        code = ("\n".join(DIRECT.replace("status", "note" + str(i)) for i in range(11)) + "\n").encode()
        target = 10 * len(DIRECT.splitlines()) + 4
        event = {"state": "open", "head": {"sha": "b" * 40}, "changed_files": 1}
        change = {"filename": "schedule.dart", "status": "modified", "sha": "a" * 40,
                  "additions": 1, "deletions": 1, "patch": f"@@ -{target} +{target} @@\n-old\n+new"}

        def get(path):
            if path.startswith("git/blobs/"):
                return {"encoding": "base64", "size": len(code), "content": base64.b64encode(code).decode()}
            return [change] if "files?" in path else event

        report = pr_scan.scan(get, 5)
        file, = report["files"]
        self.assertTrue(file["calls_limited"])
        self.assertEqual(len(file["advice"]), 10)
        self.assertEqual((file["advice"][0]["line"], file["advice"][0]["scope"]), (target, "changed"))
        comment = pr_comment.render(report, 5)
        self.assertIn("DART001", comment)
        self.assertIn("Basic text checks", comment)
        self.assertIn("null-aware property access", comment)
        code = code.replace(b"response!.message", b"response?.message")
        self.assertNotIn("DART001", pr_comment.render(pr_scan.scan(get, 5), 5))
