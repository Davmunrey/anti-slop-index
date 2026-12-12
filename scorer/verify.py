# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review explicit source files with local linters. A pass covers only the selected static rules."""
import argparse
import json
from pathlib import Path
import stat
import subprocess

from .verify_js import check_js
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


def review(filename):
    path = Path(filename)
    suffix = path.suffix.lower()
    tool = TOOLS.get(suffix)
    result = {"file": filename, "tool": tool, "status": "incomplete", "findings": []}

    def incomplete(reason, action):
        return dict(result, reason=reason, next_step=action)

    if not tool:
        return incomplete("Unsupported file type.", "Pass individual Python, JavaScript or TypeScript source files.")
    try:
        if not stat.S_ISREG(path.lstat().st_mode):
            return incomplete("Expected a regular file.", "Pass a source file directly, without a link or directory.")
        with path.open("rb") as stream:
            data = stream.read(LIMIT + 1)
        if len(data) > LIMIT:
            return incomplete("File exceeds 2 MiB.", "Run the native checker directly on this file.")
        source = data.decode("utf-8-sig")
        if "\0" in source:
            raise ValueError
    except ValueError:
        return incomplete("Expected UTF-8 source text.", "Check the encoding and remove binary data.")
    except OSError:
        return incomplete("Cannot read this file.", "Check the path and read permissions.")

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
    return dict(result, status="findings" if issues else "passed", findings=[explain(tool, i) for i in issues])


def display(result):
    path = json.dumps(result["file"])
    if result["status"] == "incomplete":
        print(f'{path}  incomplete  {result["reason"]} {result["next_step"]}')
    elif result["status"] == "passed":
        print(f'{path}  passed  {result["tool"]} static checks')
    for item in result["findings"]:
        print(f'{path}:{item["line"]}:{item["column"]}  {item["rule"]}  {item["problem"]}')
        print(f'  {item["fix"]}')
        if item["reference"]:
            print("  " + item["reference"])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="slop-code verify", description=__doc__,
                                     epilog="Exit 0 for passed, 1 for findings, 2 for incomplete or usage errors.")
    parser.add_argument("--json", action="store_true", help="Output one JSON report without source excerpts.")
    parser.add_argument("files", metavar="FILE", nargs="+", help="Python, JavaScript or TypeScript file.")
    args = parser.parse_args(argv)
    results = [review(path) for path in dict.fromkeys(args.files)]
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
