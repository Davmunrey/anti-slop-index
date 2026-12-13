# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the offline adapter with local data and no benchmark calls."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import reviewbench


class Adapter(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.pr = dict(repo="https://github.com/example/sample", pr_number=12, base="a" * 40, head="b" * 40)

    def test_report_and_clean_rerun(self):
        metadata = self.root / "pr.json"
        metadata.write_text(json.dumps({**self.pr, "body": "unused"}), encoding="utf-8")
        paths = self.root / "paths"
        paths.write_bytes(b"sub/a b.md\0")
        (self.root / "sub").mkdir()
        path = self.root / "sub/a b.md"
        for link, count in (("[private-label]()", 1), ("[private-label](doc.md)", 0)):
            path.write_text("# Title\n" + link + "\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as summary:
                reviewbench.main(["--repo", str(self.root), "--pr", str(metadata), "--paths", str(paths)])
            self.assertIn("Files 1, basic text 1", summary.getvalue())
            self.assertNotIn("private-label", output.getvalue() + summary.getvalue())
            report = json.loads(output.getvalue())
            self.assertEqual(report["pr"], self.pr)
            self.assertGreaterEqual(report["usage"]["time_in_ms"], 0)
            self.assertEqual(len(report["findings"]), count)
            if count:
                issue = report["findings"][0]
                self.assertEqual(issue["producer"], report["agent"])
                self.assertEqual(issue["file"], "sub/a b.md")
                self.assertEqual((issue["start_line"], issue["end_line"]), (2, 2))
                self.assertIn("empty-link", issue["message"])

    def test_checkout_is_data(self):
        # A file named after a standard module must never become an import.
        path = self.root / "decimal.py"
        path.write_text('raise RuntimeError("Do not import")\n', encoding="utf-8")
        paths = reviewbench.snapshot_paths(self.root, b"decimal.py\0")
        with patch.object(reviewbench.verify, "check_python", return_value=[]), redirect_stderr(io.StringIO()):
            result = reviewbench.export(self.root, self.pr, paths)
        self.assertEqual(result["findings"], [])

    def test_reject_bad_snapshots(self):
        (self.root / "only.md").touch()
        (self.root / "link").symlink_to(self.root, target_is_directory=True)
        for data in (b"", b"\0", b"only.md", b".git/config\0", b"only.md\0only.md\0", b"/only.md\0",
                     b"../only.md\0", b"link/only.md\0", b"..\\only.md\0", b"absent\0"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                reviewbench.snapshot_paths(self.root, data)

    def test_reject_bad_metadata(self):
        for key, value in (("pr_number", True), ("base", "main"), ("repo", "other")):
            with self.assertRaises(ValueError):
                reviewbench.metadata(json.dumps({**self.pr, key: value}))

    def test_incomplete_is_never_an_empty_review(self):
        (self.root / "pr").write_text(json.dumps(self.pr), encoding="utf-8")
        (self.root / "paths").write_bytes(b"binary\0")
        (self.root / "binary").write_bytes(b"\0\xff")
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as exc:
            reviewbench.main(["--repo", str(self.root), "--pr", str(self.root / "pr"),
                              "--paths", str(self.root / "paths")])
        self.assertEqual(exc.exception.code, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("partial or binary 1", err.getvalue())
        self.assertIn("incomplete 1", err.getvalue())


if __name__ == "__main__":
    unittest.main()
