# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise explicit package links with disposable local Git snapshots."""
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from scorer import repo_graph as graph
from scorer import slop_score


class RepositoryGraph(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.app = self.root / "private app"
        self.sdk = self.root / "private sdk"
        self.repos = {"app": self.app, "sdk": self.sdk}

    def git(self, root, *args):
        env = dict(PATH=os.environ["PATH"], HOME=str(self.root), GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CONFIG_NOSYSTEM="1")
        with patch.dict(os.environ, env, clear=True):
            slop_score._git(["-c", "user.name=ci", "-c", "user.email=ci@example.invalid", *args], root)

    def checkout(self, root, files):
        root.mkdir()
        self.git(root, "init", "--template=", "--object-format=sha1", "-q")
        for path, body in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_bytes(body.encode() if isinstance(body, str) else body)
        self.git(root, "add", ".")
        self.git(root, "commit", "-qm", "fixture")

    def cli(self, *args, status=0):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(graph.main(args), status)
        self.assertNotIn("private", out.getvalue() + err.getvalue())
        if status == 2:
            self.assertEqual(out.getvalue(), "")
            self.assertIn("Check repository", err.getvalue())
            return
        self.assertFalse(err.getvalue())
        return json.loads(out.getvalue())

    def test_follow_a_price_change_across_repositories_and_reuse_json_offline(self):
        self.checkout(self.app, {"orders.py": "import os\nfrom pricing import amount\n",
                                 "views.py": "import orders\nimport orders",
                                 "private.txt": "private"})
        self.checkout(self.sdk, {"src/pricing.py": "from . import tax\nraise Exception('private')",
                                 "src/tax.py": "import pricing\n"})
        (self.app / "orders.py").write_text("import private\n")
        # No implicit resolution, even if an absolute import matches another repository.
        unlinked = graph.dependents(graph.build(self.repos), "sdk:src/pricing.py")
        self.assertEqual([row["node"] for row in unlinked], ["sdk:src/tax.py"])
        with patch("socket.socket", side_effect=AssertionError):
            data = self.cli("--repo", f"sdk={self.sdk}", "--repo", f"app={self.app}",
                            "--link", "app:pricing=sdk:src/pricing.py", "--dependents", "sdk:src/tax.py")
        self.assertEqual(data["status"], "complete")
        self.assertEqual(data["nodes"], ["app:orders.py", "app:views.py", "sdk:src/pricing.py", "sdk:src/tax.py"])
        self.assertEqual(len(data["edges"]), 5)
        self.assertNotEqual(data["commits"]["app"], data["commits"]["sdk"])
        self.assertEqual(data["dependents"], [
            dict(node="sdk:src/pricing.py", via="sdk:src/tax.py", distance=1, line=1),
            dict(node="app:orders.py", via="sdk:src/pricing.py", distance=2, line=2),
            dict(node="app:views.py", via="app:orders.py", distance=3, line=1)])
        with patch.object(graph, "_git", side_effect=AssertionError):
            self.assertEqual(graph.dependents(data, "app:views.py"), [])
            self.assertEqual(len(graph.dependents(data, "sdk:src/pricing.py")), 3)
            with self.assertRaises(ValueError):
                graph.dependents(data, "sdk:missing.py")

    def test_js_links_do_not_capture_relative_paths_or_other_consumers(self):
        self.checkout(self.app, {"cart.ts": "/* note */\r\nexport {cost} from '@shop/price';",
                                 "index.jsx": "import './cart';\nimport './summary';",
                                 "summary.ts": "import {cost} from '@shop/price';"})
        self.checkout(self.sdk, {"price.ts": "import '@shop/price';\nexport const cost = 1;"})
        data = graph.build(self.repos, ["app:@shop/price=sdk:price.ts"])
        self.assertEqual(data["gaps"], {})
        self.assertEqual(len(data["edges"]), 4)
        self.assertEqual(graph.dependents(data, "sdk:price.ts"), [
            dict(node="app:cart.ts", via="sdk:price.ts", distance=1, line=2),
            dict(node="app:summary.ts", via="sdk:price.ts", distance=1, line=1),
            dict(node="app:index.jsx", via="app:cart.ts", distance=2, line=1)])

    def test_explicit_links_for_packages_and_named_submodules(self):
        self.checkout(self.app, {"orders.py": "import pkg.child as sub\nfrom pkg import child as sub"})
        self.checkout(self.sdk, {"pkg/__init__.py": "", "pkg/child.py": "answer = 42"})
        links = ["app:pkg.child=sdk:pkg/child.py"]
        data = graph.build(self.repos, links)
        self.assertEqual(data["gaps"], {})
        self.assertEqual(data["edges"], [dict(source="app:orders.py", target="sdk:pkg/child.py", line=line)
                                         for line in (1, 2)])
        links.append("app:pkg=sdk:pkg/__init__.py")
        both = graph.build(self.repos, links)
        self.assertEqual(both["edges"], [
            dict(source="app:orders.py", target="sdk:pkg/__init__.py", line=2), *data["edges"]])
        (self.app / "pkg").mkdir()
        (self.app / "pkg/child.py").write_text("answer = 7")
        self.git(self.app, "add", ".")
        self.git(self.app, "commit", "-qm", "conflict")
        conflict = graph.build(self.repos, links)
        self.assertEqual(conflict["gaps"], {"app:orders.py": "unresolved import"})
        self.assertEqual(conflict["edges"], both["edges"][:1])

    def test_local_module_blocks_linked_descendants_at_root_and_under_src(self):
        self.checkout(self.app, {"pkg.py": "", "src/other/nested.py": "",
                                 "a.py": "from pkg.child import answer as n",
                                 "b.py": "import other.nested.child as sub"})
        self.checkout(self.sdk, {"pkg/child.py": "answer = 42"})
        data = graph.build(self.repos, ["app:pkg.child=sdk:pkg/child.py",
                                        "app:other.nested.child=sdk:pkg/child.py"])
        self.assertEqual(data["edges"], [])
        self.assertEqual(data["gaps"], {"app:a.py": "unresolved import", "app:b.py": "unresolved import"})

    def test_ambiguous_shadowed_invalid_and_cross_language_inputs_leave_gaps(self):
        self.checkout(self.app, {"orders.py": "from pricing import amount", "pricing.py": "",
                                 "bad.py": "def private(", "wrong.js": "import 'pricing';",
                                 "dynamic.ts": "const pending = import('private');",
                                 "binary.py": b"private\0", "outside.ts": "import '../price';"})
        self.checkout(self.sdk, {"price.py": "pass"})
        data = self.cli("--repo", f"app={self.app}", "--repo", f"sdk={self.sdk}",
                        "--link", "app:pricing=sdk:price.py", status=1)
        self.assertEqual(data["status"], "limited")
        self.assertEqual(data["edges"], [])
        self.assertEqual(len(data["gaps"]), 6)
        self.assertNotIn("dependents", data)

    def test_archived_chart_is_checked_but_never_an_importable_module(self):
        chart = "evals/results/run/model/dataviz/sales.baseline.3.py"
        self.checkout(self.app, {"orders.py": "import chart"})
        self.checkout(self.sdk, {"fees.py": "pass", chart: "```python\r\nimport fees\r\nraise Exception\r\n```"})
        data = graph.build(self.repos)
        self.assertEqual(data["status"], "complete")
        self.assertEqual(data["fenced_examples"], ["sdk:" + chart])
        self.assertEqual(data["nodes"], ["app:orders.py", "sdk:fees.py"])
        self.assertEqual(data["edges"], [])
        linked = graph.build(self.repos, ["app:chart=sdk:" + chart])
        self.assertEqual(linked["status"], "limited")
        self.assertEqual(linked["edges"], [])
        self.assertEqual(linked["gaps"], {"app:orders.py": "unresolved import"})
        with self.assertRaises(ValueError):
            graph.dependents(linked, "sdk:" + chart)

    def test_invalid_fences_and_project_code_remain_parse_errors(self):
        path = "evals/results/run/dataviz/plot.skill."
        block = "```python\npass\n```\n"
        files = {"module.py": block, path + "1.py": block.replace("pass", "def bad("),
                 path + "2.py": block + block, path + "3.py": block + "pass\n"}
        self.checkout(self.app, files)
        data = graph.build({"app": self.app})
        self.assertEqual(data["fenced_examples"], [])
        self.assertEqual(data["gaps"], {"app:" + name: "parse error" for name in files})

    def test_json_is_a_data_leaf_with_direct_and_transitive_consumers(self):
        body = "const options = require('../prices.json');\nrequire('../prices.json');"
        self.checkout(self.app, {"src/cart.cjs": body, "app.js": "require('./src/cart.cjs');",
                                 "prices.json": '{"value":"private","label":"require(unknown)"}',
                                 "other.json": "invalid and unrelated"})
        (self.app / "prices.json").write_text("uncommitted")
        with patch.object(graph, "_git", wraps=graph._git) as git:
            data = self.cli("--repo", f"app={self.app}", "--dependents", "app:prices.json")
            self.assertEqual(sum(call.args[1] == "blob" for call in git.call_args_list), 3)
        self.assertEqual(data["nodes"], ["app:app.js", "app:src/cart.cjs"])
        self.assertEqual(data["edges"], [dict(source="app:app.js", target="app:src/cart.cjs", line=1)])
        self.assertEqual(data["data_edges"], [dict(source="app:src/cart.cjs", target="app:prices.json", line=n)
                                              for n in (1, 2)])
        self.assertEqual(data["dependents"], [dict(node="app:src/cart.cjs", via="app:prices.json", distance=1, line=1),
                                              dict(node="app:app.js", via="app:src/cart.cjs", distance=2, line=1)])
        with self.assertRaises(ValueError):
            graph.dependents(data, "app:other.json")
        del data["data_edges"]
        self.assertEqual(graph.dependents(data, "app:src/cart.cjs")[0]["node"], "app:app.js")

    def test_json_must_be_an_exact_verified_relative_commonjs_target(self):
        files = {".json": "{}", "bad.json": "{", "duplicate.json": '{"a":1,"a":2}', "nan.json": "NaN",
                 "bad-utf8.json": b"\xff", "pointer.json": "version https://git-lfs.github.com/spec/v1\n",
                 "too-big.json": " " * graph.pr_tree.MAX_BLOB_BYTES + "0", "valid.json": "{}",
                 "missing.json.js": "", "directory.json/index.js": ""}
        calls = [f"require('./{name}.json');" for name in
                 ("bad", "duplicate", "nan", "bad-utf8", "pointer", "too-big", "missing", "directory", "link")]
        calls.extend(["require('./.json');", "require('../valid.json');", "require('./valid');", "require('./valid.json?x');",
                      "require('./' + name);", "require('./valid.json'); function require() {}",
                      "run(); require('./valid.json');", "import './valid.json';"])
        callers = {f"m{n}.js": call for n, call in enumerate(calls)}
        self.checkout(self.app, {**files, **callers})
        (self.app / "link.json").symlink_to("valid.json")
        self.git(self.app, "add", "link.json")
        self.git(self.app, "commit", "-qm", "link")
        data = self.cli("--repo", f"app={self.app}", status=1)
        self.assertEqual(data["edges"], [])
        self.assertEqual(data["data_edges"], [])
        self.assertEqual(data["gaps"], {"app:" + path: "unresolved import" for path in callers})

    def test_member_reads_follow_verified_data_and_reject_missing_files(self):
        self.checkout(self.app, {"src/cart.cjs": "const fee = require('../rates.json').fee;",
                                 "main.js": "const cart = require('./src/cart.cjs').default;",
                                 "rates.json": '{"fee":399}',
                                 "missing.cjs": "const fee = require('./other.json').fee;"})
        data = self.cli("--repo", f"app={self.app}", "--dependents", "app:rates.json", status=1)
        self.assertEqual(data["gaps"], {"app:missing.cjs": "unresolved import"})
        self.assertEqual(data["dependents"], [
            {"node": "app:src/cart.cjs", "via": "app:rates.json", "distance": 1, "line": 1},
            {"node": "app:main.js", "via": "app:src/cart.cjs", "distance": 2, "line": 1}])

    def test_read_json_only_after_budgeting_code_in_every_checkout(self):
        source = "require('./rate.json');"
        self.checkout(self.app, {"app.cjs": source, "rate.json": "0"})
        self.checkout(self.sdk, {"fee.js": "run();", "rate.json": "1"})
        with self.assertRaises(ValueError):
            graph.build(self.repos, ["app:rate=sdk:rate.json"])
        for key, limit in (("MAX_BYTES", len(source) + 6), ("MAX_NODES", 2), ("MAX_IMPORTS", 0)):
            with self.subTest(key=key), patch.object(graph, key, limit):
                data = graph.build(self.repos)
                self.assertEqual(data["data_edges"], [])
                self.assertEqual(list(data["gaps"]), ["app:app.cjs"])
        with patch.object(graph, "MAX_BYTES", len(source) + 7):
            data = graph.build(self.repos)
            self.assertEqual(data["data_edges"], [dict(source="app:app.cjs", target="app:rate.json", line=1)])
            self.assertEqual(data["gaps"], {})

    def test_reference_byte_and_inventory_limits(self):
        self.checkout(self.app, {"a.py": "import b", "b.py": "import c", "c.py": "pass"})
        repos = {"app": self.app}
        with patch.object(graph, "MAX_IMPORTS", 1):
            data = graph.build(repos)
            self.assertEqual(data["gaps"], {"app:b.py": "reference limit"})
            self.assertEqual(len(data["edges"]), 1)
        with patch.object(graph, "MAX_BYTES", 8):
            data = graph.build(repos)
            self.assertEqual(sorted(data["gaps"]), ["app:b.py", "app:c.py"])
            self.assertEqual(len(data["edges"]), 1)
        with patch.object(graph, "MAX_NODES", 2), self.assertRaises(ValueError):
            graph.build(repos)
        with patch.object(graph, "MAX_LINKS", 0), self.assertRaises(ValueError):
            graph.build(repos, ["app:x=sdk:b.py"])
        with self.assertRaises(ValueError):
            graph.build({})

    def test_links_and_lfs_pointers_are_never_followed(self):
        self.checkout(self.app, {"consumer.py": "import external",
                                 "blob.py": "version https://git-lfs.github.com/spec/v1\n"})
        (self.app / "external.py").symlink_to(self.root / "private.py")
        self.git(self.app, "add", "external.py")
        self.git(self.app, "commit", "-qm", "link")
        data = self.cli("--repo", f"app={self.app}", status=1)
        self.assertEqual(data["nodes"], ["app:blob.py", "app:consumer.py"])
        self.assertEqual(data["edges"], [])
        self.assertEqual(data["gaps"], {"app:consumer.py": "unresolved import",
                                        "app:external.py": "link or size limit",
                                        "app:blob.py": "unreadable blob"})

    def test_require_exact_roots_valid_names_unique_links_and_present_targets(self):
        self.checkout(self.app, {"src/a.py": "pass"})
        self.checkout(self.sdk, {"b.py": "pass"})
        repos = ["--repo", f"app={self.app}", "--repo", f"sdk={self.sdk}"]
        link = "app:pricing=sdk:b.py"
        for bad in (f"app={self.sdk}", f"bad:name={self.sdk}", f"other={self.app}",
                    f"sub={self.app / 'src'}", "other=", "private", f"empty={self.root}"):
            with self.subTest(bad=bad):
                self.cli(*repos, "--repo", bad, status=2)
        for bad in ("other:price=sdk:b.py", "app:price=app:src/a.py", "app:price=sdk:missing.py",
                    "app:../price=sdk:b.py", "app:./b=sdk:b.py", "private", link):
            with self.subTest(bad=bad):
                self.cli(*repos, "--link", link, "--link", bad, status=2)
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_CONFIG_COUNT", "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
            with patch.dict(os.environ, {key: str(self.sdk)}), patch("subprocess.Popen", side_effect=AssertionError):
                self.cli(*repos, status=2)
        with patch("subprocess.Popen", side_effect=AssertionError):
            for operation in ("tree", "blob", "checkout"):
                with self.assertRaises(ValueError):
                    graph._git(self.app, operation, "--help")

    def test_identical_blobs_are_read_once_and_verified(self):
        self.checkout(self.app, {"a.py": "pass", "b.py": "pass"})
        _, entries = graph._snapshot(self.app)
        with patch.object(slop_score, "_git", wraps=slop_score._git) as git:
            self.assertEqual(list(graph._sources(self.app, entries)),
                             [("a.py", "pass"), ("b.py", "pass")])
            self.assertEqual(git.call_count, 1)
            args, cwd = git.call_args.args
            self.assertEqual(cwd, Path.cwd())
            self.assertEqual(args[-5:], ["-C", str(self.app), "cat-file", "blob", entries["a.py"]["sha"]])
            for flag in ("--no-lazy-fetch", "--no-replace-objects", "--no-optional-locks",
                         "core.fsmonitor=false", "protocol.allow=never"):
                self.assertIn(flag, args)
        with patch.object(graph, "_git", return_value="nope"):
            self.assertEqual(list(graph._sources(self.app, entries)), [("a.py", None), ("b.py", None)])
        entries["a.py"]["size"] = graph.pr_tree.MAX_BLOB_BYTES + 1
        with patch.object(graph, "_git", side_effect=AssertionError), self.assertRaises(ValueError):
            list(graph._sources(self.app, entries))
