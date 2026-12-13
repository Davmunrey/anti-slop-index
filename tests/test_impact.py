# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Import reachability across verified local Git snapshots."""
import hashlib
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from scorer import impact, pr_context, verify, verify_compare, web

BASE, HEAD, OTHER = ("1" * 40, "2" * 40, "3" * 40)


class Impact(unittest.TestCase):
    def setUp(self):
        self.blobs = {}
        self.reads = []
        self.trees = {BASE: {}, HEAD: {}, OTHER: {}}
        for target in (
                patch.object(verify_compare, "_commit", side_effect=lambda oid: oid),
                patch.object(verify_compare, "_tree", side_effect=self.trees.__getitem__),
                patch.object(verify_compare, "_git", side_effect=self.read),
                patch.object(verify, "check_python", return_value=[]),
                patch.object(verify, "check_js", return_value=[])):
            target.start()
            self.addCleanup(target.stop)

    def put(self, name, text, commits=(BASE, HEAD, OTHER), mode="100644"):
        data = text.encode("utf-8", "surrogateescape")
        oid = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
        self.blobs[oid] = text
        for commit in commits:
            self.trees[commit][name] = dict(path=name, type="blob", mode=mode, size=len(data), sha=oid)
        return oid

    def read(self, command, kind, oid):
        self.assertEqual((command, kind), ("cat-file", "blob"))
        self.reads.append(oid)
        return self.blobs[oid]

    def cli(self, *args, plain=False, expected=0):
        argv = ["compare", "--base", BASE, "--head", HEAD, "--impact", *args]
        with redirect_stdout(io.StringIO()) as output:
            result = web.code_main(argv if plain else argv + ["--json"])
        text = output.getvalue()
        self.assertEqual(result, expected, text)
        self.assertNotIn("private_name", text)
        return text if plain else json.loads(text)

    def test_python_package_aliases_relative_imports_and_a_cycle(self):
        self.put("src/shop/fee.py", "def fee(): return 10", (HEAD,))
        self.put("src/shop/__init__.py", "")
        self.put("src/shop/cart.py", "from . import fee as private_name\nfrom . import api")
        self.put("src/shop/api.py", "from shop.cart import run")
        self.put("test_api.py", "import os\nfrom shop import api")
        self.put("src/shop/tasks/main.py", "from ..api import run")
        clean = verify_compare.compare(BASE, HEAD)
        result = self.cli()
        graph = result.pop("impact")
        self.assertEqual(result, clean)
        self.assertEqual((graph["scanned"], graph["eligible"], graph["unresolved"]), (5, 5, 0))
        self.assertFalse(graph["limited"])
        a = [{"file": "src/shop/fee.py"}, {"file": "src/shop/cart.py", "line": 1}]
        b = a + [{"file": "src/shop/api.py", "line": 1}]
        self.assertEqual(graph["traces"], [a, b, b + [{"file": "src/shop/tasks/main.py", "line": 1}],
                                           b + [{"file": "test_api.py", "line": 2}]])
        self.assertIn('"src/shop/cart.py":1', self.cli(plain=True))

    def test_python_search_path_from_a_known_directory_alias(self):
        prelude = "import sys\nfrom pathlib import Path\nHERE = Path(__file__).resolve().parent\n"
        self.put("lib/fee.py", "def total(): return 10", (HEAD,))
        for name, anchor in (("alias", "HERE.parents[2]"), ("direct", "Path(__file__).resolve().parents[3]"),
                             ("chain", "HERE.parent.parent.parent")):
            self.put(f"evals/results/{name}/check.py", prelude + f"ROOT = {anchor}\n"
                     "sys.path.insert(0, str(ROOT / 'lib'))\nfrom fee import total\n")
        graph = self.cli()["impact"]
        self.assertEqual(graph["unresolved"], 0)
        self.assertFalse(graph["limited"])
        self.assertEqual(graph["traces"], [
            [dict(file="lib/fee.py"), dict(file=f"evals/results/{name}/check.py", line=6)]
            for name in ("alias", "chain", "direct")])

    def test_python_alias_parents_stay_within_known_roots(self):
        path = "evals/results/task/check.py"
        prefix = "import sys\nfrom pathlib import Path\nHERE = Path(__file__).resolve().parent\n"

        def inspect(anchor, inventory, setup=""):
            text = prefix + setup + f"sys.path.insert(0, str({anchor} / 'lib'))\nimport fee\n"
            return [(line, item) for line, item in impact._python(path, text, inventory) if item != ""]

        files = {"lib/fee.py"}
        self.assertEqual(inspect("HERE.parents[2]", files), [(5, "lib/fee.py")])
        self.assertEqual(inspect("HERE.parents[2]", files | {"fee.py"}), [(5, None)])
        for anchor in ("HERE.parents[level]", "HERE.parents[-1]", "HERE.parents[True]", "HERE.parents[3]",
                       "HERE.parents[2].parent", "HERE.parent.parent.parent.parent", "unknown.parent"):
            with self.subTest(anchor=anchor):
                self.assertEqual(inspect(anchor, files), [(4, None)])
        self.assertEqual(inspect("HERE.parents[2]", files, "HERE = elsewhere()\n"), [(5, None)])
        self.assertEqual(inspect("ROOT.parent", files, "ROOT = HERE.parents[2]\n"), [(5, None)])

    def test_typescript_index_reexports_multiline_and_side_effect_imports(self):
        self.put("store/price.ts", "export const price = 3", (HEAD,))
        self.put("store/index.ts", "'use client';\r\n/* note */ export {price} from './price.js';")
        self.put("app.tsx", "// note\u2028import type {\n price as private_name\n} from './store';")
        self.put("start.js", "import 'external';\nimport './app.tsx'")
        self.put("views/main.jsx", "import * as p from '../store/';")
        graph = self.cli()["impact"]
        self.assertFalse(graph["limited"])
        first = [dict(file="store/price.ts"), dict(file="store/index.ts", line=2)]
        app = first + [dict(file="app.tsx", line=2)]
        self.assertEqual(graph["traces"], [first, app, first + [dict(file="views/main.jsx", line=1)],
                                           app + [dict(file="start.js", line=2)]])

    def test_shortest_path_deterministic_ties_and_no_duplicates(self):
        for name in ("b.js", "a.js"):
            self.put(name, "export const n = 1", (HEAD,))
        self.put("mid.js", "import n from './b';\nimport './a';\nimport './a';")
        self.put("entry.js", "import './mid';\nimport './b';")
        graph = self.cli()["impact"]
        self.assertEqual(graph["roots"], ["a.js", "b.js"])
        self.assertEqual(graph["traces"], [
            [dict(file="a.js"), dict(file="mid.js", line=2)],
            [dict(file="b.js"), dict(file="entry.js", line=2)]])

    def test_ambiguity_dynamic_imports_and_strings_are_never_edges(self):
        self.put("a.js", "export const n = 1", (HEAD,))
        self.put("a/index.ts", "")
        self.put("ambiguous.js", "import './a';")
        self.put("late.js", "const x = 1;\nimport './a.js';")
        self.put("fake.ts", "/* import './a.js'; */\nconst x = `\nimport './a.js';\n`;")
        self.put("outside.js", "import '../a.js';\nimport './a?bad';")
        self.put("dynamic.js", "import('./a.js')")
        self.put("private.py", "pass", (HEAD,))
        self.put("src/private.py", "pass")
        self.put("x.py", "import private\n__import__('private')\nfrom .. import private")
        graph = self.cli()["impact"]
        self.assertEqual(graph["traces"], [])
        self.assertTrue(graph["limited"])
        self.assertGreaterEqual(graph["unresolved"], 8)
        self.assertIn("Partial import graph", self.cli(plain=True))

    def test_deleted_module_is_a_root_but_links_are_never_read(self):
        self.put("old.js", "export const old = 1", (BASE,))
        self.put("consumer\nfile.js", "import './old.js';")
        link = self.put("symlink.js", "private_name", mode="120000")
        result = self.cli()
        self.assertEqual(result["removed"], 1)
        self.assertEqual(result["impact"]["traces"], [
            [dict(file="old.js"), dict(file="consumer\nfile.js", line=1)]])
        self.assertNotIn(link, self.reads)
        self.assertIn('consumer\\nfile.js', self.cli(plain=True))

    def test_corrupt_missing_and_oversized_data_leave_coverage_gaps(self):
        self.put("a.js", "export const n = 1", (HEAD,))
        self.put("p.py", "def f(x): return x", (HEAD,))
        self.put("invalid.py", "def private_name(")
        self.put("bad.js", "import './a.js';\udcff")
        self.put("ptr.js", "version https://git-lfs.github.com/spec/v1\n")
        digest = self.put("tampered.js", "import './a.js';")
        self.blobs[digest] = "private_name"
        huge = self.put("oversize.js", "x" * (128 * 1024 + 1))
        graph = self.cli()["impact"]
        self.assertTrue(graph["limited"])
        self.assertEqual((graph["eligible"], graph["scanned"], graph["traces"]), (5, 0, []))
        self.assertNotIn(huge, self.reads)

    def test_count_bytes_and_reference_limits_do_not_change_primary_checks(self):
        code = "export const n = 1"
        self.put("a.js", code, (HEAD,))
        self.put("b.js", "import './a.js';\nimport './a.js';")
        self.put("c.js", "import './a.js';")
        for module, attribute, limit, scanned in (
                (pr_context, "MAX_NEIGHBORS", 1, 1),
                (pr_context, "NEIGHBOR_BYTES", 1, 0),
                (impact, "MAX_REFERENCES", 1, 0),
                (verify_compare, "MAX_BYTES", len(code), 0)):
            with self.subTest(attribute=attribute), patch.object(module, attribute, limit):
                report = self.cli()
                self.assertEqual(report["status"], "passed")
                graph = report["impact"]
                self.assertEqual((graph["limited"], graph["scanned"]), (True, scanned))
                self.assertEqual(len(graph["traces"]), scanned)

    def test_omissions_count_reachable_files_at_both_display_limits(self):
        self.put("root.mjs", "export const n = 1", (HEAD,))
        before = "root"
        for name in "abcdef":
            self.put(name + ".mjs", f"import './{before}.mjs';")
            before = name
        graph = self.cli()["impact"]
        self.assertEqual((len(graph["traces"]), graph["omitted"], graph["limited"]), (4, 2, True))
        with patch.object(impact, "MAX_TRACES", 1):
            self.assertEqual(self.cli()["impact"]["omitted"], 5)

    def test_pair_pages_use_only_unchanged_files_and_no_work_for_empty_side(self):
        self.put("a.js", "export const n = 1", (HEAD,))
        self.put("b.js", "import './a.js';", (HEAD,))
        oid = self.put("use.js", "import './b.js';")
        self.assertNotIn("impact", verify_compare.compare(BASE, HEAD))
        self.assertNotIn(oid, self.reads)
        with patch.object(verify_compare, "MAX_FILES", 1):
            report = self.cli("--page", "1", "--against", OTHER, expected=2)
            self.assertEqual(report["left"]["impact"]["eligible"], 1)
            self.assertEqual(report["left"]["impact"]["traces"], [])
            self.assertTrue(report["left"]["impact"]["limited"])
            self.assertEqual(report["right"]["impact"]["eligible"], 0)
            report = self.cli("--page", "2", "--against", OTHER, expected=2)
            self.assertEqual(report["left"]["impact"]["traces"],
                             [[dict(file="b.js"), dict(file="use.js", line=1)]])

    def test_commonjs_prefix_links_direct_and_destructured_imports(self):
        self.put("src/rate.js", "throw Error('must not run');", (HEAD,))
        self.put("src/cart.cjs", "#!/usr/bin/env node\n'use strict';\nconst fs = require('node:fs');\n"
                                 "const {\n price: fee, total,\n} = require('./rate');\nif(require.main === module) run();")
        self.put("main.js", "// entry\nrequire('./src/cart.cjs')\n")
        graph = self.cli()["impact"]
        first = [dict(file="src/rate.js"), dict(file="src/cart.cjs", line=4)]
        self.assertEqual(graph["traces"], [first, first + [dict(file="main.js", line=2)]])
        self.assertFalse(graph["limited"])
        linked = ("sdk", "cost.cjs")
        self.assertEqual(list(impact._javascript("a.cjs", "const price = require('@shop/cost')", {},
                                                 links={"@shop/cost": linked})), [(1, linked)])

    def test_commonjs_unsupported_or_shadowed_loader_is_uncertain(self):
        for body in [
            "require(name);", "require('./' + name);", "const {x = 0} = require('./x.js');",
            "const require = loader; require('./x.js');", "const {x: require} = require('./x.js');",
            "require('./x.js'); function require() {}", "require('./x.js'); const require = loader;",
            r"require('./x.js'); function requ\u0069re() {}", "module.require('./x.js');",
            "const fake = `require('./x.js')`;", "require('/x.js');", "require('./missing.js');",
            "require('./other');", "require('./x');",
        ]:
            with self.subTest(body=body):
                refs = list(impact._javascript("a.cjs", body, {"x.js", "x.ts", "other.cjs"}))
                self.assertEqual([target for _, target in refs], [None])
        self.assertEqual(list(impact._javascript("a.mjs", "require('./x.js');", {"x.js"})), [(1, None)])
        late = "require('./x.js');\nimport(name);"
        self.assertEqual(list(impact._javascript("a.cjs", late, {"x.js"})), [(1, "x.js"), (2, None)])
        with patch.object(impact, "MAX_REFERENCES", 1):
            self.assertEqual(list(impact._javascript("a.cjs", "require('./x.js');" * 2, {"x.js"})), [(1, None)])

    def test_literal_commonjs_member_reads_preserve_line_and_target(self):
        source = "const fee = require('./rate').fee;\nconst quote = require('pricing').default;"
        link = ("sdk", "cost.cjs")
        self.assertEqual(list(impact._javascript("app.cjs", source, {"rate.js"}, links={"pricing": link})),
                         [(1, "rate.js"), (2, link)])
        self.put("rate.js", "exports.fee = 10;", (HEAD,))
        self.put("cart.js", "const fee = require('./rate') . fee;")
        graph = self.cli()["impact"]
        self.assertEqual(graph["traces"], [[{"file": "rate.js"}, {"file": "cart.js", "line": 1}]])
        self.assertFalse(graph["limited"])
        for suffix in ("[key];", "?.fee;", ".fee();", ".fee.tax;", ".require;", r".f\u0065e;",
                       ".createRequire;", ".fee; function require() {}", ".fee; require(other);"):
            with self.subTest(suffix=suffix):
                body = "const fee = require('./rate')" + suffix
                self.assertEqual(list(impact._javascript("app.js", body, {"rate.js"})), [(1, None)])

    def test_member_reads_must_end_before_another_expression(self):
        body = "const fee = require('./rate').fee"
        for suffix in ("", " \n", ";", "\n ;", ";\nrun();"):
            with self.subTest(suffix=suffix):
                refs = impact._javascript("app.cjs", body + suffix, {"rate.js"})
                self.assertEqual(list(refs), [(1, "rate.js")])
        for suffix in ("\n();", " /*a*/ ();", "\n.tax;", "\n[x];", " // note\n?.();", "\n`tag`;"):
            with self.subTest(suffix=suffix):
                self.assertEqual(list(impact._javascript("app.cjs", body + suffix, {"rate.js"})), [(1, None)])

    def test_node_loader_factories_leave_a_gap(self):
        for package in ("node:module", "module"):
            with self.subTest(package=package):
                member = f"const m = require('{package}').Module; m.createRequire(__filename)('./missed.js');"
                self.assertEqual(list(impact._javascript("app.cjs", member, {})), [(1, None)])
                nested = ("const fee = require('./rate');\nfunction run() { "
                          f"const {{createRequire}} = require('{package}'); "
                          "return createRequire(__filename)('./missed.js'); }")
                self.assertEqual(list(impact._javascript("app.cjs", nested, {"rate.js"})), [(2, None)])

    def test_tail_checks_are_conservative_without_a_parser(self):
        body = "const label = 'Partial import graph';"
        with patch.dict(os.environ, ANTI_SLOP_AST=""):
            self.assertEqual(list(impact._javascript("a.js", body, {})), [(1, None)])
        with patch.dict(os.environ, ANTI_SLOP_AST="1"), patch.dict(sys.modules, ast_grep_py=None):
            self.assertEqual(list(impact._javascript("a.js", body, {})), [(1, None)])
            lazy = "require('./rate.js'); function run() { return require('external'); }"
            self.assertEqual(list(impact._javascript("a.cjs", lazy, {"rate.js"})), [(1, None)])

    def test_unresolved_loaders_remain_visible_after_the_prefix(self):
        for body in [
            "import(name);", "import './x.js';", "export{fee} from './x.js';",
            "export /* label */ {fee} from './x.js';", "require /* note */ (name);",
            "module.require(name);", "module['require'](name);", "const load = require;",
            "module[('require')](name);", "const obj = {['require']: load};",
            r"requ\u0069re(name);", r"\u{72}equire('./x.js');",
            "const s = `input ${import(name)}`;", "const s = `input ${require(name)}`;",
            "const re = /'import'/;", "const text = 'import'; function (",
        ]:
            with self.subTest(body=body):
                source = "const n = 1; // label\n" + body
                self.assertEqual(list(impact._javascript("a.js", source, {"x.js"})), [(1, None)])
        for space in ("", " /* comment */ "):
            source = "let x = 1; export type" + space + "{T} from './x';"
            self.assertEqual(list(impact._javascript("a.ts", source, {"x.ts"})), [(1, None)])


if os.environ.get("ANTI_SLOP_AST") == "1":
    class ParsedImportContext(unittest.TestCase):
        def test_late_external_loads_do_not_hide_a_local_edge(self):
            prefix = "const fee = require('./rate.js');\n"
            paths = {"rate.js"}
            body = prefix + "async function run() { const {chromium} = require('playwright-core'); }"
            self.assertEqual(list(impact._javascript("app.cjs", body, paths)), [(1, "rate.js")])
            for package in ("node:util", "playwright-core", "@shop/price", "external/subpath"):
                with self.subTest(package=package):
                    body = prefix + f"function run() {{ return require('{package}'); }}"
                    self.assertEqual(list(impact._javascript("app.cjs", body, paths)), [(1, "rate.js")])
                    links = {package: ("sdk", "cost.cjs")}
                    self.assertEqual(list(impact._javascript("app.cjs", body, paths, links=links)), [(2, None)])
            for code in ("require('./rate.js')", "require(name)", "require('ext' + suffix)",
                         "require('ext', options)", r"require('e\u0078t')", "module.require('ext')",
                         "function run(require) { return require('ext'); }", "require('ext'); const require = loader;",
                         r"require('ext'); function requ\u0069re() {}", "require('ext'); require(name)",
                         "with (scope) { require('ext'); }", "require('node:module').createRequire(file)('./rate')",
                         "require('ext'); function ("):
                with self.subTest(code=code):
                    source = prefix + "run(); " + code
                    self.assertEqual(list(impact._javascript("app.js", source, paths)), [(2, None)])
            with patch.object(impact, "MAX_TAIL_MATCHES", 1):
                body = prefix + "run(); require('a'); require('b');"
                self.assertEqual(list(impact._javascript("app.js", body, paths)), [(2, None)])

        def test_ignore_only_confirmed_non_imports(self):
            for path, body in [
                ("a.js", "const label = '🚲 Partial import graph'; // require(module)"),
                ("a.ts", "const fee: number = 5; export {fee as price};"),
                ("a.tsx", "const view = <span title='import' />; export {view};"),
                ("a.cjs", "const labels = {import: 'Import', require: 'Read'};"),
                ("a.js", "run(); /* import './x.js'; */"),
            ]:
                with self.subTest(path=path, body=body):
                    self.assertEqual(list(impact._javascript(path, body, {"x.js"})), [])

        def test_preserve_edges_before_text_and_ambiguity_after_it(self):
            prefix = "/* 🚲 */\nconst {fee} = require('./x.js');\n"
            data = r"const label = 'Cafe\u0301 import'; // require(name)" + "\n"
            paths = {"x.js"}
            self.assertEqual(list(impact._javascript("a.js", prefix + data, paths)), [(2, "x.js")])
            late = prefix + data + "import(another);"
            self.assertEqual(list(impact._javascript("a.js", late, paths)), [(2, "x.js"), (3, None)])
            for code in ("require('./x.js');", "module['require'](name);", r"function requ\u0069re() {}"):
                with self.subTest(code=code):
                    self.assertEqual(list(impact._javascript("a.cjs", prefix + data + code, paths)), [(3, None)])

        def test_many_candidate_tokens_keep_the_original_warning(self):
            with patch.object(impact, "MAX_TAIL_MATCHES", 1):
                source = "let labels = ['import', 'import'];"
                self.assertEqual(list(impact._javascript("a.js", source, {})), [(1, None)])

        def test_loader_budget_preserves_previous_string_checks(self):
            count = impact.MAX_TAIL_MATCHES
            prefix = "require('./rate.js');\n" * count
            text = prefix + "const doc = 'require';\n"
            refs = impact._javascript("app.cjs", text, {"rate.js"})
            self.assertEqual(list(refs), [(line, "rate.js") for line in range(1, count + 1)])
            unsafe = text + "require(other);"
            self.assertEqual(list(impact._javascript("app.cjs", unsafe, {"rate.js"})), [(count + 1, None)])
