# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise tree and blob reads without repository access."""
import base64
import hashlib
from http.client import HTTPException
import unittest
from unittest.mock import Mock, call, patch

from scorer import pr_tree as tree

HEAD = "a" * 40
HELLO = "ce013625030ba8dba906f756967f9e9ca394464a"
ENTRY = dict(path="pkg/util.py", sha=HELLO, size=6, type="blob", mode="100644")
QUERY = {"pkg/util.py": (HELLO, 6)}


def oid(data):
    return hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def blob(data=b"hello\n"):
    return dict(content=base64.encodebytes(data).decode("ascii"), encoding="base64", sha=oid(data), size=len(data))


class RepositoryTree(unittest.TestCase):
    def test_reads_by_commit_and_skips_trees_links_and_submodules(self):
        items = [dict(path="pkg", sha=HEAD, type="tree", mode="040000"), ENTRY,
                 dict(ENTRY, path="tool", mode="100755"), dict(ENTRY, path="link", mode="120000"),
                 dict(path="vendor", sha=HEAD, type="commit", mode="160000")]
        get = Mock(return_value=dict(tree=items, sha="c" * 40, truncated=False, url="unused"))
        self.assertEqual(tree.read_tree(get, HEAD), dict(QUERY, tool=(HELLO, 6)))
        get.assert_called_once_with("git/trees/" + HEAD + "?recursive=1")

    def test_only_immutable_ids_can_reach_the_transport(self):
        get = Mock()
        for bad in (None, "main", HEAD + "\n", HEAD[:-1], "../" + HEAD, HEAD.upper()):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tree.read_tree(get, bad)
        get.assert_not_called()

    def test_incomplete_or_inconsistent_trees_do_not_return_partial_inventories(self):
        bad_entries = [None, {}, dict(ENTRY, mode="040000"), dict(ENTRY, type="commit"), dict(ENTRY, sha=None),
                       dict(ENTRY, size=-1), dict(ENTRY, size=True), dict(ENTRY, size=None)]
        for name in (None, "", "/abs", "C:/file.py", "x\\y", "x/.", "../x", "x//y", "x/../y", "x\0y"):
            bad_entries.append(dict(ENTRY, path=name))
        payloads = [None, [], {}, dict(tree=[], truncated=0), dict(tree=[ENTRY], truncated=True),
                    dict(tree=[], truncated=False, sha="bad"), dict(tree=None, truncated=False),
                    dict(tree=[ENTRY, dict(ENTRY, mode="120000")], truncated=False),
                    dict(tree=[None] * 100001, truncated=False)]
        payloads += [dict(tree=[entry], truncated=False) for entry in bad_entries]
        for i, data in enumerate(payloads):
            with self.subTest(case=i), self.assertRaises(ValueError):
                tree.read_tree(Mock(return_value=data), HEAD)

    def test_batched_reads_deduplicate_and_fill_only_omissions_from_rest(self):
        data = {f"{i}.py": str(i).encode() for i in range(21)}
        data.update(empty=b"", copy=b"0", exact=b"x" * tree.MAX_BLOB_BYTES, utf8="é\r\n".encode())
        entries = {path: (oid(value), len(value)) for path, value in data.items()}
        lookup = {oid(value): value for value in data.values()}
        get = Mock(return_value=blob(b"1"))
        bulk = Mock(side_effect=lambda keys: {key: lookup[key] for key in keys if key != oid(b"1")})
        self.assertEqual(tree.read_blobs(get, bulk, entries), data)
        self.assertEqual([len(c.args[0]) for c in bulk.call_args_list], [20, 4])
        get.assert_called_once_with("git/blobs/" + oid(b"1"))

    def test_untrusted_or_excessive_selections_make_no_requests(self):
        get, bulk = Mock(), Mock()
        invalid = [("../x", (HELLO, 6)), ("x", None), ("x", (HELLO,)), ("x", ("../blob", 6)),
                   ("x", (HELLO, True)), ("x", (HELLO, -1)), ("x", (HELLO, tree.MAX_BLOB_BYTES + 1))]
        for name, pair in invalid:
            self.assertEqual(tree.read_blobs(get, bulk, {name: pair}), {})
        with self.assertRaises(ValueError):
            tree.read_blobs(get, bulk, {str(i): (HELLO, 6) for i in range(101)})
        get.assert_not_called()
        bulk.assert_not_called()

    def test_rejects_mismatched_metadata_invalid_bytes_and_wrong_git_identity(self):
        bad = [None, {}, dict(blob(), sha=HEAD), dict(blob(), size=5), dict(blob(), size=True),
               dict(blob(), truncated=True), dict(blob(), encoding="utf-8"), dict(blob(), content=4),
               dict(blob(), content="a" * (2 * tree.MAX_BLOB_BYTES + 1)), dict(blob(), content=""),
               dict(blob(), content="abc!xyza"), dict(blob(b"jello\n"), sha=HELLO)]
        for item in bad:
            self.assertEqual(tree.read_blobs(Mock(return_value=item), None, QUERY), {})
        for data in (b"\xff", b"x\0y", b"version https://git-lfs.github.com/spec/v1\n"):
            self.assertEqual(tree.read_blobs(Mock(return_value=blob(data)), None, {"x": (oid(data), len(data))}), {})

    def test_failed_or_wrong_batch_falls_back_and_other_blobs_survive_rest_failures(self):
        for result in (TimeoutError(), ValueError(), None, {HELLO: b"jello\n"}):
            self.assertEqual(tree.read_blobs(Mock(return_value=blob()), Mock(side_effect=[result]), QUERY),
                             {"pkg/util.py": b"hello\n"})
        entries = dict(QUERY, other=(HEAD, 1))
        get = Mock(side_effect=[HTTPException(), OSError()])
        self.assertEqual(tree.read_blobs(get, None, entries), {})
        self.assertEqual(get.call_args_list, [call(f"git/blobs/{sha}") for sha in (HELLO, HEAD)])

    @patch("scorer.pr_tree.time.monotonic")
    def test_deadline_prevents_new_reads_and_preserves_returned_results(self, now):
        get = Mock()
        bulk = Mock(return_value={HELLO: b"hello\n"})
        now.return_value = 10
        self.assertEqual(tree.read_blobs(get, bulk, QUERY, deadline=10), {})
        bulk.assert_not_called()
        now.side_effect = [9, 10]
        self.assertEqual(tree.read_blobs(get, bulk, dict(QUERY, other=(HEAD, 1)), deadline=10),
                         {"pkg/util.py": b"hello\n"})
        get.assert_not_called()
