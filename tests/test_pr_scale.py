# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""A finding on the last API page must survive both display limits."""
import hashlib
import unittest
from unittest.mock import Mock, patch

from scorer import pr_batch, pr_bot, pr_comment, pr_scan


class LargeReview(unittest.TestCase):
    def test_conflict_on_the_last_of_three_thousand_paths_blocks_review(self):
        files, objects = [], {}
        for i in range(3000):
            text = f"Record {i}\n" if i < 2999 else "<<<<<<< local\n"
            data = text.encode("utf-8")
            sha = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
            files.append(dict(filename=f"docs/{i}.md", status="added", sha=sha))
            objects[sha] = dict(oid=sha, isBinary=False, isTruncated=False, byteSize=len(data), text=text)
        info = dict(head=dict(sha="a" * 40), changed_files=len(files), state="open")
        pages = [files[i:i + 100] for i in range(0, len(files), 100)]
        get = Mock(side_effect=[info, *pages, info])

        def bulk(keys):
            return {key: pr_batch._verified(objects[key], key) for key in keys}

        with patch.object(pr_batch, "read_texts", side_effect=bulk) as read:
            report = pr_scan.scan(get, 1, read_many=read)
        self.assertEqual((read.call_count, get.call_count), (150, 32))
        self.assertEqual((len(report["files"]), report["unscanned"]), (3000, 0))
        self.assertTrue(pr_bot.needs_review(report))
        comment = pr_comment.render(report, 1)
        self.assertIn("3000 files checked · 1 finding", comment)
        self.assertIn("docs/2999.md:1:1", comment)
        self.assertIn("merge-conflict", comment)
        self.assertIn("Automated check blocked", comment)
