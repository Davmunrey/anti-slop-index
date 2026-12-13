# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check primitive return values and integer guards without loading the project."""
import ast
import os
import re
import warnings
from collections import Counter
from pathlib import PurePath

from . import (
    verify_dart,
    verify_go_defer,
    verify_js_async,
    verify_js_callbacks,
    verify_js_date,
    verify_js_lookup,
    verify_js_numeric,
    verify_js_variants,
    verify_ranges,
    verify_recursion,
)
from .verify_calls import MAX_MODULE, _bindings

# A finding names only a known type and a category, never the literal or source.
_NUMBER, _TEXT, _BOOL, _BYTES = "a number", "a string", "a boolean", "bytes"


def _issue(line, column, expected, actual, definition):
    effect = f"this call produces {actual}" if definition else f"returns {actual} here"
    result = {
        "rule": "TYPE001", "line": line, "column": column, "reference": None,
        "problem": f"The function declares a return type of {expected} but {effect}.",
        "fix": f"Return a value of type {expected}. If the contract changed, update the declaration and callers.",
    }
    if definition:
        result["definition"] = definition
    return result


_PYTHON = {"int": _NUMBER, "float": _NUMBER, "complex": _NUMBER, "str": _TEXT, "bool": _BOOL, "bytes": _BYTES}


def _python_body(fn):
    return fn.body[1:] if ast.get_docstring(fn, clean=False) is not None else fn.body


def _remember_return(body, inferred):
    """Match only a single assignment followed immediately by its return."""
    if len(body) != 2:
        return
    binding, result = body
    if (isinstance(binding, ast.Assign) and len(binding.targets) == 1
            and isinstance(binding.targets[0], ast.Name) and isinstance(binding.value, ast.Constant)
            and isinstance(result, ast.Return) and isinstance(result.value, ast.Name)
            and result.value.id == binding.targets[0].id):
        # Key on the exact expression. The same spelling in another scope cannot match.
        inferred[result.value] = binding.value, None


def _python_helpers(tree, bindings, filename):
    """Match one call to a plain top-level helper whose entire body returns a literal."""
    helpers, calls = {}, {}
    for fn in tree.body:
        if isinstance(fn, (ast.Import, ast.ImportFrom)) or isinstance(fn, ast.Expr) and isinstance(fn.value, ast.Constant):
            continue
        if not isinstance(fn, ast.FunctionDef):
            return {}  # Global state or a dynamic binding could alter the lookup.
        body = _python_body(fn)
        if (fn.decorator_list or bindings[fn.name] != 1 or any(ast.iter_child_nodes(fn.args))
                or getattr(fn, "type_params", ()) or len(body) != 1 or not isinstance(body[0], ast.Return)):
            continue
        expr = body[0].value
        if isinstance(expr, ast.Constant) and fn.returns is None:
            helpers[fn.name] = expr, {"file": filename, "line": fn.lineno}
        elif isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and not expr.args and not expr.keywords:
            calls[expr] = expr.func.id
    return {expr: helpers[name] for expr, name in calls.items() if name in helpers}


def _python(source, filename):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(source)
    bindings = _bindings(tree)
    lines = source.split("\n")
    inferred = _python_helpers(tree, bindings, filename)
    stack = [(tree, None)]
    while stack:
        node, expected = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            annotation = node.returns
            expected = annotation.id if isinstance(annotation, ast.Name) else None
            if (node.decorator_list or expected not in _PYTHON or bindings[expected] or bindings["*"]
                    or getattr(node, "type_params", ())):
                expected = None
            else:
                _remember_return(_python_body(node), inferred)
        if expected and isinstance(node, ast.Return):
            value = node.value
            literal, definition = inferred.get(value, (value, None))
            if not isinstance(literal, ast.Constant):
                continue
            actual = _PYTHON.get(type(literal.value).__name__)
            # bool is assignable to int and its wider numeric types in Python.
            if actual and actual != _PYTHON[expected] and not (actual == _BOOL and _PYTHON[expected] == _NUMBER):
                prefix = lines[value.lineno - 1].encode("utf-8")[:value.col_offset]
                yield _issue(value.lineno, len(prefix.decode("utf-8")) + 1, expected, actual, definition)
        stack.extend((child, expected) for child in reversed(list(ast.iter_child_nodes(node))))


_SUFFIX = {".ts": "typescript", ".tsx": "tsx", ".mts": "typescript", ".cts": "typescript",
           ".c": "c", ".h": "c", ".go": "go", ".java": "java", ".cs": "csharp", ".rs": "rust", ".php": "php",
           **{ext: "cpp" for ext in (".cc", ".cpp", ".cxx", ".hpp", ".hh", ".hxx")}}
_TS = ("function_declaration function_expression method_definition arrow_function", "return_type",
       "number", "string", "boolean")
_C = ("function_definition", "type", "int char double float short long unsigned signed", "", "")
# Tree-sitter function kinds, return field and explicitly recognized primitive names.
_SIGNATURE = {
    "typescript": _TS, "tsx": _TS, "c": _C, "cpp": _C,
    "go": ("function_declaration method_declaration func_literal", "result",
           "int int8 int16 int32 int64 uint uint8 uint16 uint32 uint64 uintptr float32 float64 byte rune",
           "string", "bool"),
    "php": ("function_definition method_declaration", None, "int", "", ""),
    "java": ("method_declaration", "type", "byte short int long char float double", "", "boolean"),
    "csharp": ("method_declaration", "returns", "byte sbyte short ushort int uint long ulong float double decimal",
               "string", "bool"),
    "rust": ("function_item", "return_type", "i8 i16 i32 i64 i128 isize u8 u16 u32 u64 u128 usize f32 f64",
             "", "bool"),
}
_LITERALS = {
    _TEXT: "string string_literal raw_string_literal interpreted_string_literal verbatim_string_literal",
    _NUMBER: ("number int_literal float_literal integer_literal real_literal decimal_integer_literal "
              "decimal_floating_point_literal"),
    _BOOL: "boolean_literal true false",
}
_KIND = {name: group for group, names in _LITERALS.items() for name in names.split()}
# Only descend through statement containers. A callback or lambda owns its own returns.
_BLOCKS = {"block", "statement_block", "statement_list", "compound_statement", "if_statement", "else_clause",
           "for_statement", "while_statement", "try_statement", "catch_clause", "finally_clause",
           "switch_statement", "switch_body", "switch_case", "case_statement", "if_expression",
           "expression_statement"}
_WRAPPERS = {"expression_list", "parenthesized_expression", "arrow_expression_clause",
             "return_statement", "return_expression"}


def _unwrap(node):
    while node.kind() in _WRAPPERS:
        children = [c for c in node.named_children() if c.kind() != "comment"]
        if len(children) != 1:
            return None
        node = children[0]
    return node


def _local_return(body, language):
    """Allow only two statements and a single inferred binding. Never follow assignments across branches."""
    statements = body.named_children()
    if language == "go" and len(statements) == 1 and statements[0].kind() == "statement_list":
        statements = statements[0].named_children()
    if len(statements) != 2 or statements[1].kind() != "return_statement":
        return
    declaration, statement = statements
    children = declaration.named_children()
    result = _unwrap(statement)
    if not result or result.kind() != "identifier":
        return
    if language == "go" and declaration.kind() == "short_var_declaration" and len(children) == 2:
        name, value = map(_unwrap, children)
    elif (language in ("typescript", "tsx") and declaration.kind() == "lexical_declaration"
          and len(children) == 1 and declaration.field("kind") and declaration.field("kind").kind() == "const"
          and not children[0].field("type")):
        name, value = children[0].field("name"), children[0].field("value")
    elif (language == "cpp" and declaration.kind() == "declaration" and len(children) == 2
          and children[0].kind() == "placeholder_type_specifier" and children[0].text() == "auto"
          and children[1].kind() == "init_declarator"):
        name, value = children[1].field("declarator"), children[1].field("value")
    else:
        return
    if name and name.kind() == "identifier" and name.text() == result.text() and value and value.kind() in _KIND:
        yield result, _KIND[value.kind()]


def _values(body, language):
    yield from _local_return(body, language)
    stack = [body]
    while stack:
        node = stack.pop()
        kind = node.kind()
        if kind in _BLOCKS:
            children = node.named_children()
            if language == "rust" and node == body and children and children[-1].kind() in _KIND:
                # Rust may return the final expression without a keyword.
                stack.append(children[-1])
            stack.extend(c for c in reversed(children) if c.kind() in _BLOCKS or c.kind().startswith("return_"))
        else:
            literal = _unwrap(node)
            if literal and literal.kind() in _KIND:
                yield literal, _KIND[literal.kind()]


def _simple_signature(fn, language):
    """Accept bare declarations. Implicit conversions and async wrappers can alter the result."""
    if language == "cpp":
        decl = fn.field("declarator")
        if not decl or decl.kind() != "function_declarator" or len(decl.named_children()) != 2:
            return None
        name, params = decl.field("declarator"), decl.field("parameters")
        inferred = fn.field("type") and fn.field("type").text() == "auto"
    else:
        if fn.field("type_parameters") or any(c.kind() == "async" for c in fn.children()):
            return None
        name, params = fn.field("name"), fn.field("parameters")
        inferred = not fn.field("return_type")
    if name and name.kind() == "identifier" and params and not params.named_children():
        return name.text(), inferred


def _single_return(fn):
    body = fn.field("body")
    statements = [c for c in body.named_children() if c.kind() != "comment"] if body else []
    if len(statements) == 1 and statements[0].kind() == "return_statement":
        return _unwrap(statements[0])


def _lambda_result(node):
    """Follow a lambda only for [] or []() with no declared return conversion."""
    captures, decl = node.field("captures"), node.field("declarator")
    if not captures or captures.named_children() or node.field("template_parameters"):
        return None
    if decl:
        params = decl.field("parameters")
        if not params or params.named_children() or len(decl.named_children()) != 1:
            return None
    return _single_return(node)


def _nullary_target(call):
    args = call.field("arguments")
    if args and not args.named_children():
        return call.field("function")


def _parsed_helpers(root, language, filename):
    if language not in ("typescript", "tsx", "cpp"):
        return {}
    kind = "function_definition" if language == "cpp" else "function_declaration"
    helpers, calls = {}, {}
    for fn in root.named_children():
        if fn.kind() == "comment":
            continue
        if fn.kind() == "export_statement":
            fn = fn.field("declaration")
        if not fn or fn.kind() != kind:
            return {}  # Avoid namespace lookups, imports and module-level side effects.
        signature = _simple_signature(fn, language)
        result = _single_return(fn)
        if not signature or not result:
            continue
        name, inferred = signature
        if result.kind() == "call_expression":
            target = _nullary_target(result)
            factory = language == "cpp" and target and target.kind() == "call_expression"
            if factory:
                target = _nullary_target(target)
            if target and target.kind() == "identifier":
                calls[fn] = (target.text(), factory), result
        elif inferred:
            factory = language == "cpp" and result.kind() == "lambda_expression"
            literal = _lambda_result(result) if factory else result
            if literal and literal.kind() in _KIND:
                definition = {"file": filename, "line": fn.range().start.line + 1}
                helpers[name, factory] = _KIND[literal.kind()], definition
    # Account for the definition and every direct call. Any other use could shadow or rebind it.
    counts = Counter(node.text() for node in root.find_all(any=[{"kind": "identifier"}]))
    counts.subtract(key[0] for key, _ in calls.values())
    return {fn: (value, *helpers[key]) for fn, (key, value) in calls.items()
            if key in helpers and counts[key[0]] == 1}


def _parsed(root, language, filename, guards):
    helpers = _parsed_helpers(root, language, filename)
    functions, field, numbers, strings, booleans = _SIGNATURE[language]
    types = {name: _NUMBER for name in numbers.split()}
    if strings:
        types[strings] = _TEXT
    if booleans:
        types[booleans] = _BOOL
    # Go permits redefining predeclared types, including via generic parameters.
    if language == "go":
        for decl in root.find_all(any=[{"kind": k} for k in ("type_spec", "type_alias", "type_parameter_declaration")]):
            for name in decl.field_children("name"):
                types.pop(name.text(), None)
    if language == "rust":
        for name in root.find_all(any=[{"kind": "type_identifier"}, {"kind": "identifier"}]):
            types.pop(name.text(), None)
    for function in root.find_all(any=[{"kind": k} for k in functions.split()]):
        if guards:
            yield from verify_ranges.inspect_guard(function, language, types)
        if field is None:
            continue
        annotation, body = function.field(field), function.field("body")
        if not annotation or not body:
            continue
        if language in ("c", "cpp"):
            declarator = function.field("declarator")
            if not declarator or declarator.kind() != "function_declarator":
                continue  # The return type could be a pointer or reference.
        expected = annotation.text().removeprefix(":").strip()
        if expected not in types:
            continue
        if function in helpers:
            call, category, definition = helpers[function]
            values = ((call, category),)
        else:
            definition = None
            values = _values(body, language)
        for value, actual in values:
            # C and C++ allow implicit scalar conversions. Go can shadow true and false.
            if actual == types[expected] or (language in ("c", "cpp") and actual != _TEXT):
                continue
            if language == "go" and actual == _BOOL:
                continue
            start = value.range().start
            yield _issue(start.line + 1, start.column + 1, expected, actual, definition)


def inspect_types(filename, source, *, suggestions=None):
    """Return a label and findings when a parser ran. This is not a full type check."""
    suffix = PurePath(filename).suffix.lower()
    language = _SUFFIX.get(suffix)
    if suggestions is not None and suffix in (".js", ".jsx", ".mjs", ".cjs"):
        language = "javascript"
    if suggestions is not None and suffix == ".dart" and "??" in source and "!" in source:
        language = "dart"
    if len(source.encode("utf-8")) > MAX_MODULE:
        return None
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    try:
        if suffix == ".py":
            return "Python literal returns", list(_python(source, str(filename)))
        if not language or os.environ.get("ANTI_SLOP_AST") != "1":
            return None
        if language in ("c", "cpp", "csharp") and re.search(r"(?m)^[ \t]*#[ \t]*(?:if|define|undef)", source):
            return None  # The reviewed build's preprocessing environment is unknown.
        from ast_grep_py import SgRoot
        root = SgRoot(source, language).root()
        if root.find(kind="ERROR"):
            return None
        if language == "dart":
            suggestions.extend(verify_dart.inspect(root))
            return "Tree-sitter Dart null fallback", []
        # A wildcard may import a new meaning for a Rust primitive. Java
        # processes Unicode escapes even inside apparent comments.
        guards = (language in verify_ranges.PARAMETERS
                  and not (language == "rust" and root.find(kind="use_wildcard"))
                  and not (language == "java" and r"\u" in source))
        if suggestions is not None and (language != "java" or guards):
            suggestions.extend(verify_recursion.parsed(root, language))
        if suggestions is not None and language == "go":
            suggestions.extend(verify_go_defer.inspect(root))
        flow = suggestions is not None and language in ("javascript", "typescript", "tsx")
        if flow:
            for check in (verify_js_async, verify_js_callbacks, verify_js_date, verify_js_lookup,
                          verify_js_numeric, verify_js_variants):
                suggestions.extend(check.inspect(root, language))
        if language == "javascript":
            return "Tree-sitter JS flow", []
        label = "Tree-sitter literal returns"
        if language == "php":
            label = "Tree-sitter integer guards"
        elif guards:
            label += " and integer guards"
        if flow and root.find(kind="call_expression"):
            label += " and JS flow"
        return label, list(_parsed(root, language, str(filename), guards))
    except (ImportError, OSError, SyntaxError, ValueError, RecursionError, OverflowError):
        return None
