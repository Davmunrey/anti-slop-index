# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the exact source or patch a user can preview before an optional model review."""
import hashlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scorer import ai_inputs, review_diff, verify_compare


class Inputs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        self.path = Path("src/app.py")
        self.path.parent.mkdir()
        self.path.write_bytes("print('café')\r\n".encode())

    def test_explicit_files_only_preserve_source_and_order(self):
        Path("other.ts").write_bytes(b"const total = 0;")
        Path("ignored.py").write_bytes(b"never preview this")
        self.assertEqual(ai_inputs.collect(["./other.ts", str(self.path)]), [
            {"file": "other.ts", "source": "const total = 0;"},
            {"file": "src/app.py", "source": "print('café')\r\n"},
        ])

    def test_no_hidden_credential_absolute_or_ambiguous_names(self):
        for name in ("/project/x.py", "../x.py", "a/.hidden/x.py", ".env.ts", "id_rsa.py", "credentials.ts",
                     "a/service_account.py", "config.json", "app.py:other.py", "a\\b.py", "a/../x.py",
                     "x\n.py", "a" * 520 + ".py", "src//app.py", "", "a.py/"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "source paths"):
                ai_inputs.collect([name])
        with self.assertRaisesRegex(ValueError, "Cannot read"):
            ai_inputs.collect(["missing.py"])
        for paths in ([], ["./x.py", "x.py"], [f"{i}.py" for i in range(9)]):
            with self.assertRaisesRegex(ValueError, "distinct"):
                ai_inputs.collect(paths)
        for args in (("base", None), (None, "head")):
            with self.assertRaisesRegex(ValueError, "both"):
                ai_inputs.collect(["src/app.py"], *args)

    def test_only_regular_files_without_links(self):
        Path("directory.py").mkdir()
        Path("alias").symlink_to(self.path.parent)
        Path("file.py").symlink_to(self.path)
        os.link(self.path, "copy.py")
        for path in ("directory.py", "alias/app.py", "file.py", "copy.py"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "without links"):
                ai_inputs.collect([path])

    def test_metadata_race_and_invalid_bytes(self):
        with patch.object(ai_inputs.web, "existing_file", return_value=io.BytesIO(b"short")), \
                self.assertRaisesRegex(ValueError, "changed"):
            ai_inputs.collect([str(self.path)])
        for data in (b"", b"\x80", b"\0", b"\x1b[2J", b"version https://git-lfs.github.com/spec/v1\n"):
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                ai_inputs.collect([str(self.path)])

    def test_block_sensitive_content_without_disclosing_it(self):
        value = "".join(k + str(i) for i, k in enumerate("AbCdEfGh"))
        for text in ("password = 'small'", "Bearer " + value, "-----BEGIN " + "PRIVATE KEY-----",
                     "const data = 'gh" + "p_" + (value * 3)[:36] + "'"):
            self.path.write_text(text)
            with self.assertRaisesRegex(ValueError, "Possible credential") as caught:
                ai_inputs.collect([str(self.path)])
            self.assertNotIn(text, str(caught.exception))

    def test_exact_utf8_size_and_combined_limit(self):
        exact = "ñ" * (ai_inputs.MAX_BYTES // 2)
        Path("a.py").write_bytes(exact.encode())
        self.assertEqual(ai_inputs.collect(["a.py"])[0]["source"], exact)
        with self.assertRaisesRegex(ValueError, "32 KiB"):
            ai_inputs.collect(["a.py", str(self.path)])
        self.path.write_bytes(b"a" * (ai_inputs.MAX_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "32 KiB"):
            ai_inputs.collect([str(self.path)])


class Commits(unittest.TestCase):
    def setUp(self):
        self.trees = {"base": {}, "head": {}}
        self.blobs = {}

        def git(command, kind, oid):
            self.assertEqual((command, kind), ("cat-file", "blob"))
            return self.blobs[oid].decode("utf-8", "surrogateescape")

        for name, effect in (("_commit", lambda ref: ref), ("_tree", self.trees.get), ("_git", git)):
            replacement = patch.object(verify_compare, name, side_effect=effect)
            self.addCleanup(replacement.stop)
            mock = replacement.start()
            if name == "_git":
                self.get = mock

    def put(self, ref, name, data, mode="100644"):
        oid = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
        self.blobs[oid] = data
        self.trees[ref][name] = {"sha": oid, "size": len(data), "mode": mode}

    def test_complete_comparison_or_explicit_subset(self):
        for ref in self.trees:
            self.put(ref, "same.py", b"unrelated")
            self.put(ref, "updated.ts", (ref + "\n").encode())
        self.put("base", "old.py", b"print(0)\n")
        self.put("head", "new.py", b"print(1)\n")
        rows = ai_inputs.collect([], "base", "head")
        self.assertEqual([r["file"] for r in rows], ["new.py", "old.py", "updated.ts"])
        self.assertIn("--- /dev/null\n+++ b/new.py\n@@ -0,0 +1 @@", rows[0]["patch"])
        self.assertIn("+++ /dev/null\n@@ -1 +0,0 @@", rows[1]["patch"])
        self.assertEqual(rows[2]["patch"], "--- a/updated.ts\n+++ b/updated.ts\n@@ -1 +1 @@\n-base\n+head\n")
        self.assertEqual(self.get.call_count, 4)
        self.get.reset_mock()
        self.assertEqual(ai_inputs.collect(["updated.ts"], "base", "head"), rows[2:])
        self.assertEqual(self.get.call_count, 2)
        for name in ("same.py", "missing.py"):
            with self.assertRaisesRegex(ValueError, "must differ"):
                ai_inputs.collect([name], "base", "head")

    def test_reject_oversized_or_empty_selections_before_any_blob_read(self):
        for i in range(ai_inputs.MAX_FILES + 1):
            self.put("head", f"{i}.py", b"one")
        for end in ("base", "head"):
            with self.assertRaisesRegex(ValueError, "distinct"):
                ai_inputs.collect([], "base", end)
        self.get.assert_not_called()
        self.assertEqual(ai_inputs.collect(["1.py"], "base", "head")[0]["file"], "1.py")

    def test_bad_blob_or_unsupported_change_fails_the_whole_review(self):
        self.put("head", "a.ts", b"export const value = 1")
        for mode, data, path in (("120000", b"a.ts", "link.ts"), ("160000", b"ref", "vendor.py"),
                                 ("100644", b"v" * (review_diff.MAX_BLOB + 1), "x.py"),
                                 ("100644", b"\xff", "bad.py"), ("100644", b"", "empty.py"),
                                 ("100644", b"hello", ".hidden.py")):
            self.put("head", path, data, mode)
            with self.assertRaises(ValueError):
                ai_inputs.collect([], "base", "head")
            del self.trees["head"][path]

    def test_omitted_lines_and_removed_secrets_also_block(self):
        good = b"x = 1\n" * 10
        self.put("base", "x.py", b"secret = 'omitted'\n" + good + b"y = 1\n")
        self.put("head", "x.py", b"secret = 'omitted'\n" + good + b"y = 2\n")
        for mode in ("modified", "deleted"):
            if mode == "deleted":
                del self.trees["head"]["x.py"]
            with self.assertRaisesRegex(ValueError, "credential") as caught:
                ai_inputs.collect([], "base", "head")
            self.assertNotIn("omitted", str(caught.exception))

    def test_git_errors_are_sanitized(self):
        with patch.object(verify_compare, "_commit", side_effect=OSError("internal path")), \
                self.assertRaisesRegex(ValueError, "Cannot read") as caught:
            ai_inputs.collect([], "base", "head")
        self.assertNotIn("internal", str(caught.exception))
