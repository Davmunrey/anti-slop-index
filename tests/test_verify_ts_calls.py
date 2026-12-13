# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review literal TypeScript calls without checking out or loading a project."""
import os
import sys
import unittest
from unittest.mock import patch

from scorer import verify_ts_calls as ts

PRICE = "src/cost.ts"
APP = "src/app.ts"
OLD = b"export function fee(n: number) { return n }"
NEW = b"// New declaration\nexport function fee(n: string) { return n }"
CALL = b"import { fee as charge } from './cost'\nconst result = charge(42)"


def run(after, modules=None, before=None, status="passed"):
    reports = [{"file": name, "status": status, "findings": []} for name in after]
    return ts.check(reports, modules or {}, before or {}, after), reports


class Configuration(unittest.TestCase):
    def test_explicit_opt_in_and_optional_parser(self):
        with patch.dict(os.environ, ANTI_SLOP_AST=""):
            self.assertEqual(run({APP: CALL, PRICE: NEW})[0], 0)
        with patch.dict(os.environ, ANTI_SLOP_AST="1"), patch.dict(sys.modules, ast_grep_py=None):
            self.assertEqual(run({APP: CALL, PRICE: NEW})[0], 0)


if os.environ.get("ANTI_SLOP_AST") == "1":
    class TypeScriptCalls(unittest.TestCase):
        def test_changed_call_has_a_precise_definition_link_and_no_source(self):
            source = ("import { fee as charge } from './cost.ts'\r\n"
                      "/* 💚 */ charge('private')\r\ncharge(/* cents */ -9)").encode()
            count, (report,) = run({APP: source}, {PRICE: OLD})
            self.assertEqual((count, report["calls_checked"], report["status"]), (2, 2, "findings"))
            issue, = report["findings"]
            self.assertEqual((issue["rule"], issue["line"], issue["column"]), ("TS-CALL002", 2, 9))
            self.assertEqual(issue["definition"], {"file": PRICE, "line": 1, "column": 17})
            self.assertIn("Argument 1 has type string", issue["problem"])
            for fragment in ("private", "charge", "fee", "💚"):
                self.assertNotIn(fragment, repr(issue))

        def test_previous_caller_only_when_affected_by_new_signature(self):
            count, (report,) = run({PRICE: NEW}, {APP: CALL}, {PRICE: OLD})
            self.assertEqual((count, report["calls_checked"]), (1, 1))
            issue, = report["findings"]
            self.assertEqual((issue["line"], issue["column"]), (2, 17))
            self.assertEqual(issue["caller"], {"file": APP, "line": 2, "column": 16})
            self.assertIn("existing call", issue["problem"])
            for old in (NEW, None, b"export function fee(n: boolean) {}", b"export const fee = ;"):
                before = {PRICE: old} if old else {}
                self.assertEqual(run({PRICE: NEW}, {APP: CALL}, before)[0], 0)

        def test_changed_pair_counts_once_and_preserves_a_prior_error(self):
            source = b"import {fee} from './cost'\nfee()\nfee(1, true)\nfee(42)"
            count, (app, price) = run({APP: source, PRICE: OLD}, {PRICE: NEW, APP: CALL}, {PRICE: NEW}, "incomplete")
            self.assertEqual((count, app["status"], app["calls_checked"]), (3, "incomplete", 3))
            self.assertEqual([i["rule"] for i in app["findings"]], ["TS-CALL001", "TS-CALL001"])
            self.assertEqual(price["findings"], [])

        def test_named_arrow_and_index_module(self):
            module = b"export const fee = (n: number, /* active */ active: boolean) => active ? n : 0"
            app = b"import {fee} from '../cost'\nfee(4,true)\nfee(3)\nfee(0,'wrong')\nfee(+2, false)"
            count, (report,) = run({"src/ui/cart.ts": app}, {"src/cost/index.ts": module})
            self.assertEqual((count, report["calls_checked"]), (4, 4))
            arity, kind = report["findings"]
            self.assertIn("1 argument.", arity["problem"])
            self.assertIn("Argument 2", kind["problem"])
            self.assertEqual([arity["line"], kind["line"]], [3, 4])

        def test_paths_stay_inside_the_supplied_inventory(self):
            for prefix in ("./", "/work/", "C:\\work\\"):
                target = prefix + PRICE
                count, (report,) = run({prefix + APP: CALL}, {target: NEW})
                self.assertEqual(count, 1)
                self.assertEqual(report["findings"][0]["definition"]["file"], target)
            for relative in ("missing", "./cost.js", "./cost?raw", "../../src/cost", "./app", "./other.ts"):
                self.assertEqual(run({APP: CALL.replace(b"./cost", relative.encode())}, {PRICE: NEW})[0], 0)
            for rival in ("src/cost/index.ts", "./src/cost.ts"):
                self.assertEqual(run({APP: CALL}, {PRICE: NEW, rival: b""})[0], 0)
            self.assertEqual(run({APP: CALL.replace(b"./cost", b"./cost.ts")},
                                 {PRICE: OLD, "src/cost/index.ts": NEW})[0], 1)

        def test_skip_optional_default_rest_untyped_and_overloaded_signatures(self):
            declarations = [
                "export default function fee(n: string) {}",
                "export function fee(n: string): void; export function fee(s:string) {}",
                "export function fee<T>(s: string) {}",
                "export function fee(s?:string) {}",
                "export function fee(s:string='x') {}",
                "export function fee(...s:string[]) {}",
                "export function fee(this: string) {}",
                "export function fee(s:string | boolean) {}",
                "export function fee({s}: Label) {}",
                "export function fee(s) {}",
                "export const fee: Func = (n:string) => n",
                "export const fee = n => n",
                "export const fee = 0",
                "export let fee = (n:string) => n",
                "function fee(s:string) {} export {fee}",
            ]
            for declaration in declarations:
                with self.subTest(declaration=declaration):
                    self.assertEqual(run({APP: CALL}, {PRICE: declaration.encode()})[0], 0)

        def test_skip_unresolved_names_shadowed_bindings_and_dynamic_calls(self):
            snippets = [
                "import type {fee} from './cost'; fee(3)",
                "import {type fee} from './cost'; fee(3)",
                "import * as p from './cost'; p.fee(3)",
                "import {fee} from './cost'; function f(fee: Func) { fee(3) }",
                "import {fee} from './cost'; function f({fee}: Config) { fee(3) }",
                "import {fee} from './cost'; function f(){ const fee = real; fee(3) }",
                "import {fee} from './cost'; fee?.(3); fee<T>(3); fee(4n); fee(-true)",
                "import {fee} from './cost'; fee(value); fee(...args); fee(3 as any)",
                "import {fee} from './cost'; fee(1 + 1); fee`test`",
            ]
            for snippet in snippets:
                with self.subTest(snippet=snippet):
                    self.assertEqual(run({APP: snippet.encode()}, {PRICE: NEW})[0], 0)

        def test_resource_limits_and_malformed_inputs(self):
            for data in (b"\xff", b"export function =", b" " * (ts.MAX_MODULE + 1)):
                self.assertEqual(run({APP: CALL}, {PRICE: data})[0], 0)
            for key in ("MAX_REVIEW", "MAX_FILES"):
                with patch.object(ts, key, 1):
                    self.assertEqual(run({APP: CALL}, {PRICE: NEW})[0], 0)
            with patch.object(ts, "MAX_CALLS", 1):
                count, (limited,) = run({APP: CALL + b"; charge(1)"}, {PRICE: NEW})
                self.assertEqual((count, limited["calls_limited"]), (1, True))
            for path in ("src/cost.d.ts", "src/cost.js"):
                self.assertEqual(run({APP: CALL}, {path: NEW})[0], 0)
            self.assertEqual(run({APP: CALL}, {PRICE: NEW}, {PRICE: OLD})[0], 0)
