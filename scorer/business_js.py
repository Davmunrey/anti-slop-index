# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Predict small numeric and Boolean functions using a closed grammar for JS and TS."""
from __future__ import annotations

import math
import operator
import re
from typing import NamedTuple

_MAX_INTEGER = 2 ** 53 - 1
_IDENTIFIER = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")
_RESERVED = {
    "arguments", "await", "break", "case", "catch", "class", "const", "continue", "debugger",
    "default", "delete", "do", "else", "enum", "eval", "export", "extends", "false", "finally",
    "for", "function", "if", "implements", "import", "in", "instanceof", "interface", "let",
    "new", "null", "package", "private", "protected", "public", "return", "static", "super",
    "switch", "this", "throw", "true", "try", "typeof", "var", "void", "while", "with", "yield",
}
_TOKEN = re.compile(
    r"[ \t\n]+|//[^\n]*|/\*.*?\*/|[A-Za-z_$][A-Za-z0-9_$]*|"
    r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?|=>|===|!==|&&|\|\||<=|>=|\+\+|--|/(?![/*])|[.,?:;(){}=!*%<>+-]", re.DOTALL)
# Higher numbers bind more tightly. All binary operators associate to the left.
_BINARY = {
    "||": (1, None), "&&": (2, None),
    "===": (3, operator.eq), "!==": (3, operator.ne),
    "<": (4, operator.lt), "<=": (4, operator.le), ">": (4, operator.gt), ">=": (4, operator.ge),
    "+": (5, operator.add), "-": (5, operator.sub),
    "*": (6, operator.mul), "/": (6, operator.truediv), "%": (6, math.fmod),
}


def _tokens(source):
    cursor = 0
    tokens = []
    while cursor < len(source):
        match = _TOKEN.match(source, cursor)
        if not match:
            raise ValueError
        text = match[0]
        if not text.isspace() and not text.startswith(("//", "/*")):
            if len(tokens) >= 2048 or len(text) > 96:
                raise ValueError
            tokens.append((text, cursor))
        cursor = match.end()
    tokens.append(("", cursor))
    return tokens


def _safe(value):
    if not math.isfinite(value) or abs(value) > _MAX_INTEGER:
        raise ValueError
    return value


def _round(value):
    # JS breaks ties toward positive infinity. Adding 0.5 before flooring
    # would round the representable value just below 0.5 up to one.
    whole = math.floor(value)
    return whole + (value - whole >= 0.5)


_UNARY_MATH = {"Math.round": _round, "Math.floor": math.floor, "Math.ceil": math.ceil,
               "Math.trunc": math.trunc, "Math.abs": abs}
_EXTREMA = {"Math.min": min, "Math.max": max}


class _Function(NamedTuple):
    params: dict[str, str | None]
    output: str | None
    start: int
    calls: list[tuple[str, int]]


class _Parser:
    def __init__(self, source, typed):
        self.source = source
        self.typed = typed
        self.tokens = _tokens(source)
        self.index = 0
        self.values = {}
        self.functions = {}
        self.calls = None

    def peek(self):
        return self.tokens[self.index][0]

    def take(self, expected=None):
        value = self.peek()
        if not value or (expected is not None and value != expected):
            raise ValueError
        self.index += 1
        return value

    def accept(self, expected):
        if self.peek() != expected:
            return False
        self.index += 1
        return True

    def line_break(self):
        # Inspect the original gap. A multiline comment can hide a line break.
        lexeme, start = self.tokens[self.index - 1]
        return "\n" in self.source[start + len(lexeme):self.tokens[self.index][1]]

    def name(self):
        name = self.take()
        if not _IDENTIFIER.fullmatch(name) or name in _RESERVED:
            raise ValueError
        return name

    def annotation(self):
        if self.accept(":"):
            kind = self.take()
            if not self.typed or kind not in ("number", "boolean"):
                raise ValueError
            return kind
        return None

    def parameters(self):
        if not self.accept("("):
            return {self.name(): None}, None
        params = {}
        while self.peek() != ")":
            name = self.name()
            if name in params or len(params) >= 32:
                raise ValueError
            params[name] = self.annotation()
            if not self.accept(","):
                break
        self.take(")")
        return params, self.annotation()

    def call(self, name, depth, evaluate):
        self.take("(")
        args = []
        while self.peek() != ")":
            if len(args) >= 32:
                raise ValueError
            args.append(self.expression(1, depth + 1, evaluate))
            if not self.accept(","):
                break
        self.take(")")
        if self.calls is not None:
            self.calls.append((name, len(args)))
        if name.startswith("Math."):
            if not args or (name not in _EXTREMA and (name not in _UNARY_MATH or len(args) != 1)):
                raise ValueError
            if not evaluate:
                return None
            if any(type(arg) is bool for arg in args):
                raise ValueError
            # Keep JS number arithmetic after a rounding operation.
            return float(_EXTREMA[name](args) if name in _EXTREMA else _UNARY_MATH[name](args[0]))
        if evaluate:
            return self.invoke(name, args)[0]
        return None

    def expression(self, minimum=1, depth=0, evaluate=True):
        if depth > 32:
            raise ValueError
        lexeme = self.take()
        if lexeme == "(":
            left = self.expression(1, depth + 1, evaluate)
            self.take(")")
        elif lexeme == "!":
            # Only finite numbers and Booleans can reach this operator.
            operand = self.expression(7, depth + 1, evaluate)
            left = not operand if evaluate else None
        elif lexeme in ("+", "-"):
            left = self.expression(7, depth + 1, evaluate)
            if type(left) is bool:
                raise ValueError
            if lexeme == "-" and left is not None:
                left = -left
        elif lexeme[0].isdigit():
            left = _safe(float(lexeme))
        elif lexeme in ("true", "false"):
            left = lexeme == "true"
        elif lexeme in self.values:
            # A parameter shadows any same-named function. Its value is never callable.
            left = self.values[lexeme]
        elif lexeme == "Math" and self.accept("."):
            left = self.call("Math." + self.name(), depth, evaluate)
        elif self.peek() == "(" and _IDENTIFIER.fullmatch(lexeme) and lexeme not in _RESERVED:
            left = self.call(lexeme, depth, evaluate)
        else:
            raise ValueError

        # A skipped arm still consumes the same grammar and depth budget.
        # None keeps arithmetic dormant, including inside nested conditions.
        if not evaluate:
            left = None
        while self.peek() in _BINARY:
            strength, operation = _BINARY[self.peek()]
            if strength < minimum:
                break
            symbol = self.take()
            if symbol in ("||", "&&"):
                # Finite numbers and Booleans have the same truthiness here as
                # in JS. Logical operators return the chosen operand unchanged.
                use_right = evaluate and bool(left) == (symbol == "&&")
                right = self.expression(strength + 1, depth + 1, use_right)
                if use_right:
                    left = right
                continue
            right = self.expression(strength + 1, depth + 1, evaluate)
            if not evaluate:
                continue
            if ((type(left) is bool or type(right) is bool)
                    and (symbol not in ("===", "!==") or type(left) is not type(right))):
                raise ValueError
            left = _safe(operation(left, right))

        # The conditional binds below every binary operator. Both arms can
        # contain another conditional, with each ':' closing its nearest '?'.
        if minimum == 1 and self.accept("?"):
            if left is not None and type(left) is not bool:
                raise ValueError
            yes = self.expression(1, depth + 1, left is True)
            self.take(":")
            no = self.expression(1, depth + 1, left is False)
            return yes if left is True else no
        return left

    def returned(self, evaluate):
        self.take("return")
        if self.line_break():
            raise ValueError
        offset = self.tokens[self.index][1]
        value = self.expression(evaluate=evaluate)
        if not self.accept(";") and self.peek() != "}" and not self.line_break():
            raise ValueError
        return value, offset

    def constants(self, evaluate):
        # A declaration is visible only after its initializer. The first
        # pass records all local names, even on paths skipped at runtime.
        while self.accept("const"):
            while True:
                name = self.name()
                if name in self.values or name == "Math":
                    raise ValueError
                if self.calls is not None:
                    if len(self.bindings) >= 32:
                        raise ValueError
                    self.bindings.append(name)
                kind = self.annotation()
                self.take("=")
                value = self.expression(evaluate=evaluate)
                if evaluate and kind and (kind == "boolean") != (type(value) is bool):
                    raise ValueError
                self.values[name] = value
                if not self.accept(","):
                    break
            if not self.accept(";") and not self.line_break():
                raise ValueError

    def branch(self, evaluate):
        if not self.accept("{"):
            return self.returned(evaluate)
        outer = self.values
        self.values = outer.copy()
        self.constants(evaluate)
        result = self.returned(evaluate)
        self.take("}")
        self.values = outer
        return result

    def body(self, evaluate):
        if not self.accept("{"):
            offset = self.tokens[self.index][1]
            return self.expression(evaluate=evaluate), offset
        # Parse every guard and the fallback. Only the first taken return
        # supplies a value and a location, even when it returns false or 0.
        selected = None
        guards = 0
        otherwise = False
        while True:
            active = evaluate and selected is None
            if not otherwise:
                self.constants(active)
            if not self.accept("if"):
                break
            guards += 1
            if guards > 32:
                raise ValueError
            self.take("(")
            guard = self.expression(evaluate=active)
            self.take(")")
            if active and type(guard) is not bool:
                raise ValueError
            early = self.branch(guard is True)
            if guard is True:
                selected = early
            # An else-if is another guard. Only the final else can wrap
            # the fallback in braces.
            otherwise = self.accept("else")
        fallback = (self.branch if otherwise else self.returned)(evaluate and selected is None)
        self.take("}")
        return selected if selected is not None else fallback

    def declarations(self):
        # Parse every body first, including unselected paths. Record token
        # positions so a later declaration can supply an earlier helper call.
        while self.peek():
            self.accept("export")
            named = self.accept("function")
            if not named:
                self.take("const")
            name = self.name()
            if name in self.functions:
                raise ValueError
            if named:
                if self.peek() != "(":
                    raise ValueError
            else:
                self.take("=")
            params, output = self.parameters()
            if named:
                if self.peek() != "{":
                    raise ValueError
            else:
                if self.line_break():
                    raise ValueError
                self.take("=>")
            self.values = dict.fromkeys(params)
            self.calls = []
            self.bindings = []
            self.functions[name] = _Function(params, output, self.index, self.calls)
            self.body(False)
            # A later local can shadow an earlier helper call throughout
            # its block. Decline ambiguous bindings instead of calling it.
            if any(target in self.bindings for target, _ in self.calls):
                raise ValueError
            if not self.accept(";") and not named and self.peek() and not self.line_break():
                raise ValueError
        self.calls = None
        # One level of direct calls only. No recursion, indirect calls or
        # unresolved names, even in a short-circuited branch.
        for fn in self.functions.values():
            if len(fn.calls) > 32:
                raise ValueError
            for name, arity in fn.calls:
                if name.startswith("Math."):
                    # Check after reading the entire module, including later declarations.
                    if "Math" in self.functions:
                        raise ValueError
                    continue
                helper = self.functions.get(name)
                if (helper is None or len(helper.params) != arity
                        or any(not callee.startswith("Math.") for callee, _ in helper.calls)):
                    raise ValueError

    def invoke(self, name, args):
        fn = self.functions[name]
        if len(fn.params) != len(args):
            raise ValueError
        previous = self.index, self.values
        self.index, self.values = fn.start, {}
        for i, (param, kind) in enumerate(fn.params.items()):
            arg = args[i]
            if kind and (kind == "boolean") != (type(arg) is bool):
                raise ValueError
            self.values[param] = arg if type(arg) is bool else float(arg)
        value, offset = self.body(True)
        self.index, self.values = previous
        if fn.output and (fn.output == "boolean") != (type(value) is bool):
            raise ValueError
        return value, offset

    def predict(self, function, args):
        self.declarations()
        if function not in self.functions:
            raise ValueError
        value, offset = self.invoke(function, args)
        if type(value) is float and value.is_integer():
            value = int(value)
        line = self.source.count("\n", 0, offset) + 1
        return value, line, offset - self.source.rfind("\n", 0, offset)


def predict(source: str, function: str, args: list, *, typed=True):
    """Return a value and one-based expression coordinates, or decline the example."""
    try:
        if (type(source) is not str or len(source) > 128 * 1024 or len(source.encode()) > 128 * 1024
                or type(function) is not str or type(args) is not list or len(args) > 32
                or any(type(a) is not bool and (type(a) is not int or abs(a) > 10 ** 9) for a in args)):
            raise ValueError
        source = source.replace("\r\n", "\n").replace("\r", "\n").replace("\u2028", "\n").replace("\u2029", "\n")
        return _Parser(source, typed).predict(function, args)
    except (ValueError, ArithmeticError):
        raise ValueError("Cannot predict this JavaScript or TypeScript expression.") from None
