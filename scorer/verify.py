# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Read files locally. The report names the checks actually run for each path."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import stat
import subprocess

from .verify_assets import inspect_asset
from .verify_calls import PythonCalls
from .verify_config import inspect_config
from .verify_js import check_js
from .verify_markup import inspect_markup
from .verify_stream import review_stream
from .verify_text import inspect_text
from .verify_python import check_python

LIMIT = 2 * 1024 * 1024
TOOLS = {".py": "ruff", ".pyi": "ruff",
         **{ext: "oxlint" for ext in (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts")}}
# Keep advice independent of the file contents. A linter's message can quote sensitive data.
ADVICE = {
    "invalid-syntax": ("The parser could not read this source.",
                       "Check this token and the preceding expression, then parse again."),
    "F401": ("An import is unused.", "Remove the import or make the intended re-export explicit."),
    "F821": ("The name has no definition in scope.", "Check the spelling, import or local binding."),
    "F841": ("A local value is never read.", "Use the result or remove the assignment. Preserve side effects."),
    "B006": ("Calls share a mutable default.", "Create a fresh value inside the function for each call."),
    "S101": ("An assertion can disappear in optimized builds.",
             "Use an explicit check for runtime enforcement. Review test assertions separately."),
    "S105": ("A password may be embedded in the source.",
             "Check whether this is a real credential. If so, rotate it and use a secret store."),
    "S314": ("The XML parser needs an input trust check.",
             "Trace the XML source. For external data use the approved hardened parser and size limits."),
    "S603": ("A subprocess needs an argument review.",
             "Verify the executable and allowed arguments. Keep untrusted text out of the command."),
    "S608": ("A database query may include interpolated data.", "Bind values with the driver's parameters."),
    "no-unused-vars": ("A binding is unused.", "Use the value or remove the unused binding."),
    "no-debugger": ("A debugger statement remains.", "Remove it and test the original execution path."),
    "no-eval": ("Text is being treated as code.", "Parse data or dispatch to explicitly allowed operations."),
    "no-new-func": ("A function is constructed from text.", "Use a defined function with explicit inputs."),
    "no-danger": ("Raw HTML bypasses normal text rendering.",
                  "Render text by default. Review the approved sanitizer if markup is required."),
    "jsx-no-target-blank": ("A new tab needs a relationship check.",
                            "Set an appropriate rel value for the destination and referrer policy."),
    "no-script-url": ("A link contains executable code.", "Use a button with an event handler for an action."),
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


def review(filename, calls=None):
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
    return check_input(filename, data, calls)


def check_input(filename, data, calls):
    """Use exactly the bytes reviewed by the linter, even for recovered blobs."""
    result = review_bytes(filename, data)
    if calls is not None and result["tool"] == "ruff" and result["status"] != "incomplete":
        calls.add(str(filename), data)
    return result


def review_bytes(filename, data):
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
    return dict(file=filename, tool=tool, status="findings" if issues else "passed", findings=[explain(tool, i) for i in issues])


def display(result):
    path = json.dumps(result["file"])
    if result["status"] == "incomplete":
        print(f'{path}  incomplete  {result["reason"]} {result["next_step"]}')
    elif result["status"] == "passed":
        print(f'{path}  passed  {result["tool"]} static checks')
    for item in result["findings"]:
        print(f'{path}:{item["line"]}:{item["column"]}  {item["rule"]}  {item["problem"]}')
        if "definition" in item:
            definition = item["definition"]
            print(f'  Definition at {json.dumps(definition["file"])}:{definition["line"]}')
        print(f'  {item["fix"]}')
        if item["reference"]:
            print("  " + item["reference"])
    if result.get("calls_checked"):
        print(f'  Python calls checked against definitions in this review · {result["calls_checked"]}')


def main(argv=None):
    parser = argparse.ArgumentParser(prog="slop-code verify", description=__doc__,
                                     epilog="Exit 0 for passed, 1 for findings, 2 for incomplete or usage errors.")
    parser.add_argument("--json", action="store_true", help="Output one JSON report without source excerpts.")
    parser.add_argument("--python-root", default=".", help="Import root for Python call checks. Defaults to the current directory.")
    parser.add_argument("files", metavar="FILE", nargs="+", help="File to inspect. Checks depend on the format.")
    args = parser.parse_args(argv)
    calls = PythonCalls(local_root=args.python_root)
    results = [review(path, calls) for path in dict.fromkeys(args.files)]
    calls.finish(results)
    total = sum(len(r["findings"]) for r in results)
    missing = sum(r["status"] == "incomplete" for r in results)
    status = 2 if missing else 1 if total else 0
    if args.json:
        print(json.dumps({"status": ("passed", "findings", "incomplete")[status],
                          "finding_count": total, "incomplete_count": missing, "files": results}))
    else:
        for result in results:
            display(result)
        print(f"Static review · {len(results)} file(s) · {total} finding(s) · {missing} incomplete")
    return status
