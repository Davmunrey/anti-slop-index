# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Small, language-specific lexical checks. Never load a compiler or project code."""
from functools import lru_cache
from pathlib import PurePath
import re

_LANGUAGES = {
    "C": ".c .h", "C++": ".cc .cpp .cxx .hpp .hh .hxx", "C#": ".cs .csx",
    "Dart": ".dart", "Go": ".go", "Java": ".java", "Kotlin": ".kt .kts",
    "PHP": ".php .phtml", "Ruby": ".rb .rake", "Rust": ".rs", "Scala": ".scala .sc",
    "Shell": ".sh .bash", "SQL": ".sql", "Swift": ".swift",
}
_EXTENSIONS = {ext: name for name, exts in _LANGUAGES.items() for ext in exts.split()}
_NESTED = {"Kotlin", "Rust", "Scala", "Swift", "Dart", "SQL"}
_BLOCK = re.compile(r"/\*|\*/")


@lru_cache(maxsize=len(_LANGUAGES))
def _markers(language):
    """Recognize only the opening delimiter. Consume each region once."""
    parts = []
    if language not in {"Shell", "Ruby"}:
        parts.append(r"/\*")
        parts.append(r"--[^\n]*" if language == "SQL" else r"//[^\n]*")
    if language in {"Shell", "Ruby", "PHP", "SQL", "C", "C++", "C#"}:
        parts.append(r"#[^\n]*")
    if language == "Ruby":
        parts.append(r"^=begin\b[\s\S]*?(?:^=end\b|\Z)")
    if language in {"Shell", "Ruby", "PHP"}:
        prefix = {"Shell": r"<<-?[ \t]*", "Ruby": r"<<[~-]?", "PHP": r"<<<[ \t]*"}[language]
        parts.append("(?P<here>" + prefix + r"""['"]?(?P<tag>[a-zA-Z_]\w{0,63})['"]?)""")
    if language == "SQL":
        parts.append(r"(?P<dollar>\$(?:[a-zA-Z_]\w{0,62})?\$)")
    if language in {"C", "C++"}:
        parts.append(r'R"(?P<raw>[^\s()\\]{0,16})\(')
    if language == "Rust":
        parts.extend([r'r(?P<hash>#{1,255})"', r"'[a-zA-Z_]\w*\b(?!')"])
    if language in {"Java", "Kotlin", "Scala", "Swift", "Dart", "C#"}:
        parts.append('"""')
    if language == "Dart":
        parts.append("'''")
    parts.append(r"""['"`]|\\.""")
    return re.compile("|".join(parts), re.MULTILINE)


def _end(source, mark, language):
    opener = mark[0]
    start = mark.end()
    if opener == "/*":
        depth = 1
        for delimiter in _BLOCK.finditer(source, start):
            if delimiter[0] == "*/":
                depth -= 1
                if not depth:
                    return delimiter.end()
            elif language in _NESTED:
                depth += 1
        return len(source)
    if mark.lastgroup == "here":
        close = re.compile(r"^[ \t]*" + mark["tag"] + r";?[ \t]*$", re.MULTILINE).search(source, start)
        return close.end() if close else len(source)
    if mark.lastgroup == "raw":
        opener = ")" + mark["raw"] + '"'
    elif mark.lastgroup == "hash":
        opener = '"' + mark["hash"]
    elif mark.lastgroup != "dollar":
        if opener not in {"'", '"', "`", '"""', "'''"}:
            return start
        # A backslash is literal inside shell single quotes and Go raw strings.
        if (language, opener) not in {("Shell", "'"), ("Go", "`")}:
            for part in re.compile(r"\\[\s\S]|" + opener).finditer(source, start):
                if part[0] == opener:
                    return part.end()
            return len(source)
    stop = source.find(opener, start)
    return stop + len(opener) if stop >= 0 else len(source)


def _mask(source, language):
    """Preserve offsets. A comment counts as possible intent inside an empty block."""
    result = []
    start = 0
    markers = _markers(language)
    while mark := markers.search(source, start):
        result.append(source[start:mark.start()])
        start = _end(source, mark, language)
        result.append("\0" * (start - mark.start()))
    result.append(source[start:])
    return "".join(result)


# Restrict the tests to simple operands. Calls, field access, overloaded
# expressions and explicitly parenthesized assignments need a native analyzer.
_ASSIGN = re.compile(r"\bif\s*\(\s*\$?[a-zA-Z_]\w*\s*(?P<at>=)\s*(?:\$?[a-zA-Z_]\w*|[0-9]+)\s*\)")
_RETURNS = re.compile(
    r"\bif\b[^\n{};\0]{1,160}\{\s*return\s+(?P<value>\$?[a-zA-Z_]\w*|-?[0-9]+)(?:\s*;)?\s*\}"
    r"\s*else\s*\{\s*(?P<at>return)\s+(?P=value)(?:\s*;)?\s*\}"
)
_EMPTY = {
    "Go": re.compile(r"\bif\s{1,160}(?:[^\n{};\0]{1,160};\s*)?err\s*!=\s*nil\s*\{\s*\}"),
    "Rust": re.compile(r"\bif\s+let\s+Err\(\w+\)\s*=\s{0,160}[^\n{};\0]{1,160}\{\s*\}"),
    "Ruby": re.compile(r"(?m)^[ \t]*(?P<at>rescue)(?:[ \t]+[A-Z][\w:]*)?[ \t]*\n\s*end\b"),
}
_CATCH = re.compile(r"\bcatch\b(?:\s*\([^(){}\0]{1,160}\))?\s*\{\s*\}")
_NULL = re.compile(
    r"\b(?:WHERE|AND|OR|HAVING|ON|WHEN)\s+(?:\(+\s*)?(?:[a-z_]\w*\.)?[a-z_]\w*\s*(?P<at>=|<>|!=)\s*NULL\b", re.I
)
_SHELL = re.compile(
    r"(?:^|[;&|])[ \t]*(?:(?:if|elif|while|until)[ \t]+)?\[[ \t]+-n[ \t]+"
    r"(?P<at>\$(?:[a-zA-Z_]\w*|[0-9]|\{[a-zA-Z_]\w*\}))[ \t]+\]", re.M
)
_CONTROL = re.compile(
    r"(?P<head>\b(?:if|for|while|switch)\b[^;{}\n\0]{0,160})\{|"
    r"(?P<case>\bcase\s+(?P<value>-?[0-9]{1,16})\s*(?::|->))|[{}]"
)
_SWITCH = re.compile(r"switch\s*(?:[a-zA-Z_]\w*|\(\s*[a-zA-Z_]\w*\s*\))\s*")


def _blocks(code, language, source):
    """Track simple switches and flag the sixth level of control flow. Cap memory on malformed input."""
    depth = 0
    stack = []
    remaining = 4096
    # Java Unicode escapes can change comment and block boundaries before tokenization.
    switches = language == "Go" or (language == "Java" and r"\u" not in source)
    for token in _CONTROL.finditer(code):
        if token["case"]:
            cases = stack[-1][1] if stack else None
            if cases is not None and remaining:
                if token["value"] in cases:
                    yield "QUALITY001", token.start()
                cases.add(token["value"])
                remaining -= 1
        elif token[0] == "}":
            if stack:
                depth -= stack.pop()[0]
        else:
            if len(stack) >= 128:
                return
            head = token["head"]
            switch = switches and head and _SWITCH.fullmatch(head)
            stack.append((bool(head), set() if switch else None))
            depth += bool(head)
            if head and depth == 6:
                yield "QUALITY002", token.start()


_MESSAGES = {
    "QUALITY001": ("duplicate-switch-case", "This integer case already occurs in the same switch.",
                   "Remove the repeated case or correct its value. Test both intended paths."),
    "QUALITY002": ("deep-control-flow", "This control block sits inside five other control blocks.",
                   "Consider guard clauses or extract a named decision. Keep tests for early exits."),
    "QUALITY003": ("empty-error-handler", "The error path has an empty body.",
                   "Handle the failure, propagate it or document why ignoring it is safe."),
    "QUALITY004": ("condition-assignment", "This condition assigns a value before testing it.",
                   "Check whether you meant equality. If the assignment is intentional, move it before the test."),
    "QUALITY005": ("same-return", "Both branches return the same simple expression.",
                   "Check the expected result for each path. Preserve any side effects in the condition."),
    "QUALITY006": ("sql-null-comparison", "An ordinary comparison with NULL can discard matching rows.",
                   "Use IS NULL for equality or IS NOT NULL for inequality. Test a row with a missing value."),
    "QUALITY007": ("unquoted-shell-test", "An empty expansion can turn this length check into a true one-argument test.",
                   "Double-quote the expansion so the test receives one value, even when it is empty."),
}


def _patterns(language):
    if language == "SQL":
        yield "QUALITY006", _NULL
    elif language == "Shell":
        yield "QUALITY007", _SHELL
    else:
        if language not in {"C", "Scala"}:
            yield "QUALITY003", _EMPTY.get(language, _CATCH)
        if language in {"C", "C++", "Java", "C#", "PHP", "Ruby"}:
            yield "QUALITY004", _ASSIGN
        if language != "Ruby":
            yield "QUALITY005", _RETURNS


def inspect_quality(filename: str, source: str):
    """Emit the first occurrence of each rule. Only duplicate literal cases block a review."""
    language = _EXTENSIONS.get(PurePath(filename).suffix.lower())
    if not language:
        return None
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    code = _mask(source, language)
    positions = {}
    if language not in {"SQL", "Shell", "Ruby"}:
        for rule, pos in _blocks(code, language, source):
            positions.setdefault(rule, pos)
    for rule, pattern in _patterns(language):
        match = pattern.search(code)
        if match:
            positions[rule] = match.start("at") if "at" in match.groupdict() else match.start()
    findings, advice = [], []
    for rule, pos in sorted(positions.items(), key=lambda item: item[1]):
        name, problem, fix = _MESSAGES[rule]
        target = findings if rule == "QUALITY001" else advice
        target.append(dict(rule=rule, name=name, line=source.count("\n", 0, pos) + 1,
                           column=pos - source.rfind("\n", 0, pos), problem=problem, fix=fix, reference=None))
    return f"{language} lexical checks", findings, advice
