# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare the CLI with and without explicit examples. Sample source is always data."""
from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from scorer import verify  # noqa: E402

EXAMPLES = {
    "Subtract the discount": ("subtotal", [1000, 150], 850),
    "Include the last day": ("days", [3], [1, 2, 3]),
    "Convert minutes to seconds": ("seconds", [2], 120),
    "Include the threshold": ("qualifies", [10, 10], True),
}


def historical_pairs():
    # Import the repository's original fixture module. Its sample strings never run.
    path = HERE.parent / "2026-12-13-code-review" / "check.py"
    spec = importlib.util.spec_from_file_location("original_review_pairs", path)
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    if len(fixture.PAIRS) != 12 or [pair[0] for pair in fixture.PAIRS[8:]] != list(EXAMPLES):
        raise SystemExit("The historical sample changed. Check the expected examples.")
    for label, ext, original, corrected in fixture.PAIRS:
        pair = dict(label=label, file="sample." + ext, original=original, corrected=corrected)
        if label in EXAMPLES:
            pair["function"], pair["args"], pair["expected"] = EXAMPLES[label]
        yield pair


def check(pair, side, with_example):
    filename = pair["file"]
    if Path(filename).name != filename or Path(filename).suffix not in {".py", ".js", ".jsx", ".ts"}:
        raise SystemExit("Expected a single sample filename.")
    Path(filename).write_text(pair[side], encoding="utf-8")
    argv = ["--json"]
    if with_example:
        example = {key: pair[key] for key in ("file", "function", "args", "expected")}
        contract = Path("examples.json")
        contract.write_text(json.dumps({"version": 1, "cases": [example]}), encoding="utf-8")
        argv.extend(["--contracts", str(contract)])
    with redirect_stdout(io.StringIO()) as output:
        code = verify.main([*argv, filename])
    report = json.loads(output.getvalue())
    rules = [item["rule"] for file in report["files"] for item in file["findings"]]
    context = f'{pair["label"]} ({side}, example={with_example})'
    if code == 2 or report["incomplete_count"]:
        raise SystemExit(f"{context} incomplete. Check the tool installation and example.")
    if len(report["files"]) != 1 or report["files"][0]["file"] != filename:
        raise SystemExit(f"{context} expected exactly one matching source file.")
    if report["files"][0].get("examples_checked", 0) != int(with_example):
        raise SystemExit(f"{context} unexpected example count.")
    expected = side == "original" and (with_example or "function" not in pair)
    if code != int(expected) or bool(rules) != expected or report["finding_count"] != len(rules):
        raise SystemExit(f"{context} unexpected exit {code} and findings {rules}")
    if with_example and rules != (["LOGIC001"] if expected else []):
        raise SystemExit(f"{context} unexpected business rule {rules}")
    return bool(rules)


def compare(name, pairs):
    baseline, extended = [0, 0], [0, 0]
    for pair in pairs:
        for i, side in enumerate(("original", "corrected")):
            flagged = check(pair, side, False)
            baseline[i] += flagged
            extended[i] += check(pair, side, True) if "function" in pair else flagged
    for mode, counts in [("Default", baseline), ("With examples", extended)]:
        print(f"| {name} | {mode} | {counts[0]}/{len(pairs)} | {counts[1]}/{len(pairs)} |")


def run():
    historical = list(historical_pairs())
    controls = json.loads((HERE / "controls.json").read_text(encoding="utf-8"))
    if len(controls) != 8 or any("function" not in pair for pair in controls):
        raise SystemExit("Expected eight additional pairs with examples.")
    original_directory = Path.cwd()
    with tempfile.TemporaryDirectory() as folder:
        try:
            os.chdir(folder)
            print("| Pairs | Check | Originals flagged | Corrections flagged |")
            print("| --- | --- | --- | --- |")
            compare("Historical", historical)
            compare("Additional", controls)
        finally:
            os.chdir(original_directory)


if __name__ == "__main__":
    run()
