# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Predict small numeric arrow expressions using a closed grammar for JS and TS."""
import math
import operator
import re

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
    r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?|=>|===|!==|<=|>=|\+\+|--|/(?![/*])|[,?:;(){}=*%<>+-]", re.DOTALL)
# Higher numbers bind more tightly. All binary operators associate to the left.
_BINARY = {
    "===": (1, operator.eq), "!==": (1, operator.ne),
    "<": (2, operator.lt), "<=": (2, operator.le), ">": (2, operator.gt), ">=": (2, operator.ge),
    "+": (3, operator.add), "-": (3, operator.sub),
    "*": (4, operator.mul), "/": (4, operator.truediv), "%": (4, math.fmod),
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


class _Parser:
    def __init__(self, source, typed):
        self.source = source
        self.typed = typed
        self.tokens = _tokens(source)
        self.index = 0
        self.values = {}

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

    def require_same_line(self):
        # Inspect the original gap. A multiline comment can hide a line break.
        lexeme, start = self.tokens[self.index - 1]
        if "\n" in self.source[start + len(lexeme):self.tokens[self.index][1]]:
            raise ValueError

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

    def expression(self, minimum=1, depth=0, evaluate=True):
        if depth > 32:
            raise ValueError
        lexeme = self.take()
        if lexeme == "(":
            left = self.expression(1, depth + 1, evaluate)
            self.take(")")
        elif lexeme in ("+", "-"):
            left = self.expression(5, depth + 1, evaluate)
            if type(left) is bool:
                raise ValueError
            if lexeme == "-" and left is not None:
                left = -left
        elif lexeme[0].isdigit():
            left = _safe(float(lexeme))
        elif lexeme in ("true", "false"):
            left = lexeme == "true"
        elif lexeme in self.values:
            left = self.values[lexeme]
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
            self.take()
            right = self.expression(strength + 1, depth + 1, evaluate)
            # Other declarations are syntax-checked without substituting fake inputs.
            if left is None or right is None:
                left = None
                continue
            if ((type(left) is bool or type(right) is bool)
                    and (strength != 1 or type(left) is not type(right))):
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

    def body(self):
        block = self.accept("{")
        if block:
            self.take("return")
            # A line break here ends the return before its expression.
            self.require_same_line()
        offset = self.tokens[self.index][1]
        value = self.expression()
        if block:
            self.accept(";")
            self.take("}")
        return value, offset

    def predict(self, function, args):
        result = None
        names = set()
        while self.peek():
            self.accept("export")
            self.take("const")
            name = self.name()
            if name in names:
                raise ValueError
            names.add(name)
            self.take("=")
            params, output = self.parameters()
            self.require_same_line()
            self.take("=>")
            self.values = dict.fromkeys(params)
            if name == function:
                if len(params) != len(args):
                    raise ValueError
                for i, (param, kind) in enumerate(params.items()):
                    arg = args[i]
                    if kind and (kind == "boolean") != (type(arg) is bool):
                        raise ValueError
                    self.values[param] = arg if type(arg) is bool else float(arg)
            value, offset = self.body()
            if name == function:
                if output and (output == "boolean") != (type(value) is bool):
                    raise ValueError
                if type(value) is float and value.is_integer():
                    value = int(value)
                line = self.source.count("\n", 0, offset) + 1
                result = value, line, offset - self.source.rfind("\n", 0, offset)
            if not self.accept(";") and self.peek():
                raise ValueError
        if result is None:
            raise ValueError
        return result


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
