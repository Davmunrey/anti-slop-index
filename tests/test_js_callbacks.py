# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Use parsed source as data. Never load or execute JavaScript fixtures."""
import json
import os
import unittest

from scorer import verify_js_callbacks


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class CallbackPaths(unittest.TestCase):
    def notes(self, code, language="javascript"):
        from ast_grep_py import SgRoot

        root = SgRoot(code, language).root()
        self.assertIsNone(root.find(kind="ERROR"), code)
        return list(verify_js_callbacks.inspect(root, language))

    def test_closed_over_parameter_and_location(self):
        source = ("function load(key, onPrivateResult) {\n"
                  "  read(key, (err, data) => {\n"
                  "    if (err) { report('private'); onPrivateResult(err); }\n"
                  "    // Do more work before sending the result.\n"
                  "    const output = format(data);\n"
                  "    return onPrivateResult(null, output);\n"
                  "  });\n"
                  "}")
        note, = self.notes(source)
        self.assertEqual((note["line"], note["column"]), (3, source.splitlines()[2].index("onPrivateResult") + 1))
        self.assertEqual(note["rule"], "JS-CALLBACK001")
        self.assertIn("line 6", note["problem"])
        self.assertNotIn("private", json.dumps(note).lower())
        self.assertFalse(self.notes(source.replace("onPrivateResult(err)", "return onPrivateResult(err)")))

    def test_completion_paths(self):
        for code in (
            "const fail = done => { if (!valid) done(); done(); }",
            "async function run(err, cb) { if(err) await cb(err); return await cb(null, 5); }",
            "class Handler { handle(next) { if (this.closed) {next('route');} next(); } }",
            "function finish(err, cb) { if (!err) return; else { cb(err); } return cb(null, {}); }",
            "function save(cb) { if (bad) cb?.(new TypeError()); cb?.(value); }",
            "function finish(err, cb = noop) { if (err) cb(err); return cb(null, value); }",
            "function load(error, callback) { error && callback(error); callback(output); }",
            "function choose(resolve) { good || resolve(new Error()); resolve(undefined, data); }",
            "function sync(err, done){ if(err) (done(err)); done(null); }",
            "function post(err, next){ if(err) next(err); next(); if (bad) next(err); next(); }",
        ):
            for language in ("javascript", "typescript", "tsx"):
                with self.subTest(code=code, language=language):
                    self.assertTrue(self.notes(code, language))
        coded = ("function read(err: Error | null, cb: (error: Error | null, r?: string) => void) {"
                 "  if (err) { cb(err); } return cb(null, 'ok'); }")
        self.assertEqual(len(self.notes(coded, "typescript")), 1)

    def test_control_flow_and_bindings(self):
        for snippet in (
            "if (err) { cb(err); return; } cb(null, v);",
            "if (err) cb(err); else cb(null, v);",
            "if (err) { cb(err); throw err; } cb(null, v);",
            "if (err) { throw err; cb(err); } cb(null, v);",
            "if (err) { } cb(null, v);",
            "if (err) log(err); else ; cb(null, v);",
            "if (err) cb(err); if (!err) cb(null, v);",
            "if (err) cb(err); return;",
            "if (err) cb(err);",
            "if (false) cb(err); cb(null, v);",
            "if (err) cb(err); new Other(); cb(null, v);",
            "if (err) { const cb = log; cb(err); } cb(null, v);",
            "if (err) { cb = log; cb(err); } cb(null, v);",
            "if (err) cb(err); var cb = other; cb(null, v);",
            "if (err) cb(err); other(null, v);",
            "if (err) obj.cb(err); cb(null, v);",
            "if (err) cb(err); obj.cb(null, v);",
            "if (err) cb('progress'); cb('complete');",
            "if (err) other(user); other(null, v);",
            "if (err) other(); other();",
            "if (err) { run(() => cb(err)); } cb(null, v);",
            "if (enabled) if (err) cb(err); cb(null, v);",
            "if (ok) { cb(err); } else if (bad) cb(err); return true;",
            "err + cb(err); cb(null, v);",
            "if (err) cb`message`; cb(null, v);",
            "if (err) cb(err);" + ";" * 8 + "cb(null, v);",
            "if (err) " + "(" * 10 + "cb(err)" + ")" * 10 + "; cb(null, v);",
            "let f = x => {if(err) external(err); external(null, v);};",
            "function f(done," + " " * 1024 + "x) {if (err) done(err); done(null, x);}",
            "if (err) cb(err); /*" + " " * 16384 + "*/ cb(null, v);",
            "{" * 24 + "if (err) cb(err); cb(null, v);" + "}" * 24,
        ):
            with self.subTest(snippet=snippet[:80]):
                self.assertEqual(self.notes("function send(err, cb, other) {" + snippet + "}"), [])
        self.assertFalse(self.notes("if (err) cb(err); cb(null, v);"))
        self.assertFalse(self.notes("def run(): pass", "python"))

    def test_paths_across_error_handlers_and_lifecycle_boundaries(self):
        for body, hint in (
            ("try { produce(); } catch (e) { done(e); } done(null);", "return here"),
            ("if (x) done(null); else ; if (y) done(err); else done(null);", "return here"),
            ("if (x) done(null); read((err, output) => done(err, output));", "scheduling"),
            ("if (x) done(null); read(function(err) { if (!err) save(); done(err); });", "scheduling"),
            ("if (!x) done(null); if (typeof x == 'number') done(err);", "falsy"),
            ("if (typeof x === 'boolean') done(null); if (!x) done(err);", "falsy"),
            ("switch(x) {case 1: done(null); default: return done(err);}", "case"),
            ("switch(x) {default: done(null); case 2: done(err);}", "case"),
            ("for (let item of rows) { if (!item) {done(err); break;} } done(null);", "break"),
            ("while (x) { if (!x.ready) {done(err); break;} x = x.next; } done(null);", "break"),
            ("rows.forEach(x => { if (!x) return done(err); }); done(null);", "visitor"),
            ("setTimeout(() => done(err), 5); task(value => done(null, value));", "timer"),
            ("source.once('close', () => done(null)); source.once('error', e => done(e));", "listener"),
            ("return task().catch(failure => done(failure)).then(data => done(null, data));", "catch"),
        ):
            for language in ("javascript", "typescript", "tsx"):
                with self.subTest(body=body, language=language):
                    note, = self.notes("function run(done) {" + body + "}", language)
                    self.assertIn(hint, note["fix"])

    def test_exclusive_or_protected_paths(self):
        for body in (
            "try { throw err; } catch { return done(err); } done(null);",
            "try { check(); } catch { done(err); } finally { return; } done(null);",
            "try { check(); } finally { done(err); } done(null);",
            "if (x) done(null); if (!x) done(err);",
            "if (x) done(null); if (y) done(err); else log(null);",
            "if (typeof x === 'function') done(err); if(!x) done(null);",
            "if (typeof x === 'string') done(err); if(!y) done(null);",
            "if (x) done(null); read(err => { if (!err) return; done(err); });",
            "if (x) done(null); read(done => done(null));",
            "if (false) done(null); read(err => done(err));",
            "if (x) done(null); read(() => {});",
            "rows.forEach(done => { if (!done) return done(err); }); done(null);",
            "switch(x) {case 0: done(err); break; default: done(null);}",
            "for (const x of rows) { if (x) return done(null); } done(err);",
            "for (const x of rows) task(x); done(null);",
            "while (x) { work(); } done(null);",
            "rows.forEach(x => done(x)); done(null);",
            "rows.forEach(x => {if (x) {collect(x); return;} }); done(null);",
            "source.once('error', e => done(e)); other.once('close', () => done(null));",
            "source.once('ok', () => done(null)); source.once('late', () => done(null));",
            "source.once('error', once); source.once('close', () => done(null));",
            "setTimeout(() => done(err), 5); task(() => { if (closed) return; done(null); });",
            "setTimeout(() => done(err), 5); task(() => { clearTimeout(id); done(null); });",
            "return work().then(v => done(null, v), e => done(e));",
            "return work().catch(e => { done(e); throw e; }).then(v => done(null, v));",
            "return work().then(v => done(null, v));",
        ):
            with self.subTest(body=body):
                self.assertEqual(self.notes("function exec(done) {" + body + "}"), [])
