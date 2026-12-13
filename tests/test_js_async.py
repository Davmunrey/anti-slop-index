# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review callback contracts using source text only."""
import json
import os
import unittest

from scorer import verify_js_async


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class ArrayCallbacks(unittest.TestCase):
    def notes(self, code, language="javascript"):
        from ast_grep_py import SgRoot
        root = SgRoot(code, language).root()
        self.assertIsNone(root.find(kind="ERROR"), code)
        return list(verify_js_async.inspect(root, language))

    def test_async_predicates_and_comparators(self):
        for method in ("filter", "some", "every", "find", "findIndex", "findLast", "findLastIndex"):
            with self.subTest(method=method):
                item, = self.notes(f"[...jobs].{method}( /* test */\n  async job => await ready(job))")
                self.assertEqual((item["rule"], item["line"], item["column"]), ("JS-ASYNC001", 2, 3))
                self.assertIn("false", item["fix"])
                self.assertNotIn("job", json.dumps(item))
        for method in ("sort", "toSorted"):
            item, = self.notes(f"Array.from(items).{method}(async function (a, b) {{return a - b}})")
            self.assertIn("sort keys", item["fix"])

    def test_arrays_from_types_and_local_values(self):
        for lang in ("typescript", "tsx"):
            for typ in ("Item[]", "readonly T[]", "Array<Item>", "ReadonlyArray<Item>", "readonly [T, T]"):
                code = f"function test(xs: {typ}) {{return xs.some(async x => x.enabled)}}"
                self.assertEqual(len(self.notes(code, lang)), 1, (lang, typ))
            self.assertTrue(self.notes("const xs: Item[] = load(); xs.filter(async x => x.active)", lang))
            self.assertTrue(self.notes("const xs = [1] as const; xs.find(async x => x)", lang))
            self.assertTrue(self.notes("const p = (xs?: T[]) => xs?.find?.(async x => ok(x))", lang))
        self.assertTrue(self.notes("export const rows = new Array(5); rows.find(async x => check(x))"))
        self.assertTrue(self.notes("const rows = Object.entries(o); rows.slice().some(async ([k]) => has(k))"))
        self.assertTrue(self.notes("const xs = [1]; const ys = xs; returnMe(ys.filter((async x => x)))"))
        self.assertTrue(self.notes("const f = async x => x; const g = f; [1].some(g)"))
        self.assertTrue(self.notes("xs([1].some(active)); export async function active(x) {return check(x)}"))
        self.assertTrue(self.notes("const data = [1]; if (data.length) data.map(f).filter(async x => x)"))

    def test_completion_and_ordering(self):
        for code in ("async function run(){await ([1].forEach(async x => await emit(x)))}",
                     "async function run(){return [1].forEach(async x => emit(x))}",
                     "async function run(){[1].forEach(async x => await emit(x)); return output}",
                     "const run = async () => [1].forEach(async x => emit(x))"):
            item, = self.notes(code)
            self.assertIn("without waiting", item["problem"])
        self.assertFalse(self.notes("[1].forEach(async x => emit(x))"))
        self.assertFalse(self.notes("void [1].forEach(async x => emit(x))"))
        self.assertFalse(self.notes("async function run(){ await Promise.all([1].map(async x => emit(x))) }"))

    def test_custom_dispatch_shadowing_and_mutation(self):
        for code in ("events.filter(async x => test(x))",
                     "const events = new Stream(); events.some(async x => x)",
                     "const events = { filter }; events.filter(async x => test(x))",
                     "function f(Array) { return Array.from(x).find(async x => x) }",
                     "function f(Object) { return Object.keys(x).find(async x => x) }",
                     "const xs = []; function f(xs) {return xs.filter(async x => x)}",
                     "const xs = []; {const xs = custom; xs.filter(async x => x)}",
                     "{const xs = []} xs.some(async x => x)",
                     "let xs = []; xs = custom; xs.filter(async x => x)",
                     "const a = [1]; a.filter = check; a.filter(async x => x)",
                     "const a = [1]; Object.assign(a, patch); a.filter(async x => x)",
                     "const f = async x => x; function g(f){[1].filter(f)}",
                     "[1].some(f); const f = async x => x",
                     "[1].filter(x => 'async')", "[1].filter(async => async.ready)",
                     "[1].some(...callbacks)", "[1].some() /* async */", "[1].some\x60async\x60",
                     "const users = []; users.filter(sync)", "[1].map(async x => x)",
                     "unknown().map(f).find(async x => x)", "items[method](async x => x)"):
            with self.subTest(code=code):
                self.assertEqual(self.notes(code), [])
        for code in ("type Array<T> = Custom; function f(a: Array<T>) { a.find(async x => x) }",
                     "function f(a: Stream<T>) { a.filter(async x => x) }",
                     "const f = (a: unknown) => a.some(async x => x)",
                     "const f = (x = []) => x.some(async a => a)"):
            self.assertFalse(self.notes(code, "typescript"))

    def test_follow_promise_results_and_wrappers(self):
        for code in ("[1].some(x => Promise.resolve(false))",
                     "const f = async x => x; [1].find(y => f(y))",
                     "async function ready(v) {return v} function use(t){return ready(t)} [1].every(use)",
                     "async function f(){const a=await Promise.all(work); return a.filter(async x=>x)}"):
            self.assertTrue(self.notes(code), code)
        for code in ("function run(Promise){return [1].filter(x => Promise.resolve(x))}",
                     "function f(x) {return f(x)} [1].filter(f) /* async */",
                     "const f = async task => task; [1].filter(x => f(x) !== undefined)",
                     "[1].filter(x => {log(x); return Promise.resolve(x)})",
                     "async function run(){const a=await Promise.race(work); a.filter(async x=>x)}",
                     "function f(x) {return " + " " * 1024 + "x} [1].filter(f) /* async */",
                     r"function f(\u0041rray) { return Array.of(1).some(async x => x) }",
                     "class C { #find(){} f() {this.#find(async x => x)} }"):
            self.assertFalse(self.notes(code), code)
        self.assertFalse(list(verify_js_async.inspect(None, "java")))

    def test_promise_types_and_following_work(self):
        for cb in ("(number: number) => Promise<void>", "Handler"):
            body = ("type Handler = (arg: number) => Promise<void>;"
                    f"async function run(xs: number[], cb: {cb}) {{ xs.forEach(cb); await finish() }}")
            self.assertTrue(self.notes(body, "typescript"))
            self.assertFalse(self.notes(body.replace("Promise<void>", "void"), "typescript"))
        for code in ("type Alias = Array<string>; const xs: Alias = read(); xs.find(async s => check(s))",
                     "const cb: () => Promise<boolean> = load(); Array.of(0).every(cb)"):
            self.assertTrue(self.notes(code, "typescript"))
        for code in ("function use(xs: Custom, cb: () => Promise<boolean>) {return xs.filter(cb)}",
                     "function f(a: Other) { return a.some(async x => x) }",
                     "function f(){type Q = number[]; const a: Q = query(); return a.some(async x=>x)}"):
            self.assertFalse(self.notes(code, "typescript"))

    def test_untyped_parameters_need_qualified_advice(self):
        for code in ("async function pick(rows){return rows.find(async x => x.valid)}",
                     "const f = async a => a.slice().toSorted(async (x,y) => score(x)-score(y))",
                     "async function f(a) {const copy = a.slice(); return copy.some(async x => x)}"):
            item, = self.notes(code)
            self.assertIn("Check whether", item["problem"])
        for code in ("async function f(store) {return await store.find(async x => x.valid)}",
                     "async function f(s) {s.filter(async x => x);}",
                     "async function f(q) {return q.query().find(async x => x)}",
                     "async function f(q) {q.configure(); return q.find(async x => x)}",
                     "async function f(q) {return q.find(async x => x, options)}",
                     "async function f(s) {s = other; return s.some(async p => p)}",
                     "function f(items) {return items.some(async x => x)}",
                     "async function f(xs) {return Promise.all(xs.map(async item => work(item)))}"):
            self.assertFalse(self.notes(code), code)

    def test_reduction_uses_the_previous_promise(self):
        for code in ("[1,2].reduceRight(async (total, n) => total + n, 0)",
                     "async function f(v){ return v.reduce(async (p,n) => {const a = await fee(n);return a*p}, 1) }"):
            note, = self.notes(code)
            self.assertIn("accumulator", note["fix"])
        self.assertTrue(self.notes("[2,4].reduce(async (s, n) => s - n, 0)", "typescript"))
        for code in ("[1,2].reduce(async (s, x) => (await s) + x, 0)",
                     "[1,2].reduce(async (s, x) => x, 0)",
                     "[1,2].reduce(async ({x}, y) => x + y, 0)",
                     "[1,2].reduce(async () => 1, 0)",
                     "[1,2].reduce(async (s,x) => other.map(s => s+x), 0)",
                     "[1,2].reduce(async (s,x) => {const a = await s; return a + x}, 0)",
                     "[1,2].reduce(async (s,x) => s.then(a => a+x), Promise.resolve(0))",
                     "[1,2].reduce(async (s,x) => {log(s+x); return x}, 0)",
                     "const f=async (a,b) => a+b; [1,2].reduce(f,0)"):
            self.assertFalse(self.notes(code), code)

    def test_completion_and_consumption_of_mapped_tasks(self):
        for code in ("async function f(){[1].map(async x => write(x)); return output}",
                     "async function f(){ const xs = [1]; await xs.flatMap(async x => load(x)) }",
                     "async function f(){ const a = [1].map(async x => load(x)); return a.join() }",
                     "async function f(){ const a = [1].flatMap(async x => load(x)); return new Set(a) }"):
            self.assertTrue(self.notes(code), code)
        for code in ("async function f(){const a = [1].flatMap(async x => load(x)); return Promise.all(a)}",
                     "async function f(){const a = [1].map(async x => load(x)); return a}",
                     "async function f(){const a = [1].map(async x => load(x)); return a.length}",
                     "[1].map(async x => load(x)); tick()",
                     "const tasks = [1].map(async x => load(x))"):
            self.assertFalse(self.notes(code), code)
