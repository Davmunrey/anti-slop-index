# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise declaration matching separately from the optional compiled grammars."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from scorer.verify_types import MAX_MODULE, inspect_types


class Node:
    """Small named AST, with child fields and zero-based parser positions."""

    def __init__(self, kind, *children, text="", **fields):
        self._kind = kind
        self._text = text
        self._children = children
        self.fields = fields

    def kind(self):
        return self._kind

    def text(self):
        return self._text

    def named_children(self):
        return self._children

    def children(self):
        return self._children

    def field(self, name):
        return self.fields.get(name)

    def field_children(self, name):
        return [self.fields[name]]

    def find(self, kind):
        return next((child for child in self._children if child.kind() == kind), None)

    def find_all(self, any):
        found = []
        for child in dict.fromkeys((*self._children, *self.fields.values())):
            if {"kind": child.kind()} in any:
                found.append(child)
            found.extend(child.find_all(any))
        return found

    def range(self):
        return SimpleNamespace(start=SimpleNamespace(line=3, column=7))


def parsed(suffix, *nodes):
    module = SimpleNamespace(SgRoot=lambda source, lang: SimpleNamespace(root=lambda: Node("root", *nodes)))
    with patch.dict(sys.modules, ast_grep_py=module), patch.dict(os.environ, ANTI_SLOP_AST="1"):
        return inspect_types("file." + suffix, "")


class ReturnChecks(unittest.TestCase):
    def test_python_coordinates_and_nested_declarations(self):
        text = ('async def coût() -> int: return "private"\r\n'
                'def f() -> str:\n'
                '    def g() -> bytes: return "other"\n'
                '    def h(): return 42\n'
                '    if g(): return False\n'
                '    return "str"\n')
        label, issues = inspect_types("f.py", text)
        self.assertIn("Python", label)
        self.assertEqual([(i["rule"], i["line"]) for i in issues], [("TYPE001", k) for k in (1, 3, 5)])
        self.assertEqual(issues[0]["column"], text.index('"') + 1)
        self.assertIn("int", issues[0]["problem"])
        self.assertIn("string", issues[0]["problem"])
        self.assertNotIn("private", repr(issues))

    def test_python_ambiguous_types_and_valid_numeric_conversions(self):
        for text in ('def f() -> int: return True', 'def f() -> float: return 7',
                     'int = Alias\ndef f() -> int: return "x"', 'from m import *\ndef f() -> str: return 5',
                     'def f() -> Other: return "x"', 'def f() -> bytes: return b"ok"',
                     '@wrapper\ndef f() -> int: return "x"', 'def f() -> str: return g()'):
            self.assertEqual(inspect_types("f.py", text)[1], [], text)

    def test_python_precise_binding_in_one_scope(self):
        code = ('def discount() -> float:\n'
                '    crédit = "private"\n'
                '    return crédit\n'
                'def promo(crédit) -> float:\n'
                '    amount = "private"\n'
                '    return crédit\n'
                'def subtotal() -> float:\n'
                '    crédit = "private"\n'
                '    crédit = 3.14\n'
                '    return crédit\n')
        _, issues = inspect_types("file.py", code)
        self.assertEqual([(i["line"], i["column"]) for i in issues], [(3, 12)])
        self.assertNotIn("private", repr(issues))

    def test_plain_python_helper_uses_call_location_and_definition(self):
        text = ('"""Prices"""\n'
                'def private_helper():\n'
                '    return "private_value"\n'
                'def coût() -> int: return private_helper()\n')
        _, issues = inspect_types("src/store.py", text)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["definition"], {"file": "src/store.py", "line": 2})
        self.assertEqual(issues[0]["line"], 4)
        self.assertEqual(issues[0]["column"], text.splitlines()[3].index("private_helper") + 1)
        self.assertNotIn("private_", repr(issues))
        self.assertEqual(inspect_types("src/store.py", text.replace('"private_value"', "22"))[1], [])

    def test_python_docstrings_preserve_helper_and_local_return_evidence(self):
        source = ('def amount():\n    """Read the amount."""\n    return "private"\n'
                  'def price() -> int:\n    """Read the price."""\n    return amount()\n'
                  'def fee() -> int:\n    """Read the fee."""\n    value = "private"\n    return value\n')
        _, issues = inspect_types("shop.py", source)
        self.assertEqual([i["line"] for i in issues], [6, 10])
        self.assertEqual(issues[0]["definition"], {"file": "shop.py", "line": 1})
        self.assertNotIn("private", repr(issues))
        self.assertEqual(inspect_types("shop.py", source.replace('"private"', "8"))[1], [])

    def test_python_ambiguous_helpers(self):
        helper = 'def f(): return "text"\n'
        caller = 'def price() -> int: return f()\n'
        for source in (helper + helper + caller, helper + 'f = int\n' + caller,
                       helper + 'def price(f) -> int: return f()',
                       helper + 'def price() -> int:\n    f = int\n    return f()',
                       helper + 'def price() -> int: return f(1)',
                       helper + 'def price() -> int: return obj.f()',
                       'async ' + helper + caller, '@convert\n' + helper + caller,
                       'def f(a): return "s"\n' + caller,
                       'def f(): return other()\n' + caller,
                       'def f() -> str: return "s"\n' + caller,
                       'def f(): return "s" if cond else 1\n' + caller):
            self.assertEqual(inspect_types("src/store.py", source)[1], [], source)

    def test_parsed_helper_excludes_overloads_parameters_and_rebinding(self):
        def fn(name, result, *params, annotation=""):
            node = Node("function_declaration", name=Node("identifier", text=name),
                        parameters=Node("formal_parameters", *params),
                        body=Node("statement_block", Node("return_statement", result)))
            if annotation:
                node.fields["return_type"] = Node("type_annotation", text=annotation)
            return node
        helper = fn("tax", Node("string"))
        call = Node("call_expression", function=Node("identifier", text="tax"), arguments=Node("arguments"))
        caller = fn("bill", call, annotation=":number")
        wrapped = Node("export_statement", declaration=caller)
        _, issues = parsed("ts", Node("comment"), helper, wrapped)
        self.assertEqual([i["definition"] for i in issues], [{"file": "file.ts", "line": 4}])
        self.assertEqual(parsed("ts", helper, fn("tax", Node("number")), wrapped)[1], [])
        self.assertEqual(parsed("ts", helper, fn("bill", call, Node("param"), annotation=":number"))[1], [])
        self.assertEqual(parsed("ts", helper, wrapped, Node("expression_statement"))[1], [])
        self.assertEqual(parsed("ts", fn("tax", Node("identifier", text="rate")), wrapped)[1], [])
        helper.fields["type_parameters"] = Node("type_parameters")
        self.assertEqual(parsed("ts", helper, wrapped)[1], [])

    def test_cpp_auto_helper(self):
        def fn(name, kind, value):
            ident, params = Node("identifier", text=name), Node("parameter_list")
            decl = Node("function_declarator", ident, params, declarator=ident, parameters=params)
            return Node("function_definition", type=Node("type", text=kind), declarator=decl,
                        body=Node("compound_statement", Node("return_statement", value)))
        call = Node("call_expression", function=Node("identifier", text="tax"), arguments=Node("argument_list"))
        caller = fn("bill", "double", call)
        helper = fn("tax", "auto", Node("string_literal"))
        self.assertEqual(parsed("cpp", helper, caller)[1][0]["definition"]["line"], 4)
        call.fields["arguments"] = Node("argument_list", Node("number_literal"))
        self.assertEqual(parsed("cpp", helper, caller)[1], [])

    def test_two_statement_local_body_only(self):
        name = Node("identifier", text="credit")
        other = Node("identifier", text="amount")
        string = Node("string_literal")
        kind = Node("type", text="double")
        statement = Node("return_statement", name)

        def cpp(binding, *body):
            decl = Node("declaration", Node("placeholder_type_specifier", text="auto"),
                        Node("init_declarator", declarator=binding, value=string))
            return Node("function_definition", type=kind, declarator=Node("function_declarator"),
                        body=Node("compound_statement", decl, *body))
        cases = (cpp(name, statement), cpp(other, statement), cpp(name, Node("statement"), statement),
                 cpp(name, Node("return_statement", Node("call_expression"))))
        self.assertEqual(len(parsed("cpp", *cases)[1]), 1)
        binding = Node("short_var_declaration", Node("expression_list", name), Node("expression_list", string))
        go = Node("func_literal", result=Node("type", text="int"),
                  body=Node("block", Node("statement_list", binding, statement)))
        self.assertEqual(len(parsed("go", go)[1]), 1)
        decl = Node("lexical_declaration", Node("variable_declarator", name=name, value=string))
        decl.fields["kind"] = Node("const")
        arrow = Node("arrow_function", return_type=Node("type", text=":number"),
                     body=Node("statement_block", decl, statement))
        self.assertEqual(len(parsed("ts", arrow)[1]), 1)
        decl.fields["kind"] = Node("let")
        self.assertEqual(parsed("ts", arrow)[1], [])

    def test_unavailable_or_ambiguous_parse(self):
        self.assertIsNone(inspect_types("f.py", "def ("))
        self.assertIsNone(inspect_types("f.py", "ç" * (MAX_MODULE // 2 + 1)))
        with patch.dict(os.environ, ANTI_SLOP_AST=""):
            self.assertIsNone(inspect_types("f.ts", "function f() {}"))
        with patch.dict(os.environ, ANTI_SLOP_AST="1"), patch.dict(sys.modules, ast_grep_py=None):
            self.assertIsNone(inspect_types("notes.md", "plain"))
            self.assertIsNone(inspect_types("f.c", "#ifdef OFF\nint f(){return 0;}\n#endif"))
            self.assertIsNone(inspect_types("f.cpp", "int main(){}"))
        self.assertIsNone(parsed("ts", Node("ERROR")))

    def test_go_multiple_results_comments_and_redeclared_types(self):
        body = Node("block", Node("return_statement", Node("expression_list", Node("comment"),
                                                           Node("interpreted_string_literal"))),
                    Node("return_statement", Node("true")),
                    Node("return_statement", Node("int_literal"), Node("int_literal")))
        method = Node("method_declaration", result=Node("type_identifier", text="int"), body=body)
        self.assertEqual(parsed("go", method)[1][0]["line"], 4)
        alias = Node("type_alias", name=Node("type_identifier", text="int"))
        self.assertEqual(parsed("go", alias, method)[1], [])

    def test_skip_pointers_unknown_types_and_nonliteral_expressions(self):
        def function(declarator, annotation, expr):
            return Node("function_definition", declarator=Node(declarator), type=Node("type", text=annotation),
                        body=Node("compound_statement", Node("return_statement", Node(expr))))
        results = parsed("cpp", function("pointer_declarator", "char", "string_literal"),
                         function("function_declarator", "Widget", "string_literal"),
                         function("function_declarator", "double", "identifier"),
                         function("function_declarator", "double", "true"),
                         function("function_declarator", "double", "string_literal"))[1]
        self.assertEqual([r["column"] for r in results], [8])

    def test_rust_tail_type_shadow_and_typescript_arrow(self):
        rust = Node("function_item", return_type=Node("primitive_type", text="i32"),
                    body=Node("block", Node("string_literal")))
        self.assertEqual(len(parsed("rs", rust)[1]), 1)
        self.assertEqual(parsed("rs", rust, Node("type_identifier", text="i32"))[1], [])
        arrow = Node("arrow_function", return_type=Node("type_annotation", text=": boolean"),
                     body=Node("parenthesized_expression", Node("false")))
        self.assertEqual(parsed("tsx", arrow, Node("method_definition"))[1], [])


if os.environ.get("ANTI_SLOP_AST") == "1":
    class RealGrammarChecks(unittest.TestCase):
        def test_mismatch_and_corrected_forms(self):
            for suffix, template in (
                    ("c", "double cost(void) { return VALUE; }"),
                    ("cpp", 'double cost() { auto label = [](){ return "ok"; }; return VALUE; }'),
                    ("go", "package store\nfunc Cost() int { return VALUE }"),
                    ("java", "class Shop { long cost() { return VALUE; } }"),
                    ("cs", "class Shop { int Cost() => VALUE; }"),
                    ("ts", 'function cost(): number { function label() {return "ok";} return VALUE; }'),
                    ("tsx", "const cost = (): number => /*💚*/ (VALUE);"),
                    ("rs", 'fn cost() -> i32 { let label = || "ok"; VALUE }')):
                with self.subTest(suffix=suffix):
                    source = template.replace("VALUE", '"private"')
                    _, issues = inspect_types("cost." + suffix, source)
                    self.assertEqual([item["rule"] for item in issues], ["TYPE001"])
                    self.assertEqual(issues[0]["column"], source.splitlines()[-1].index('"private"') + 1)
                    self.assertNotIn("private", repr(issues))
                    self.assertEqual(inspect_types("cost." + suffix, template.replace("VALUE", "99"))[1], [])

        def test_grammar_helpers_and_ambiguity(self):
            cases = {
                "cpp": ('auto amount() { return "private"; }\ndouble f() { return amount(); }',
                        ['auto amount() -> bool { return "yes"; } double f(){return amount();}',
                         'auto amount() { return "s"; } double f(double (*amount)()){return amount();}',
                         'auto amount() { return "s"; } double amount(int x) {return x;} double f(){return amount();}',
                         'auto amount() { return "s"; } double f(){return another();}']),
                "ts": ('function amount() { return "private"; }\nexport function f(): number { return amount(); }',
                       ['async function amount() {return "s";} function f(): number {return amount();}',
                        'function amount() {return "s";} function f(amount:()=>number): number {return amount();}',
                        'function amount() {return "s";} function f():number {return amount();} amount = () => 1;',
                        'function amount() {return "s";} function f(): number {return obj.amount();}',
                        'function amount() {return "s";} function f(): number {return amount(1);}'])
            }
            for ext, (source, negatives) in cases.items():
                filename = "price." + ext
                _, issues = inspect_types(filename, source)
                self.assertEqual(len(issues), 1)
                self.assertEqual(issues[0]["line"], 2)
                self.assertEqual(issues[0]["definition"], {"file": filename, "line": 1})
                self.assertNotIn("private", repr(issues))
                for clean in [source.replace('"private"', "8"), *negatives]:
                    self.assertEqual(inspect_types(filename, clean)[1], [], clean)

        def test_more_than_one_plain_call_to_the_same_helper(self):
            for ext, source, ambiguity in (
                    ("ts", ('function fee() { /* tax */ return "99"; }\n'
                            'function price(): number { return fee(); }\n'
                            'function cost(): number { return fee(); }\n'
                            'function label(): string { return fee(); }\n'),
                     'function other() { fee = () => "8"; }'),
                    ("cpp", ('auto fee() { return "99"; }\n'
                             'int price() { return fee(); }\n'
                             'double cost() { return fee(); }\n'),
                     'int fee(int n) { return n; }')):
                with self.subTest(ext=ext):
                    filename = "shop." + ext
                    _, issues = inspect_types(filename, source)
                    self.assertEqual([issue["line"] for issue in issues], [2, 3])
                    self.assertEqual([i["definition"] for i in issues], [{"file": filename, "line": 1}] * 2)
                    self.assertEqual(inspect_types(filename, source + ambiguity)[1], [])

        def test_cpp_calls_captureless_lambda_from_factory(self):
            for params in ("", "()"):
                source = ('auto fee() { return []' + params + ' { return "private"; }; }\n'
                          'double price() { return fee()(); }')
                _, issues = inspect_types("shop.cpp", source)
                self.assertEqual([(i["rule"], i["line"], i["column"]) for i in issues],
                                 [("TYPE001", 2, source.splitlines()[1].index("fee") + 1)])
                self.assertEqual(issues[0]["definition"], {"file": "shop.cpp", "line": 1})
                self.assertNotIn("private", repr(issues))
                self.assertEqual(inspect_types("shop.cpp", source.replace('"private"', "3"))[1], [])

        def test_cpp_lambda_does_not_infer_across_conversions_or_ambiguous_calls(self):
            for expr, call in (('[]() -> bool { return "s"; }', "fee()()"),
                               ('[] { return "s"; }', "fee()"),
                               ('[] { return "s"; }', "fee(1)()"),
                               ('[] { return "s"; }', "fee()(1)"),
                               ('[&] { return "s"; }', "fee()()"),
                               ('[](int n = 0) { return "s"; }', "fee()()"),
                               ('[]<class T>() { return "s"; }', "fee()()"),
                               ('[] { return other(); }', "fee()()"),
                               ('[] { return "s"; }', "obj.fee()()"),
                               ('"s"', "fee()()")):
                source = "auto fee() { return " + expr + "; } double price() { return " + call + "; }"
                self.assertEqual(inspect_types("shop.cpp", source)[1], [], source)

        def test_aliases_conversions_and_unrelated_returns(self):
            for suffix, source in (
                    ("ts", 'function f(n:number): number { const s = "ok"; return n; }'),
                    ("ts", 'function f(): number { let x="s"; x=1; return x; }'),
                    ("ts", 'function f(): number { const x:any="s"; return x; }'),
                    ("ts", 'function f(): number { const x="s"; {const x=1; return x;} }'),
                    ("go", 'func f() int { a, b := "a", 3; return b }'),
                    ("cpp", 'double f(){ auto a = "s"; return a[0]; }'),
                    ("go", 'type int = string\nfunc f() int { return "ok" }'),
                    ("go", 'func f() int { true := 4; return true }'),
                    ("ts", 'function f(): string | number {return "yes";}'),
                    ("ts", 'function f(): number { /* return "no" */ return 3; }'),
                    ("cpp", 'const char *name(){return "ok";} bool f(){return 1;}'),
                    ("rs", "type i32 = &'static str; fn f()->i32 { \"ok\" }")):
                with self.subTest(suffix=suffix):
                    self.assertEqual(inspect_types("sample." + suffix, source)[1], [])
