# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare literal returns with explicit primitive declarations, without loading a project."""
import ast
import os
from pathlib import PurePath
import re
import warnings

from .verify_calls import MAX_MODULE, _bindings

# A finding names only a known type and a category, never the literal or source.
_NUMBER, _TEXT, _BOOL, _BYTES = "a number", "a string", "a boolean", "bytes"


def _issue(line, column, expected, actual):
    return dict(rule="TYPE001", line=line, column=column, reference=None,
                problem=f"The function declares a return type of {expected} but returns {actual} here.",
                fix=f"Return a value of type {expected}. If the contract changed, update the declaration and callers.")


_PYTHON = {"int": _NUMBER, "float": _NUMBER, "complex": _NUMBER, "str": _TEXT, "bool": _BOOL, "bytes": _BYTES}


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
        inferred[result.value] = binding.value


def _python(source):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(source)
    bindings = _bindings(tree)
    lines = source.split("\n")
    inferred = {}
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
                _remember_return(node.body, inferred)
        if expected and isinstance(node, ast.Return):
            value = node.value
            literal = inferred.get(value, value)
            if not isinstance(literal, ast.Constant):
                continue
            actual = _PYTHON.get(type(literal.value).__name__)
            # bool is assignable to int and its wider numeric types in Python.
            if actual and actual != _PYTHON[expected] and not (actual == _BOOL and _PYTHON[expected] == _NUMBER):
                prefix = lines[value.lineno - 1].encode("utf-8")[:value.col_offset]
                yield _issue(value.lineno, len(prefix.decode("utf-8")) + 1, expected, actual)
        stack.extend((child, expected) for child in reversed(list(ast.iter_child_nodes(node))))


_SUFFIX = {".ts": "typescript", ".tsx": "tsx", ".mts": "typescript", ".cts": "typescript",
           ".c": "c", ".h": "c", ".go": "go", ".java": "java", ".cs": "csharp", ".rs": "rust",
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


def _parsed(root, language):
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
        for value, actual in _values(body, language):
            # C and C++ allow implicit scalar conversions. Go can shadow true and false.
            if actual == types[expected] or (language in ("c", "cpp") and actual != _TEXT):
                continue
            if language == "go" and actual == _BOOL:
                continue
            start = value.range().start
            yield _issue(start.line + 1, start.column + 1, expected, actual)


def inspect_types(filename, source):
    """Return a label and findings when a parser ran. This is not a full type check."""
    suffix = PurePath(filename).suffix.lower()
    language = _SUFFIX.get(suffix)
    if len(source.encode("utf-8")) > MAX_MODULE:
        return None
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    try:
        if suffix == ".py":
            return "Python literal returns", list(_python(source))
        if not language or os.environ.get("ANTI_SLOP_AST") != "1":
            return None
        if language in ("c", "cpp", "csharp") and re.search(r"(?m)^[ \t]*#[ \t]*(?:if|define|undef)", source):
            return None  # The reviewed build's preprocessing environment is unknown.
        from ast_grep_py import SgRoot
        root = SgRoot(source, language).root()
        if root.find(kind="ERROR"):
            return None
        return "Tree-sitter literal returns", list(_parsed(root, language))
    except (ImportError, OSError, SyntaxError, ValueError, RecursionError, OverflowError):
        return None
