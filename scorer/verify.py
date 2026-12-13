# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Read files locally. The report names the checks actually run for each path."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess

from . import business, verify_sarif
from .verify_assertions import explain_test_assertions
from .verify_assets import inspect_asset
from .verify_calls import PythonCalls
from .verify_config import inspect_config
from .verify_duplicates import Duplicates
from .verify_edges import suggest
from .verify_quality import inspect_quality
from .verify_types import inspect_types
from .verify_sensitive import inspect_sensitive
from .verify_js import check_js
from .verify_js_constructor import explain_constructors
from .verify_js_snapshot import explain_snapshot
from .verify_markup import inspect_markup
from .verify_stream import review_stream
from .verify_text import inspect_text
from .verify_python import check_python

LIMIT = 2 * 1024 * 1024
MAX_CLEAN_BLOBS = 512
TOOLS = {".py": "ruff", ".pyi": "ruff",
         **{ext: "oxlint" for ext in (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts")}}
# Keep advice independent of the file contents. A linter's message can quote sensitive data.
ADVICE = {
    "invalid-syntax": ("The parser could not read this source. Later checks may miss errors in this file.",
                       "Check this token and the preceding expression, then parse again."),
    "F401": ("An unused import can slow startup or trigger module setup.",
             "Check for side effects before removal or make the intended re-export explicit."),
    "F821": ("The name has no definition in scope. Reading it can raise NameError.",
             "Check the spelling, import or local binding."),
    "F841": ("A local value is never read. The next step may use a stale result.",
             "Use the result or remove the assignment. Preserve side effects."),
    "B006": ("Calls share a mutable default. One call can change the next call's input.",
             "Create a fresh value inside the function for each call."),
    "S101": ("An assertion can disappear in optimized builds.",
             "Use an explicit check for runtime enforcement. Review test assertions separately."),
    "S105": ("A password may be embedded in the source.",
             "Check whether this is a real credential. If so, rotate it and use a secret store."),
    "S314": ("The XML parser needs an input trust check. Large expansions can exhaust memory.",
             "Trace the XML source. For external data use the approved hardened parser and size limits."),
    "S603": ("A subprocess needs an argument review.",
             "Verify the executable and allowed arguments. Keep untrusted text out of the command."),
    "S608": ("A database query may include interpolated data. Input can change the query structure.",
             "Bind values with the driver's parameters."),
    "react(no-this-in-sfc)": ("In a React function component, this access can fail because there is no component instance.",
                              "Check for a constructor first. In a function component, read props from the argument."),
    "no-unused-vars": ("A binding is unused. The code may discard a result it needs.",
                       "Use the value or remove the unused binding."),
    "no-debugger": ("A debugger statement remains. It can pause execution with a debugger attached.",
                    "Remove it and test the original execution path."),
    "no-eval": ("Text is being treated as code. External input could control what runs.",
                "Parse data or dispatch to explicitly allowed operations."),
    "no-new-func": ("A function is constructed from text. Input can change the code that runs.",
                    "Use a defined function with explicit inputs."),
    "no-danger": ("Raw HTML bypasses normal text rendering.",
                  "Render text by default. Review the approved sanitizer if markup is required."),
    "jsx-no-target-blank": ("A new tab needs a relationship check.",
                            "Set an appropriate rel value for the destination and referrer policy."),
    "no-script-url": ("A link contains executable code. Following it can run code in the page.",
                      "Use a button with an event handler for an action."),
}
ADVICE["jsx-no-script-url"] = ADVICE["no-script-url"]


def explain(tool, issue):
    rule, name = issue["rule"], issue["name"]
    url = None
    if rule != "invalid-syntax":
        if tool == "ruff":
            url = f"https://docs.astral.sh/ruff/rules/{name}/"
        else:
            plugin = rule.split("(")[0].replace("_", "-")
            url = f"https://oxc.rs/docs/guide/usage/linter/rules/{plugin}/{name}.html"
    problem, fix = ADVICE.get(rule, ADVICE.get(name, (
        name.replace("-", " ").capitalize() + ".",
        "Review the marked expression against the rule's examples and rerun the check.")))
    return {**issue, "problem": problem, "fix": fix, "reference": url}


def unavailable(filename, reason, action, tool="unreadable"):
    return dict(file=filename, tool=tool, status="incomplete", findings=[], reason=reason, next_step=action)


def review(filename, calls=None, examples=None):
    path = Path(filename)
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            return unavailable(filename, "Expected a regular file.", "Pass a source file directly, without a link or directory.")
        with path.open("rb") as stream:
            if info.st_size > LIMIT:
                return review_stream(filename, stream, info.st_size)
            data = stream.read(LIMIT + 1)
    except OSError:
        return unavailable(filename, "Cannot read this file.", "Check the path and read permissions.")
    report = check_input(filename, data, calls)
    if examples:
        business.apply(report, data, examples)
    return report


class ReviewInputs(PythonCalls):
    """Accumulate call signatures and duplicate fingerprints within one review."""

    def __init__(self, local_root=None):
        super().__init__(local_root=local_root)
        self.duplicates = Duplicates()
        self.typescript = {}
        self.ts_remaining = 2 * 1024 * 1024
        self._clean = {}

    def review_blob(self, filename, data):
        """Reuse only clean, path-independent checks within this review."""
        suffix = Path(filename).suffix.lower()
        if self.select_added and suffix in (".dart", ".go"):
            return review_bytes(filename, data, select_added=self.select_added)
        if suffix not in TOOLS or len(data) > LIMIT:
            return review_bytes(filename, data)
        # Both linters use an isolated input file with this suffix. Never keep
        # source, locations or mutable reports, including paths in type findings.
        key = (suffix, os.environ.get("ANTI_SLOP_AST") == "1", hashlib.sha256(data).digest())
        if key in self._clean:
            result = dict(file=filename, tool=TOOLS[suffix], status="passed", findings=[])
            if self._clean[key]:
                result["checks"] = list(self._clean[key])
            return result
        if self.select_added and TOOLS[suffix] == "oxlint":
            result = review_bytes(filename, data, select_added=self.select_added)
        else:
            result = review_bytes(filename, data)
        if (len(self._clean) < MAX_CLEAN_BLOBS and result["status"] == "passed"
                and result["tool"] == TOOLS[suffix] and not result.get("advice")):
            self._clean[key] = tuple(result.get("checks", ()))
        return result

    def add_typescript(self, result, data):
        filename = str(result["file"])
        if not filename.endswith(".ts") or os.environ.get("ANTI_SLOP_AST") != "1":
            return
        if not result.get("checks") or len(data) > self.ts_remaining or len(self.typescript) >= 64:
            result["calls_limited"] = True
            return
        self.typescript[filename] = data
        self.ts_remaining -= len(data)

    def finish(self, reports, *, inventory=()):
        self._clean.clear()
        super().finish(reports, inventory=inventory)
        self.duplicates.finish(reports)
        if self.root is not None and self.typescript:
            from .verify_ts_calls import check
            check(reports, {}, {}, self.typescript)


def check_input(filename, data, calls):
    """Use exactly the bytes reviewed by the linter, even for recovered blobs."""
    result = calls.review_blob(filename, data) if isinstance(calls, ReviewInputs) else review_bytes(filename, data)
    if calls is not None and result["tool"] == "ruff" and result["status"] != "incomplete":
        def on_tree(tree, lines):
            explain_test_assertions(Path(filename).name, tree, lines, result["findings"])
            suggest(tree, lines, result, calls.select_added)

        calls.add(str(filename), data, on_tree=on_tree)
        if str(filename).endswith(".py") and str(filename) not in calls.files:
            result["calls_limited"] = True
            result["edge_checks_limited"] = True
    if isinstance(calls, ReviewInputs) and len(data) <= LIMIT and b"\0" not in data:
        calls.add_typescript(result, data)
        try:
            calls.duplicates.add(str(filename), data.decode("utf-8-sig"))
        except UnicodeDecodeError:
            pass  # The per-file report already describes non-UTF-8 data.
    return result


def review_bytes(filename, data, *, select_added=None):
    """Treat the supplied path only as a label. Do not resolve it on the runner."""
    suffix = Path(filename).suffix.lower()
    tool = TOOLS.get(suffix)
    if len(data) > LIMIT:
        return review_stream(filename, io.BytesIO(data), len(data))
    if data.startswith(b"version https://git-lfs.github.com/spec/v1"):
        return unavailable(filename, "Git contains a large file pointer only.",
                           "Fetch the LFS object in a trusted checkout and check the actual file.", "Git LFS")
    asset = inspect_asset(data, suffix)
    if asset:
        label, issues = asset
        return dict(file=filename, tool=label, status="findings" if issues else "passed", findings=issues)
    encoding = "utf-8-sig"
    if not tool and data.startswith((b"\xff\xfe", b"\xfe\xff")):
        encoding = "utf-16"
    try:
        source = data.decode(encoding)
        if "\0" in source:
            raise ValueError
    except ValueError:
        if tool:
            return unavailable(filename, "Expected UTF-8 source text.", "Check the encoding and remove binary data.", tool)
        return dict(unavailable(filename, "Read all bytes. Only size and SHA-256 could be checked.",
                                "Open this file with its native viewer or confirm the encoding.", "binary metadata"),
                    bytes_read=len(data), read_complete=True, level="binary", sha256=hashlib.sha256(data).hexdigest())

    sensitive = inspect_sensitive(source)
    quality = inspect_quality(filename, source)
    result = _review_text(filename, source, suffix, tool)
    if quality:
        label, issues, advice = quality
        result["tool"] = label
        result["findings"].extend(issues)
        if advice:
            result["advice"] = advice
    suggestions = []
    parsed = (inspect_types(filename, source, suggestions=suggestions)
              if suffix != ".py" or "->" in source else None)
    if suggestions:
        # Keep new code visible even when the file has many older suggestions.
        added = select_added({item["line"] for item in suggestions}) if select_added else None
        suggestions.sort(key=lambda i: (i["line"] not in (added or ()), i["line"], i["column"], i["rule"]))
        result.setdefault("advice", []).extend(suggestions[:10])
        if len(suggestions) > 10:
            result["calls_limited"] = True
    if parsed:
        label, issues = parsed
        result["checks"] = [label]
        result["findings"].extend(issues)
    # Keep one warning per literal even when Ruff also spotted it.
    flagged = {i["line"] for i in result["findings"] if i["rule"] in {"S105", "S106", "S107"}}
    result["findings"].extend(item for item in sensitive if item["line"] not in flagged)
    if result["findings"] and result["status"] == "passed":
        result["status"] = "findings"
    return result


def _review_text(filename, source, suffix, tool):
    if not tool:
        label, issues = inspect_text(source, suffix)
        detail = inspect_config(source, suffix) or inspect_markup(source, suffix)
        if detail:
            label, extra = detail
            issues += extra
        result = dict(file=filename, tool=label, status="findings" if issues else "passed", findings=issues)
        if not detail or label.endswith("-basic"):
            result["level"] = "text"
        return result

    def incomplete(reason, action):
        return unavailable(filename, reason, action, tool)

    try:
        issues = (check_python if tool == "ruff" else check_js)(source, suffix)
    except FileNotFoundError:
        return incomplete(f"Cannot start {tool}.", f"Install {tool} and check its executable on PATH.")
    except subprocess.TimeoutExpired:
        return incomplete(f"{tool} exceeded 15 seconds.", "Run the checker separately and inspect its runtime.")
    except OSError:
        return incomplete(f"Cannot run {tool}.", "Check executable permissions and temporary directory access.")
    except ValueError:
        return incomplete(f"{tool} did not return a valid report.",
                          "Check the installed version and rerun the native checker locally.")
    findings = [explain(tool, i) for i in issues]
    if tool == "oxlint":
        explain_constructors(source, suffix, findings)
        explain_snapshot(filename, source, findings)
    return dict(file=filename, tool=tool, status="findings" if issues else "passed", findings=findings)


def display(result):
    path = json.dumps(result["file"])
    if result["status"] == "incomplete":
        print(f'{path}  incomplete  {result["reason"]} {result["next_step"]}')
    elif result["status"] == "passed":
        status = "limited" if result.get("level") == "text" else "passed"
        label = result["tool"]
        if not label.lower().endswith("checks"):
            label += " static checks"
        print(f"{path}  {status}  {label}")
    if result.get("level") == "text":
        print("  Limited checks. Verify syntax, types and behavior separately.")
    if result.get("checks"):
        print("  Also checked · " + ", ".join(result["checks"]))
    if result.get("duplicates_limited"):
        print("  Duplicate check limited. Review repeated blocks separately.")
    if result.get("edge_checks_limited"):
        print("  Python boundary checks limited. Review the input cases manually.")
    for index, item in enumerate(result["findings"] + result.get("advice", [])):
        if index >= len(result["findings"]):
            print("  Suggestion (non-blocking)")
        print(f'{path}:{item["line"]}:{item["column"]}  {item["rule"]}  {item["problem"]}')
        for key in ("definition", "caller", "original", "test"):
            if key in item:
                other = item[key]
                print(f'  {key.title()} at {json.dumps(other["file"])}:{other["line"]}')
        print(f'  {item["fix"]}')
        if item["reference"]:
            print("  " + item["reference"])
    if result.get("examples_checked"):
        print(f'  Business examples checked · {result["examples_checked"]}')
    if result.get("calls_limited"):
        print("  Call checks limited. Run the project type checker.")
    if result.get("calls_checked"):
        language = "TypeScript" if str(result["file"]).endswith(".ts") else "Python"
        print(f'  {language} calls checked against definitions in this review · {result["calls_checked"]}')


def main(argv=None):
    parser = argparse.ArgumentParser(prog="slop-code verify", description=__doc__,
                                     epilog="Exit 0 for passed, 1 for findings, 2 for incomplete or usage errors.")
    parser.add_argument("--json", action="store_true", help="Output one JSON report without source excerpts.")
    parser.add_argument("--contracts", metavar="JSON", help="Check example results for the supplied source files.")
    parser.add_argument("--sarif", metavar="FILE", action="append", default=[],
                        help="Attach non-blocking locations from a local SARIF 2.1.0 report. Repeat for more reports.")
    parser.add_argument("--python-root", default=".", help="Import root for Python call checks. Defaults to the current directory.")
    parser.add_argument("files", metavar="FILE", nargs="+", help="File to inspect. Checks depend on the format.")
    args = parser.parse_args(argv)
    calls = ReviewInputs(local_root=args.python_root)
    paths = list(dict.fromkeys(args.files))
    try:
        cases = business.read_local(args.contracts, paths) if args.contracts is not None else {}
    except ValueError as error:
        results = [unavailable(args.contracts, str(error), "Correct the example file or the source paths.", "contracts")]
        cases = {}
    else:
        results = []
    results.extend(review(path, calls, cases.get(path)) for path in paths)
    calls.finish(results)
    try:
        extra = verify_sarif.apply(args.sarif, results)
    except ValueError as error:
        results.append(unavailable("SARIF", str(error), "Export fresh reports for this checkout.", "SARIF"))
        extra = 0
    suggestions = sum(len(r.get("advice", [])) for r in results)
    total = sum(len(r["findings"]) for r in results)
    missing = sum(r["status"] == "incomplete" for r in results)
    status = 2 if missing else 1 if total else 0
    if args.json:
        print(json.dumps({"status": ("passed", "findings", "incomplete")[status],
                          "finding_count": total, "advice_count": suggestions, "incomplete_count": missing,
                          "sarif_locations": extra, "files": results}))
    else:
        for result in results:
            display(result)
        if args.sarif:
            print(f"External SARIF locations matched · {extra}")
        if suggestions:
            print(f"Non-blocking suggestions · {suggestions}")
        print(f"Static review · {len(results)} file(s) · {total} finding(s) · {missing} incomplete")
    return status
