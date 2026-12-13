# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Replay the frozen trial with local Git objects and compare both recorded controls."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PINS = {
    "pairs.json": "dff9ac195557d7bb5d24117121915c7c2d17b3d1d725ebe5bf497c8f22e50687",
    "result.json": "97f95c56e436071bbed32cc21ed99437bea137884d80eb59e7f40ffd4e64fb60",
    "check.py": "23d7f7a9f9f153a85590ad2f9a3cec1be8e827ea425e6e6f57a51aa72472f213",
    "ruff_f.py": "785ce11aea5e8c160bb54ee1c654ce569d98f19a933719aa6ed788779499bf9a",
}


def frozen_trial():
    # Allow line-ending conversion in the checkout. Upstream Git blobs still use raw SHA-256.
    for name, digest in PINS.items():
        path = HERE / name
        if path.is_symlink() or hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest() != digest:
            raise ValueError("The archived trial changed.")
    return (runpy.run_path(str(HERE / "check.py")), runpy.run_path(str(HERE / "ruff_f.py"))["baseline"],
            json.loads((HERE / "result.json").read_text(encoding="utf-8")))


def run(mirrors):
    trial, baseline, archive = frozen_trial()
    pairs = trial["manifest"]()
    files = trial["snapshots"](mirrors, pairs)
    with tempfile.TemporaryDirectory() as temp:
        packet = Path(temp) / "packet"
        trial["packet"](packet, {k: v for k, v in files.items() if v is not None})
        answers = baseline(packet)
        answers.update({k: None for k, v in files.items() if v is None})
        report = Path(temp) / "baseline.json"
        report.write_text(json.dumps(answers), encoding="utf-8")
        live = trial["compare"](pairs, files, trial["submission"](report, files))

    reviewers = {"Anti-Slop": live["anti_slop"], "Ruff F": live["submitted"],
                 "Recorded Anti-Slop": archive["anti_slop"], "Recorded Ruff F": archive["submitted"]}
    cases = []
    for index, pair in enumerate(pairs):
        row = {k: pair[k] for k in ("project", "fix", "cause")}
        row["verified"] = {s: files[pair[s]["sha256"]] is not None for s in trial["SIDES"]}
        row["outcomes"] = {label: item["outcomes"][index] for label, item in reviewers.items()}
        cases.append(row)
    counts = {label: item["counts"] for label, item in reviewers.items()}
    for label, values in counts.items():
        values["detected_and_clear"] = sum(row["outcomes"][label] == {"before": "detected", "after": "clear"}
                                           for row in cases)
    shared = live["same_complete_pairs"]
    return dict(pins=PINS, verified=sum(data is not None for data in files.values()),
                counts=counts, cases=cases, same_complete_pairs=shared,
                complete=len(shared["fixes"]) == len(pairs))


def summary(result):
    n = len(result["cases"])
    print("## Historical Python fixes\n")
    print(f'Commit `{result["commit"]}` · Python {result["python"]} · {result["ruff"]}  ')
    print(f'Verified {result["verified"]}/{2 * n} source snapshots. '
          f'Both live checks completed {len(result["same_complete_pairs"]["fixes"])}/{n} pairs.\n')
    print("| Reviewer | Detected | Missed | Target alarms on fixes | Complete pairs | Detected and clear | "
          "Missing or incomplete files | Other locations |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, c in result["counts"].items():
        before = c["detected"] + c["missed"]
        after = c["false_alarms"] + c["clear"]
        print(f'| {label} | {c["detected"]}/{before} | {c["missed"]} | {c["false_alarms"]}/{after} '
              f'| {c["complete_pairs"]}/{n} | {c["detected_and_clear"]}/{c["complete_pairs"]} '
              f'| {c["missing"] + c["incomplete"]} | {c["other_locations"]} |')
    print("\nOnly F821 maps to a labelled cause. This rubric can credit two of the ten defects. "
          "Other locations are ungraded. Zero denominators mean no observations.\n")
    print("| Fix | Cause | Anti-Slop before / after | Ruff F before / after | Recorded Anti-Slop before / after |")
    print("| --- | --- | --- | --- | --- |")
    for row in result["cases"]:
        fix, project = row["fix"], row["project"]
        outcomes = [row["outcomes"][label] for label in ("Anti-Slop", "Ruff F", "Recorded Anti-Slop")]
        cells = [f'{o["before"]} / {o["after"]}' for o in outcomes]
        print(f'| [{project} {fix[:8]}](https://github.com/{project}/commit/{fix}) | {row["cause"]} | '
              + " | ".join(cells) + " |")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mirrors", type=Path)
    parser.add_argument("output", type=Path, help="New file for the JSON report")
    parser.add_argument("--commit", required=True, help="Checkout SHA from git rev-parse HEAD")
    parser.add_argument("--ruff-version", required=True, help="Output of ruff --version")
    args = parser.parse_args(argv)
    try:
        if not re.fullmatch("[a-f0-9]{40}", args.commit) or not re.fullmatch(r"ruff [0-9]+\.[0-9]+\.[0-9]+",
                                                                            args.ruff_version):
            raise ValueError
        result = run(args.mirrors.resolve())
        result.update(commit=args.commit, python=platform.python_version(), ruff=args.ruff_version)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2)
        summary(result)
        return 0 if result["complete"] else 2
    except (OSError, ValueError):
        print("Check the fixed trial files, Git, Ruff and the new report path.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
