# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Describe evidence from one bounded unified diff. Never copy source into a review."""
from collections import Counter
from pathlib import PurePosixPath
import re
from typing import Optional

MAX_PATCH = 64 * 1024
MAX_LINES = 2048
MAX_SECTIONS = 32
_HUNK = re.compile(r"@@ -([0-9]{1,9})(?:,([0-9]{1,9}))? \+([0-9]{1,9})(?:,([0-9]{1,9}))? @@.*")
_CODE = frozenset((".py .pyi .js .jsx .cjs .mjs .ts .tsx .mts .cts .java .kt .cs .swift .c .h .cc .cpp "
                   ".hpp .go .php .rs .rb .scala .dart .vue .svelte").split())
_TEST_FILE = re.compile(r"(?:^|/)(?:tests?|__tests__)/|(?:^|/)test_|[._](?:test|spec)\.")
# Import paths suggest candidates. A JS or TS test- basename can also be a
# helper such as test-utils.ts, so preserve code explanations without assertions.
_TEST = re.compile(_TEST_FILE.pattern + r"|(?:^|/)test-[^/]+\.(?:[jt]sx?|[cm][jt]s)\Z")
_ASSERT = re.compile(r"(?:assert\b|(?:self\.)?assert[A-Z]\w*\(|expect\()")
# Only count a parenthesized const initializer (group 2) when an arrow follows it.
_SIGNATURE = re.compile(
    r"(?:(?:export )?(?:async )?(?:def|function) ([\w$]+)\s*|(?:export )?const ([\w$]+)\s*=\s*)"
    r"\(([^(){}\[\]<>\x22'`]{0,400})\)(?(2)(?:\s*:\s*[\w.$]+)?\s*=>)")
_EXPR = re.compile(
    r"((?:return\s+|(?:if|while)\b\s*|(?:(?:let|const|var) )?[\w.$]+\s*=\s*)?\(?)"
    r"([\w.$]+)\s*(>=|<=|>|<|\+|-|\*|/)\s*([\w.$]+)(\)?\s*[:;{]?)")
_MATH = {"+": "addition", "-": "subtraction", "*": "multiplication", "/": "division"}
_BOUNDARY = "Test one value below the threshold, one at it and one above it."
_CALLERS = "Check existing calls against the new signature, including callers outside the diff."
_MERGE_SUMMARY = "A direct assignment replaces a nested object merge."
_JS_NAME = r"[A-Za-z_$][\w$]*"
_JS_TARGET = rf"({_JS_NAME})(\.{_JS_NAME}|\[{_JS_NAME}\])\s*=\s*"
_DIRECT = re.compile(_JS_TARGET + rf"({_JS_NAME})\2;?")
_MERGE = re.compile(_JS_TARGET + r"\{\s*\.\.\.\1\2\s*,\s*\.\.\.(" + _JS_NAME + r")\2\s*(?:,\s*)?\};?")
_GUARDED = re.compile(r"if\s*\([^{};`]{1,1024}\)\s*\{\n(.+)\n\}\s*else\s*\{\n([^\n]+)\n\}", re.S)
_ACTION = {"added": "Added", "removed": "Removed", "renamed": "Renamed", "copied": "Copied"}

# Anchor each pattern at a statement. A call site is evidence of syntax, not execution.
_VALUE = r"(?:(?:return|with)\s+|(?:(?:const|let|var)\s+)?[\w.$]+\s*=\s*)?(?:await\s+)?"
_SQL_CALL = _VALUE + r"(?:cursor|cur|db|conn|connection|pool|client)\.(?:execute(?:many)?|query|run)\(\s*['\x22\x60]\s*"
_SCHEMA = r"(?i:(?:CREATE|ALTER|DROP)\s+(?:UNIQUE\s+)?(?:TABLE|INDEX|VIEW)\b)"
_WRITE = r"(?i:(?:INSERT\s+INTO|DELETE\s+FROM|UPDATE)\s+\S)"
# Pair each suggested check with a reason. Keep the serialized change records
# stable and never copy text from the patch into the explanation.
_GUIDANCE = {
    "access condition": ("Test allowed, denied and signed-out requests separately.",
                         "The condition can change who gets access to the operation."),
    "subprocess call": ("Check the argument list and simulate a nonzero exit and a timeout.",
                        "A failed child process can leave its caller waiting or using incomplete output."),
    "schema statement": ("Apply the migration to a populated copy and verify rollback.",
                         "Existing rows can violate a new constraint even when an empty database works."),
    "SQL write statement": ("Check affected rows with two accounts and verify rollback on failure.",
                            "A write can affect another account or leave a partial update."),
    "HTTP request call": ("Mock the destination, inspect the outgoing data and test a timeout.",
                          "A request can send data to the wrong service or stall its caller."),
    "file write call": ("Test an existing file and a read-only destination in a temporary directory.",
                        "A write can overwrite existing data or fail under restricted permissions."),
    "environment lookup": ("Test missing and empty values and check that logs omit secrets.",
                           "A missing setting and an empty value can select different defaults."),
    "authentication header field": ("Check which destinations receive credentials and inspect redacted logs.",
                                    "A header can expose credentials to a recipient or a log reader."),
    "file read call": ("Test missing and oversized files and confirm which paths are allowed.",
                       "A missing or unusually large input can interrupt processing."),
    "lookup table URL": ("Confirm each destination and which credentials it may receive.",
                         "An unchanged lookup key can now direct requests to a different service."),
    "missing-value check": ("Test a missing value, zero, an empty string and a populated value.",
                            "A default can replace a valid value if missing and empty inputs follow the same path."),
    "numeric guard": ("Check one value below, at and above the boundary.",
                      "A value at the boundary can take a different path from its neighbors."),
    "truth test": ("Test the true and false paths and check the effects on each.",
                   "A changed branch can skip work or run it when a value is empty."),
    "nested merge": ("Ask whether a partial update should keep other fields. Change one of two fields and check the other.",
                     "Replacing the nested object can discard fields omitted from the update."),
    "arithmetic": ("Check a nonzero example against an independently calculated result.",
                   "The same inputs can give a different result even when the code still runs."),
    "assertions": ("Verify that the test fails on the regression and passes with the fix.",
                   "An extra assertion can pass even when the original defect is present."),
    "declarations": ("Verify affected callers and run the relevant tests.",
                     "Existing callers may still depend on the previous implementation."),
    "a GitHub Actions workflow": ("Check triggers, token permissions and which revision the jobs run.",
                                  "A job can run on a different event or with different permissions."),
    "a database script": ("Test on a copy with existing rows and verify rollback.",
                          "A change that works on an empty database can fail on existing data."),
    "a test file": ("Run the affected tests before and after the change.",
                    "Changing a test can change which regressions it detects."),
    "documentation": ("Follow the changed instructions and verify links.",
                      "Readers can follow a broken link or run a command that no longer works."),
    "configuration or data": ("Validate the schema and compare the effective settings.",
                              "Valid syntax can still select unintended defaults."),
    "a source file": ("Compare the affected behavior on a normal input and a failing one.",
                      "Static checks can miss changes to results or error handling."),
    "a file": ("Inspect both revisions with the native viewer or validator.",
               "A file can pass basic checks and still fail to open in its intended application."),
    "mode": ("Check how the file is invoked in a fresh checkout.",
             "The executable bit controls whether a script can run directly."),
    "removed test": ("Confirm the behavior is still tested elsewhere.",
                     "A regression may go unnoticed if this was the only test for that behavior."),
    "removed": ("Check remaining imports, links and references to the deleted path.",
                "Imports and links that still use this path can break."),
    "renamed": ("Check imports and links that still point to the former path.",
                "Some callers may still look for the file under its old name."),
}
_CHECK = {key: pair[0] for key, pair in _GUIDANCE.items()}
_REASON = dict(_GUIDANCE.values())


def why(change: dict) -> str:
    """Explain a known check using only fixed wording, even for an unfamiliar report."""
    check = change.get("check")
    summary = change.get("summary")
    if check == _BOUNDARY:
        if summary == "A comparison reverses direction.":
            return "Values on opposite sides of the threshold can now swap outcomes."
        if summary == "A comparison uses a different numeric threshold.":
            return "Values between the old and new thresholds can change outcome."
        if summary in ("A comparison now includes equality.", "A comparison now excludes equality."):
            return "A value at the exact threshold can now take a different branch."
    if check == _CALLERS:
        if summary == "A function now requires keywords for some parameters.":
            return "Existing positional calls can raise TypeError."
        return "Existing callers can pass the wrong arguments or bind values to different parameters."
    if check == _CHECK["assertions"] and summary == "The patch has fewer assertion lines.":
        return "A regression may slip through if the remaining assertions omit that case."
    return _REASON.get(check, "") if isinstance(check, str) else ""


def _pattern(pattern, label):
    return re.compile(pattern), label, _CHECK[label]


_SQL = (_pattern(_SCHEMA, "schema statement"), _pattern(_WRITE, "SQL write statement"))


def _operations(http, process, write, env, read):
    return (
        _pattern(r"if\s*\(?\s*(?:not\s+|!\s*)?(?:(?:req|request)\.)?user\."
                 r"(?:is_admin|isAdmin|is_authenticated|isAuthenticated|has_perm|hasPermission)\b",
                 "access condition"),
        _pattern(_VALUE + process, "subprocess call"),
        _pattern(_SQL_CALL + _SCHEMA, "schema statement"),
        _pattern(_SQL_CALL + _WRITE, "SQL write statement"),
        _pattern(_VALUE + http, "HTTP request call"),
        _pattern(_VALUE + write, "file write call"),
        _pattern(_VALUE + env, "environment lookup"),
        _pattern(r"(?:return\s+\{|\{)?\s*['\x22](?i:authorization|x-api-key|x-goog-api-key|api-key)['\x22]\s*:",
                 "authentication header field"),
        _pattern(_VALUE + read, "file read call"),
        _pattern(r"['\x22][\w.-]+['\x22]\s*:\s*[\w.]+\(\s*['\x22]https?://", "lookup table URL"),
    )


# Restrict branch advice to a complete, simple condition. Keep more specific
# operations (such as permission checks) ahead of these templates.
_FIELD = r"(?!true\b|false\b|null\b|undefined\b|True\b|False\b|None\b)[a-zA-Z_$][\w$]*(?:\.[a-zA-Z_$][\w$]*)*"
_GUARDS = {"missing-value check", "numeric guard", "truth test"}


def _guards(python):
    start = r"if\s+" if python else r"if\s*\(\s*"
    end = r"\s*:$" if python else r"\s*\)\s*(?:\{|return(?:\s+(?:true|false))?;?)?$"
    absent = r"\s+is\s+(?:not\s+)?None" if python else r"\s*(?:===?|!==?)\s*(?:undefined|null)"
    comparison = r"(?:==|!=|[<>]=?)" if python else r"(?:===?|!==?|[<>]=?)"
    negative = r"(?:not\s+)?" if python else r"(?:!\s*)?"
    return (
        _pattern(start + _FIELD + absent + end, "missing-value check"),
        _pattern(start + _FIELD + r"\s*" + comparison + r"\s*-?\d+" + end, "numeric guard"),
        _pattern(start + negative + _FIELD + end, "truth test"),
    )


_PY = _operations(
    r"(?:(?:requests|httpx)\.(?:get|post|request|put|delete|patch|head)\(|urllib\.request\.urlopen\("
    r"|(?:conn|connection)\.request\(['\x22](?:GET|POST|DELETE|PUT|PATCH)['\x22],)",
    r"subprocess\.(?:run|Popen|call|check_call|check_output)\(",
    r"(?:(?:[\w.]+|Path\([^()]{1,256}\))\.write_(?:text|bytes)\("
    r"|open\([^,()]{1,256},\s*(?:mode\s*=\s*)?['\x22][wax][bt+]{0,2}['\x22])",
    r"(?:os\.getenv\(|os\.environ(?:\.get\(|\[[^\]]{1,256}\](?!\s*=)))",
    r"(?:[\w.]+\.read_(?:text|bytes)\(|(?:stream|file|handle)\.read\()") + _guards(python=True)
_JS = _operations(
    r"(?:fetch|window\.fetch|axios\.(?:get|post|request|put|delete|patch|head))\(",
    r"(?:child_process|childProcess)\.(?:exec|execFile|spawn)(?:Sync)?\(",
    r"fs\.(?:promises\.)?(?:writeFile|appendFile)(?:Sync)?\(",
    r"process\.env(?:\.\w+\b|\[[^\]]{1,256}\])(?!\s*=)",
    r"fs\.(?:promises\.)?readFile(?:Sync)?\(") + _guards(python=False)
_BY_SUFFIX = {".py": _PY, **dict.fromkeys(".js .jsx .cjs .mjs .ts .tsx .mts .cts".split(), _JS)}


def is_code(path: str) -> bool:
    """Identify suffixes where this module can recognize source-level changes."""
    return PurePosixPath(path).suffix.lower() in _CODE


def hunk_label(index: int, section: dict) -> str:
    return f'Hunk {index:d} (@@ -{section["old_start"]:d} +{section["new_start"]:d} @@)'


def repeats_overview(part: dict, change: dict) -> bool:
    """Keep specific line evidence visible even when the file has the same summary."""
    return "line" not in part and part["summary"] == change["summary"] and part["check"] == change["check"]


def _edits(lines):
    """Keep replacements within a contiguous edit. Never pair lines across hunks or context."""
    old, new, pairs = [], [], []
    previous = ""
    removed_at = None
    line = None
    ranges = []
    before = after = 0
    if len(lines) >= 2 and lines[0].startswith("--- ") and lines[1].startswith("+++ "):
        lines = lines[2:]
    rows = [row for row in lines if row != r"\ No newline at end of file"]
    for i, row in enumerate(rows):
        if row.startswith("@@"):
            header = _HUNK.fullmatch(row)
            if not header or before or after or (not ranges and (old or new)):
                return None
            before, after = int(header[2] or 1), int(header[4] or 1)
            line = int(header[3])
            if (not line and after) or (not int(header[1]) and before):
                return None
            ranges.append((int(header[1]), line, len(old), len(new), len(pairs)))
        elif row.startswith(("-", "+", " ")):
            if row.startswith("-"):
                if not previous.startswith(("-", "+")):
                    removed_at = len(old)
                old.append(row[1:].strip())
            elif row.startswith("+"):
                value = row[1:].strip()
                new.append((value, line))
                if (previous.startswith("-") and removed_at is not None
                        and (i + 1 == len(rows) or not rows[i + 1].startswith(("-", "+")))):
                    pairs.append((old[removed_at:], value, line))
                removed_at = None
            if line is not None:
                before -= int(not row.startswith("+"))
                after -= int(not row.startswith("-"))
                line += int(not row.startswith("-"))
        else:
            return None
        previous = row
    if before or after:
        return None
    return old, new, pairs, ranges


def _drops_merge(removed, added):
    """Match both operands and the same property in one contiguous edit."""
    direct = _DIRECT.fullmatch(added)
    if not direct or direct[1] == direct[3]:
        return False
    block = "\n".join(removed)
    # A removed conditional can contain the very assignment that replaces it.
    # Require the entire first branch to merge and the fallback to match the edit.
    guarded = _GUARDED.fullmatch(block)
    if guarded:
        fallback = _DIRECT.fullmatch(guarded[2])
        if not fallback or fallback.groups() != direct.groups():
            return False
        block = guarded[1]
    merge = _MERGE.fullmatch(block)
    return bool(merge and direct.groups() == merge.groups())


def _expression(old, new):
    """Allow a Python inline suite or a single return inside braces."""
    for prefix, suffix in ((": ", ""), ("{ ", "}")):
        if all(value.startswith(prefix) and value.endswith(suffix) for value in (old, new)):
            old, new = (v.removeprefix(prefix).removesuffix(suffix).strip() for v in (old, new))
    a, b = _EXPR.fullmatch(old), _EXPR.fullmatch(new)
    if a and b and (a[1], a[2], a[5]) == (b[1], b[2], b[5]):
        left, right = a[3], b[3]
        if a[4] == b[4] and left != right:
            if left in _MATH and right in _MATH:
                return (f"An expression switches from {_MATH[left]} to {_MATH[right]}.",
                        _CHECK["arithmetic"])
            if left[0] == right[0]:
                action = "includes" if right.endswith("=") else "excludes"
                return f"A comparison now {action} equality.", _BOUNDARY
            if left not in _MATH and right not in _MATH:
                return "A comparison reverses direction.", _BOUNDARY
        if left == right and left not in _MATH and a[4] != b[4] and a[4].isdigit() and b[4].isdigit():
            return "A comparison uses a different numeric threshold.", _BOUNDARY


def _replacement(old, new):
    a, b = _SIGNATURE.match(old), _SIGNATURE.match(new)
    if not a or not b or a.groups()[:2] != b.groups()[:2]:
        return _expression(old, new)
    if a[3].replace(" ", "") == b[3].replace(" ", ""):
        # Compare a one-line body only when both sides use the same declaration.
        tails = [text[match.end():].strip() for text, match in ((old, a), (new, b))]
        return _expression(*tails)
    before, after = ([x.strip() for x in args.split(",") if x.strip() not in ("", "*", "/")]
                     for args in (a[3], b[3]))
    if len(before) != len(after):
        return f"A function's parameter count changes from {len(before)} to {len(after)}.", _CALLERS
    if old.startswith(("def ", "async def ")) and re.search(r"(?:^|,)\s*\*\s*,", b[3]) and "*" not in a[3]:
        return "A function now requires keywords for some parameters.", _CALLERS
    return "A function's parameter list changes.", _CALLERS


def _category(path):
    if path.startswith(".github/workflows/"):
        return "a GitHub Actions workflow"
    name = PurePosixPath(path)
    if name.suffix == ".sql" or "migrations" in name.parts:
        return "a database script"
    if _TEST_FILE.search(path):
        return "a test file"
    if name.suffix in (".md", ".mdx", ".rst", ".adoc"):
        return "documentation"
    if name.suffix in (".toml", ".yml", ".yaml", ".json", ".ini", ".env"):
        return "configuration or data"
    if is_code(path):
        return "a source file"
    return "a file"


def explain(path: str, status: str, patch: Optional[str]) -> dict:
    """Return a review lead per path and per hunk for files with multiple hunks."""
    if status == "mode":
        return {"summary": "Only the executable bit changes.",
                "check": _CHECK["mode"]}
    path = path.lower()
    category = _category(path)
    check = _CHECK[category]
    if status == "removed":
        check = _CHECK["removed test" if category == "a test file" else "removed"]
    elif status == "renamed":
        check = _CHECK["renamed"]
    fallback = {"summary": f"{_ACTION.get(status, 'Changed')} {category}.", "check": check}
    if not isinstance(patch, str) or not patch or len(patch) > MAX_PATCH or patch.count("\n") >= MAX_LINES:
        return fallback
    changes = _edits(patch.rstrip("\n").replace("\r\n", "\n").split("\n"))
    if not changes:
        return fallback
    old, new, pairs, ranges = changes

    def describe(before, after, edits):
        return _describe(fallback, path, status, category, before, after, edits)

    result = describe(old, new, pairs)
    result["hunks"] = len(ranges)
    if len(ranges) > 1:
        # Slice the validated edits at each hunk boundary, retaining original line numbers.
        result["sections"] = []
        end = (0, 0, len(old), len(new), len(pairs))
        for index, start in enumerate(ranges[:MAX_SECTIONS]):
            stop = ranges[index + 1] if index + 1 < len(ranges) else end
            old_start, new_start, i, j, k = start
            section = describe(old[i:stop[2]], new[j:stop[3]], pairs[k:stop[4]])
            section.update(old_start=old_start, new_start=new_start)
            result["sections"].append(section)
        if len(ranges) > MAX_SECTIONS:
            result["sections_omitted"] = len(ranges) - MAX_SECTIONS
    return result


def _guard_key(line):
    return tuple(re.findall(r"[\w$]+|\S", line.rstrip("{;")))


def _operation(result, patterns, old, additions):
    """Compare matching statements, ignoring exact moves and unchanged context."""
    for pattern, label, check in patterns:
        guard = label in _GUARDS
        # Branch advice needs a validated hunk and a changed condition. Ignore
        # whitespace and opening braces without normalizing arbitrary source.
        if guard and (not additions or additions[0][1] is None):
            continue
        key = _guard_key if guard else str
        before = Counter(key(s) for s in old if len(s) <= 1024 and pattern.match(s))
        matches = [(key(s), n) for s, n in additions if len(s) <= 1024 and pattern.match(s)]
        after = Counter(s for s, _ in matches)
        if before == after:
            continue
        added, removed = after - before, before - after
        if guard and not added:
            continue  # An edited condition may simply be too complex to recognize.
        if added and removed:
            summary = f"Edited lines with {label} syntax."
        else:
            count = sum((added or removed).values())
            summary = f"{'Added' if added else 'Removed'} {count} {label}{'s' if count != 1 else ''}."
        result.update(summary=summary, check=check)
        line = next((number for text, number in matches if text in added), None)
        if line:
            result["line"] = line
        return True
    return False


def _describe(fallback, path, status, category, old, additions, pairs):
    new = [text for text, _ in additions]
    result = dict(fallback, added=len(new), removed=len(old))
    if status == "renamed":
        return result
    if path.endswith(".sql"):
        _operation(result, _SQL, old, additions)
        return result
    if not is_code(path):
        return result
    test = category == "a test file"
    if test or (status != "removed" and category == "a source file" and _TEST.search(path)):
        if status == "removed":
            return result
        delta = sum(bool(_ASSERT.match(s)) for s in new) - sum(bool(_ASSERT.match(s)) for s in old)
        if delta:
            direction = "more" if delta > 0 else "fewer"
            result.update(summary=f"The patch has {direction} assertion lines.",
                          check=_CHECK["assertions"])
        if delta or test:
            return result
    patterns = _BY_SUFFIX.get(PurePosixPath(path).suffix, ())
    for before, after, line in pairs:
        if line and status == "modified" and patterns is _JS and _drops_merge(before, after):
            result.update(summary=_MERGE_SUMMARY, check=_CHECK["nested merge"], line=line)
            return result
        evidence = _replacement(before[0], after) if len(before) == 1 else None
        if evidence:
            result["summary"], result["check"] = evidence
            if line:
                result["line"] = line
            return result
    if _operation(result, patterns, old, additions):
        return result
    if status == "removed":
        return result
    delta = sum(bool(_SIGNATURE.match(s)) for s in new) - sum(bool(_SIGNATURE.match(s)) for s in old)
    if delta:
        direction = "more" if delta > 0 else "fewer"
        summary = f"The patch has {direction} function declarations."
        if status == "added" and delta > 0:
            summary = f"Added {delta} function declaration{'s' if delta != 1 else ''}."
        result.update(summary=summary,
                      check=_CHECK["declarations"])
    return result
