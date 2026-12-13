# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check offset calculation advice without running the submitted source."""
import base64
import json
import os
import unittest
from unittest.mock import patch

from scorer import pr_comment, pr_scan, verify


# At 04:30 UTC on March 29, 30 and 31 of 2025 the island stays at -240.
# With Node 24 and a Europe/Berlin host the middle result is -180.
ISLAND = """export function atIsland(ms) {
  const instant = new Date(ms);
  const label = instant.toLocaleString('en-US', {timeZone: 'America/Barbados'});
  const lag = (instant - new Date(label)) / 60000;
  return -instant.getTimezoneOffset() - lag;
}"""


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class ZoneOffsets(unittest.TestCase):
    def notes(self, code, suffix="js"):
        with patch.object(verify, "check_js", return_value=[]):
            report = verify.review_bytes("offset." + suffix, code.encode())
        self.assertIn("JS flow", report["checks"][0])
        self.assertEqual(report["findings"], [])
        return [r for r in report.get("advice", []) if r["rule"] == "JS-DATE001"]

    def test_reparse_location_and_controls(self):
        advice = self.notes(ISLAND)
        self.assertEqual(len(advice), 1)
        item, = advice
        self.assertEqual((item["line"], item["column"]), (4, 26))
        self.assertIn("host", item["problem"])
        self.assertIn("daylight saving", item["fix"])
        self.assertNotIn("Barbados", json.dumps(item))
        for end in ("return label;", "return offsetAt(ms);"):
            self.assertFalse(self.notes(ISLAND.split("  const lag")[0] + end + "}"))

    def test_rounding_in_consecutive_statements(self):
        src = """function local(zone) {
  const stamp = this.toDate()
  const shown = stamp.toLocaleString("en", {timeZone: zone})
  const minutes = Math.round((stamp - new Date(shown)) / 60000)
  const result = -Math.round(stamp.getTimezoneOffset() / 30) * 30 - minutes
  return result
}"""
        for ext in ("js", "ts", "tsx"):
            self.assertEqual([x["line"] for x in self.notes(src, ext)], [4])
            self.assertFalse(self.notes(src.replace("this.toDate()", "custom()"), ext))

    def test_skip_other_values_scopes_and_mutations(self):
        for old, new in (
                ("instant.toLocaleString('en-US', {timeZone: 'America/Barbados'})", "instant.toISOString()"),
                ("toLocaleString(", "toLocaleString?.("), ("timeZone:", "timeZoneName:"), ("timeZone:", "...options, timeZone:"),
                ("instant.toLocaleString", "other.toLocaleString"),
                ("new Date(label)", "new Date(iso)"), ("new Date(label)", "new Date(label, 1)"),
                ("instant -", "other -"), ("instant -", "instant +"),
                ("const label", "let label"), ("const lag", "instant.setTime(1); const lag"),
                ("const lag", "if (ok) return; const lag"), ("60000", "scale"),
                ("(instant - new Date(label))", "adapt(instant - new Date(label))"),
                ("instant.getTimezoneOffset", "other.getTimezoneOffset"),
                (" - lag;", " - other;"), ("return -", "return () => -"),
                ("(ms) {", "(ms, Date) {"), ("(ms) {", "(ms, {Math}) {"),
                ("const instant", "const instant2"), ("const lag", "const lag2")):
            with self.subTest(change=new):
                self.assertFalse(self.notes(ISLAND.replace(old, new)))

    def test_static_text_and_boundaries(self):
        for src in ("/* " + ISLAND + " */", "const source = " + json.dumps(ISLAND),
                    "function f() { return new Date(value) }",
                    ISLAND.replace("const lag", "/*" + " " * 5000 + "*/ const lag"),
                    ISLAND.replace("  return -instant.getTimezoneOffset() - lag;", ""),
                    ISLAND.replace("const lag", "const {lag}")):
            self.assertFalse(self.notes(src))

    def test_skip_missing_evidence(self):
        for src in (
                ISLAND.replace("const lag", "const lag /*" + " " * 4200 + "*/"),
                ISLAND.replace(" / 60000", " / 60000" * 11),
                ISLAND.replace("instant.toLocaleString(", "instant.toLocaleString.bind(instant)("),
                ISLAND.replace("const label = ", ""),
                ISLAND.replace("const instant", r"const \u0069nstant"),
                ISLAND.replace("instant.toLocaleString", "instant?.toLocaleString"),
                ISLAND.replace("new Date(label)", "new Date"),
                ISLAND.replace("60000", "0"),
                ISLAND.replace("  return -", "  return -Math.round() -"),
                "globalThis.Date = Clock;\n" + ISLAND,
                ISLAND.replace("const lag", "let marker; const lag")):
            self.assertFalse(self.notes(src))

    def test_only_the_reparse_is_marked_on_a_pr(self):
        data = ISLAND.encode()
        change = {"filename": "time.js", "sha": "a" * 40, "status": "modified",
                  "additions": 1, "deletions": 1}
        event = {"state": "open", "head": {"sha": "b" * 40}, "changed_files": 1}

        def get(path):
            if path.startswith("git/blobs/"):
                return {"encoding": "base64", "size": len(data), "content": base64.b64encode(data).decode()}
            return [change] if "files?" in path else event

        with patch.object(verify, "check_js", return_value=[]):
            for line, scope in ((4, "changed"), (5, "context")):
                new = ISLAND.splitlines()[line - 1]
                change["patch"] = f"@@ -{line} +{line} @@\n-old\n+{new}"
                report = pr_scan.scan(get, 5)
                file, = report["files"]
                self.assertEqual(file["findings"], [])
                advice, = file["advice"]
                self.assertEqual((advice["line"], advice["scope"]), (4, scope))
                self.assertIn("JS-DATE001", pr_comment.render(report, 5))
