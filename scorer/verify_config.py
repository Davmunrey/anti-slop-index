# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Strict JSON checks, TOML parsing where available and limited YAML layout checks."""
import io
import json
import math
import re
import sys

from . import verify_kubernetes

if sys.version_info >= (3, 11):
    import tomllib
else:
    tomllib = None

_LIMIT = 100
# After parsing, use the decoder to skip whole strings, including escaped quotes.
_TOKEN = re.compile(r'["{}]|NaN|-?Infinity|-?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?')
_COLON = re.compile(r"\s*:")
_BLOCK = re.compile(r"(?:^|[:?-]\s+)[|>](?:[1-9][+-]?|[+-][1-9]?)?\s*(?:#.*)?$")
_EXTRA_COLON = re.compile(r"(?:- +)*[\w.-]+: +[\w./-]+(?: +[\w./-]+)*:(?=\s|$)")


def _issue(rule, line, column, problem, fix):
    return dict(rule=rule, name=rule, line=line, column=column,
                problem=problem, fix=fix, reference=None)


def _location(source, pos, first=1):
    return first + source.count("\n", 0, pos), pos - source.rfind("\n", 0, pos)


def _json(source, first):
    """Report one issue per document. The standard parser accepts duplicate keys and NaN."""
    try:
        # Keep large integers as strings to avoid expensive arbitrary precision conversion.
        json.loads(source, parse_int=str, parse_float=str, parse_constant=str)
    except json.JSONDecodeError as error:
        return _issue("json-invalid-syntax", first + error.lineno - 1, error.colno,
                      "Invalid JSON syntax.", "Check quotes, separators and brackets near this position.")
    except RecursionError:
        return _issue("json-nesting", first, 1, "The JSON is too deeply nested to check.",
                      "Reduce the number of nested objects or arrays.")

    # object_pairs_hook loses source positions. Walk only the tokens needed for
    # these extra checks, keeping separate key sets for nested objects.
    objects = []
    pos = 0
    decoder = json.JSONDecoder()
    while match := _TOKEN.search(source, pos):
        lexeme = match[0]
        pos = match.end()
        if lexeme == "{":
            objects.append(set())
        elif lexeme == "}":
            objects.pop()
        elif lexeme == '"':
            value, pos = decoder.raw_decode(source, match.start())
            if _COLON.match(source, pos):
                if value in objects[-1]:
                    return _issue("json-duplicate-key", *_location(source, match.start(), first),
                                  "A JSON object repeats a key. A reader can silently discard an earlier value.",
                                  "Keep one value for each key in this object.")
                objects[-1].add(value)
        elif not lexeme.lstrip("-").isdigit() and not math.isfinite(float(lexeme)):
            return _issue("json-nonfinite-number", *_location(source, match.start(), first),
                          "A number is not finite in the JSON reader.",
                          "Use a finite number or encode the value as a string.")
    return None


def _toml(source):
    try:
        tomllib.loads(source)
    except tomllib.TOMLDecodeError as error:
        # Python 3.11–3.13 only include coordinates in the message. Keep no excerpt.
        location = re.search(r"\(at line (\d+), column (\d+)\)$", str(error))
        line, column = map(int, location.groups()) if location else _location(source, len(source))
        return [_issue("toml-invalid-syntax", line, column, "Invalid TOML syntax.",
                       "Check key assignments, table headers and quoting near this position.")]
    except (ValueError, OverflowError):
        return [_issue("toml-value-limit", 1, 1, "A TOML value exceeded the reader's limits.",
                       "Check the range and length of numeric values.")]
    except RecursionError:
        return [_issue("toml-nesting", 1, 1, "The TOML is too deeply nested to check.",
                       "Reduce the number of nested tables or arrays.")]
    return []


def _basic(source, yaml):
    """Check only unambiguous layout mistakes. Leave scalar content to a full parser."""
    block = body_indent = multiline = None
    issues = []
    for number, line in enumerate(io.StringIO(source), 1):
        content = line.lstrip(" ")
        indent = len(line) - len(content)
        if not content.strip() or content.startswith("#"):
            continue
        if yaml:
            if block is not None and indent > block and (body_indent is None or indent >= body_indent):
                if body_indent is None:
                    body_indent = indent
                continue
            block = indent if _BLOCK.search(content) else None
            body_indent = None
            if content.startswith("\t"):
                issues.append(_issue("yaml-tab-indent", number, indent + 1,
                                     "A tab appears in YAML indentation.",
                                     "Indent with spaces and check the file with a YAML parser."))
            elif extra := _EXTRA_COLON.match(content):
                issues.append(_issue("yaml-extra-colon", number, indent + extra.end(),
                                     "A plain mapping value contains another colon followed by space.",
                                     "Quote the value or move the nested key to an indented line."))
        elif multiline:
            if multiline in content:
                multiline = None
        elif re.match(r"[\w.-]+\s*=\s*(?:#.*)?$", content):
            issues.append(_issue("toml-missing-value", number, line.index("=") + 2,
                                 "A TOML assignment has no value.", "Supply a value after the equals sign."))
        elif opening := re.match(r"""[^#]*?=\s*('{3}|"{3})""", content):
            if opening[1] not in content[opening.end():]:
                multiline = opening[1]
        elif re.match(r"\[{1,2}[A-Za-z_][\w.-]*\s*$", content):
            issues.append(_issue("toml-table-header", number, indent + 1,
                                 "A possible TOML table header has no closing bracket.",
                                 "Check the header with a TOML parser."))
        if len(issues) >= _LIMIT:
            break
    return issues


def inspect_config(source: str, suffix: str):
    """Return a tool label and up to 100 findings, or None for an unknown suffix."""
    suffix = suffix.lower()
    if suffix == ".json":
        issue = _json(source, 1)
        return "json", [issue] if issue else []
    if suffix in (".jsonl", ".ndjson"):
        issues = []
        for number, record in enumerate(io.StringIO(source), 1):
            issue = _json(record.rstrip("\r\n"), number)
            if issue:
                issues.append(issue)
                if len(issues) >= _LIMIT:
                    break
        return "json-lines", issues
    if suffix == ".toml":
        return ("tomllib", _toml(source)) if tomllib else ("toml-basic", _basic(source, False))
    if suffix in (".yaml", ".yml", ".cff"):
        issues = _basic(source, True)
        if not issues and suffix != ".cff" and (conflict := verify_kubernetes.conflict(source)):
            line, column, problem = conflict
            issues.append(_issue("kubernetes-selector-mismatch", line, column,
                                 problem + " Kubernetes rejects a Deployment whose selector does not match its Pods.",
                                 "Check the intended labels. Restore the selector or align the Pod template, "
                                 "then validate the rendered manifest."))
        return "yaml-basic", issues
    return None
