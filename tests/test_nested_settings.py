# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review a change from merging two nested objects to assigning one of them."""
from difflib import unified_diff
import unittest

from scorer import change_explain, console_reports, pr_bot, pr_comment, pr_scan


MERGE = "prefs[k] = { ...prefs[k], ...patch[k] }"
COPY = "prefs[k] = patch[k]"
GUARDED = """if (isRecord(prefs[k]) && isRecord(patch[k])) {
  prefs[k] = {
    ...prefs[k],
    ...patch[k],
  }
} else {
  prefs[k] = patch[k]
}"""


def edited(old, new, path="settings.js", **options):
    rows = list(unified_diff(old.splitlines(), new.splitlines(), lineterm=""))[2:]
    entry = dict(filename=path, status="modified", patch="\n".join(rows),
                 additions=sum(row.startswith("+") for row in rows),
                 deletions=sum(row.startswith("-") for row in rows))
    return pr_scan._describe({**entry, **options})


class NestedSettings(unittest.TestCase):
    def test_removed_merge_asks_about_the_contract_without_blocking(self):
        for old, new, path in (
                (MERGE, COPY, "settings.js"),
                (GUARDED, COPY, "config.ts"),
                ("store.theme={...store.theme,...input.theme};", "store.theme = input.theme;", "editor.tsx")):
            with self.subTest(path=path):
                change = edited(old, new, path)
                self.assertIn("nested object", change["summary"])
                self.assertIn("Ask whether a partial update", change["check"])
                self.assertIn("omitted", change_explain.why(change))
                self.assertEqual(change["line"], 1)
                imported = console_reports._change(path, change, False)
                self.assertEqual(imported["check"], change["check"])
                item = dict(file=path, tool="oxlint", status="passed", findings=[], change=change)
                report = dict(files=[item], sha="b" * 40, unscanned=0, removed=0)
                self.assertFalse(pr_comment.needs_review(report))
                for output in (pr_comment.render(report, 12, "example/shop"), "\n".join(pr_bot._summary_rows(report))):
                    self.assertIn(change["check"], output)
                    self.assertIn(change_explain.why(change), output)
                    self.assertNotIn("prefs", output)

    def test_replacements_lists_scalars_and_preserved_merges_are_not_evidence(self):
        for old, new in (("", COPY), ("prefs[k] = defaults[k]", COPY),
                         ("prefs[k] = [...prefs[k], ...patch[k]]", COPY),
                         ("prefs[k] = 0", "prefs[k] = 2"), (COPY, GUARDED), (MERGE, GUARDED),
                         (MERGE, "prefs[k] = other[k]"), (MERGE, "prefs[i] = patch[i]"),
                         (MERGE, "prefs[k] = patch[i]"), (MERGE, "prefs[k] = prefs[k]"),
                         (MERGE, "prefs[k] = patch[k] || {}"), (MERGE, COPY + "\n" + MERGE + ";"),
                         (MERGE + "\nnotify()", COPY), ("reset()\n" + MERGE, COPY),
                         (GUARDED.replace(COPY, "prefs[k] = defaults[k]"), COPY),
                         ("// " + MERGE, COPY), ("/*\n" + MERGE + "\n*/", COPY),
                         ("prefs[k] = { ...patch[k], ...prefs[k] }", COPY),
                         ("prefs[k] = { ...defaults[k], ...patch[k] }", COPY)):
            with self.subTest(old=old, new=new):
                self.assertNotIn("partial update", edited(old, new)["check"])
        for path in ("settings.py", "settings.test.js", "settings.css", "README.md"):
            self.assertNotIn("partial update", edited(MERGE, COPY, path)["check"])

    def test_only_link_complete_adjacent_edits_in_the_same_hunk(self):
        rows = f"-{MERGE}\n+{COPY}"
        for patch in (rows, "@@ -8,2 +8 @@\n" + rows, f"@@ -8,2 +8,2 @@\n-{MERGE}\n context\n+{COPY}",
                      f"@@ -8 +7,0 @@\n-{MERGE}\n@@ -12,0 +12 @@\n+{COPY}"):
            change = change_explain.explain("config.js", "modified", patch)
            self.assertNotIn("partial update", change["check"])
        for options in (dict(truncated=True), dict(additions=2), dict(deletions=2)):
            self.assertNotIn("partial update", edited(MERGE, COPY, **options)["check"])
        patch = "@@ -1 +1 @@\n-// old\n+// new\n@@ -7,2 +7,2 @@\n context\n" + rows
        change = change_explain.explain("config.js", "modified", patch)
        self.assertIn("partial update", change["check"])
        self.assertEqual(change["line"], 8)
        self.assertNotIn("partial update", change["sections"][0]["check"])
        self.assertEqual(change["sections"][1]["line"], 8)
