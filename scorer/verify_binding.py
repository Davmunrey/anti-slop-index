# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check explicit calls against Python parameter lists without evaluating defaults."""
import ast
from typing import NamedTuple, Optional


class Signature(NamedTuple):
    positions: dict[str, int]
    positional_only: int
    required: int
    keyword_only: dict[str, bool]
    required_keywords: int
    varargs: bool
    varkw: bool


def signature(args: ast.arguments) -> Signature:
    """Keep names and binding constraints. Discard annotations and default expressions."""
    positions = {arg.arg: i for i, arg in enumerate(args.posonlyargs + args.args)}
    # A missing default is None in the AST. An explicit None is an ast.Constant.
    keyword_only = {arg.arg: args.kw_defaults[i] is None for i, arg in enumerate(args.kwonlyargs)}
    return Signature(positions, len(args.posonlyargs), len(positions) - len(args.defaults),
                     keyword_only, sum(keyword_only.values()), args.vararg is not None, args.kwarg is not None)


def mismatch(sig: Signature, positional: int, keywords: tuple[str, ...]) -> Optional[tuple[str, str, str]]:
    """Return one definite binding failure. The caller excludes unpacked argument lists."""
    if positional > len(sig.positions) and not sig.varargs:
        return ("PY-CALL001", "The call passes too many positional arguments.",
                "Remove the extra values or pass keyword-only arguments by name.")
    duplicate = ("PY-CALL004", "The call supplies an argument twice.",
                 "Keep a single value for each parameter. Check both positional and named arguments.")
    if len(set(keywords)) != len(keywords):
        return duplicate

    # Work per call scales with the supplied keywords, even for large signatures.
    missing = max(0, sig.required - positional)
    missing_keywords = sig.required_keywords
    for key in keywords:
        index = sig.positions.get(key)
        if index is not None:
            if index < sig.positional_only:
                # With **kwargs this name goes into the extra mapping and leaves the slot alone.
                if sig.varkw:
                    continue
                return ("PY-CALL003", "A positional-only argument was passed by name.",
                        "Pass the value in its declared position before the slash.")
            if index < positional:
                return duplicate
            if index < sig.required:
                missing -= 1
        elif key in sig.keyword_only:
            if sig.keyword_only[key]:
                missing_keywords -= 1
        elif not sig.varkw:
            return ("PY-CALL005", "The function does not accept a keyword in this call.",
                    "Compare the keyword with the current parameter names and update the call.")

    if missing:
        return ("PY-CALL002", "A required argument is missing.",
                "Supply the missing value in the order or form declared by the function.")
    if missing_keywords:
        return ("PY-CALL002", "A required keyword-only argument is missing.",
                "Pass the required keyword-only value by name.")
    return None
