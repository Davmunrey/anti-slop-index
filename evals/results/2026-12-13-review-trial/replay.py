# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Replay the original trial and a second set of fixes from local Git objects."""
import argparse
from collections import Counter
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
    "replication.json": "90acd28370095f6e5c6ab8944d7fa6cf519b4b8c0f6eda917a8cc943cd450cde",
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


def by_cause(cases):
    """Keep incomplete snapshots out of the miss and false alarm denominators."""
    groups = {}
    for row in cases:
        group = groups.setdefault(row["cause"], {})
        for label, outcomes in row["outcomes"].items():
            counts = group.setdefault(label, Counter(detected=0, missed=0, false_alarms=0, clear=0,
                                                     incomplete=0, missing=0))
            counts.update(outcomes.values())
    return groups


SIGNALS = {
    "name": ("findings", "F821"),
    "precision": ("advice", "PY-PRECISION001"),
    "zero": ("advice", "PY-ZERO001"),
    "index": ("advice", "PY-INDEX001"),
}


def observe(verify, data):
    """Run a separate review without giving the reviewer the target or its partner."""
    calls = verify.ReviewInputs()
    report = verify.check_input("sample.py", data, calls)
    calls.finish([report])
    if (report["status"] not in {"passed", "findings"} or report.get("level")
            or report.get("calls_limited") or report.get("duplicates_limited")):
        return None
    advice_complete = report.get("edge_checks") is True and not report.get("edge_checks_limited")
    locations = {(channel, item["rule"], item["line"]) for channel in ("findings", "advice")
                 for item in report.get(channel, [])}
    return advice_complete, locations


def assess(observation, cause, lines):
    """Count a target at most once, even if several labelled lines match."""
    if observation is None:
        return dict(outcome="incomplete", matches=[], ungraded=0)
    advice_complete, locations = observation
    if cause not in SIGNALS:
        return dict(outcome="unmapped", matches=[], ungraded=len(locations))
    channel, rule = SIGNALS[cause]
    if channel == "advice" and not advice_complete:
        return dict(outcome="incomplete", matches=[], ungraded=len(locations))
    matched = locations.intersection((channel, rule, line) for line in lines)
    return dict(outcome="match" if matched else "no_match", matches=sorted(line for _, _, line in matched),
                ungraded=len(locations - matched))


def exploratory(trial, pairs, files):
    observed = {key: observe(trial["verify"], data) if data is not None else None for key, data in files.items()}
    # Track every scan, including targets whose label has no advice rule.
    checked = {key for key, sample in observed.items() if sample is not None and sample[0]}
    groups, cases = {}, []
    for pair in pairs:
        cause = pair["cause"]
        row = dict(fix=pair["fix"], cause=cause)
        if cause not in groups:
            channel, rule = SIGNALS.get(cause, (None, None))
            groups[cause] = dict(channel=channel, rule=rule)
        for side in trial["SIDES"]:
            target = pair[side]
            row[side] = assess(observed[target["sha256"]], cause, target["lines"])
            row[side]["advice_complete"] = target["sha256"] in checked
            counts = groups[cause].setdefault(side, Counter(match=0, no_match=0, unmapped=0,
                                                            incomplete=0, ungraded=0))
            counts[row[side]["outcome"]] += 1
            counts["ungraded"] += row[side]["ungraded"]
        cases.append(row)
    return dict(complete=len(checked) == len(files), checked_files=len(checked),
                incomplete_files=len(files) - len(checked), by_cause=groups, cases=cases)


def score(mirrors, trial, baseline, pairs, archive=None):
    files = trial["snapshots"](mirrors, pairs)
    with tempfile.TemporaryDirectory() as temp:
        packet = Path(temp) / "packet"
        trial["packet"](packet, {k: v for k, v in files.items() if v is not None})
        answers = baseline(packet)
        answers.update({k: None for k, v in files.items() if v is None})
        report = Path(temp) / "baseline.json"
        report.write_text(json.dumps(answers), encoding="utf-8")
        live = trial["compare"](pairs, files, trial["submission"](report, files))

    reviewers = {"Anti-Slop": live["anti_slop"], "Ruff F": live["submitted"]}
    if archive is not None:
        reviewers.update({"Recorded Anti-Slop": archive["anti_slop"], "Recorded Ruff F": archive["submitted"]})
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
    return dict(verified=sum(data is not None for data in files.values()),
                counts=counts, cases=cases, by_cause=by_cause(cases), same_complete_pairs=shared,
                complete=len(shared["fixes"]) == len(pairs), exploratory=exploratory(trial, pairs, files))


def replication(trial):
    text = (HERE / "replication.json").read_text(encoding="utf-8")
    return json.loads(text, object_pairs_hook=trial["unique_keys"])


def run(mirrors):
    trial, baseline, archive = frozen_trial()
    pairs = trial["manifest"]()
    extra = replication(trial)
    result = score(mirrors, trial, baseline, pairs, archive)
    result["pins"] = PINS
    result["replication"] = score(mirrors, trial, baseline, extra)
    return result


def table(result):
    n = len(result["cases"])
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
    print("\n| Cause | Mapped | Reviewer | Missed / checked originals | Target alarms / checked fixes | Unavailable files |")
    print("| --- | --- | --- | ---: | ---: | ---: |")
    for cause, reviewers in sorted(result["by_cause"].items()):
        mapped = "yes" if cause == "name" else "no"
        for label in ("Anti-Slop", "Ruff F"):
            c = reviewers[label]
            print(f'| {cause} | {mapped} | {label} | {c["missed"]}/{c["detected"] + c["missed"]} '
                  f'| {c["false_alarms"]}/{c["false_alarms"] + c["clear"]} | {c["incomplete"] + c["missing"]} |')
    columns = [f"{label} before / after" for label in result["counts"]]
    print("\n| Fix | Cause | " + " | ".join(columns) + " |")
    print("| --- | --- |" + " --- |" * len(columns))
    for row in result["cases"]:
        fix, project = row["fix"], row["project"]
        outcomes = [row["outcomes"][label] for label in result["counts"]]
        cells = [f'{o["before"]} / {o["after"]}' for o in outcomes]
        print(f'| [{project} {fix[:8]}](https://github.com/{project}/commit/{fix}) | {row["cause"]} | '
              + " | ".join(cells) + " |")


def signal_table(result):
    def ratio(counts):
        total = counts["match"] + counts["no_match"]
        return f'{counts["match"]}/{total}' if total else "—"

    print("\n### Exploratory Anti-Slop signals\n")
    for label, group in (("Original", result), ("Additional", result["replication"])):
        checks = group["exploratory"]
        total = checks["checked_files"] + checks["incomplete_files"]
        print(f'{label} group completed advice checks on {checks["checked_files"]}/{total} files.  ')
    print()
    print("We designed the advice checks after reading these fixes. A match means the rule marked a labelled "
          "line. Advice suggests a test. It does not confirm a defect or change the frozen scores.\n")
    print("| Group | Cause | Signal | Original matches | Fix matches | Unmapped files | Incomplete files | "
          "Ungraded locations |")
    print("| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |")
    for label, group in (("Original", result), ("Additional", result["replication"])):
        for cause, row in sorted(group["exploratory"]["by_cause"].items()):
            signal = f'{row["rule"]} ({row["channel"]})' if row["rule"] else "—"
            before, after = row["before"], row["after"]
            totals = [str(before[k] + after[k]) for k in ("unmapped", "incomplete", "ungraded")]
            print(f'| {label} | {cause} | {signal} | {ratio(before)} | {ratio(after)} | ' + " | ".join(totals) + " |")


def summary(result):
    print("## Historical Python fixes\n")
    print(f'Commit `{result["commit"]}` · Python {result["python"]} · {result["ruff"]}\n')
    missing = sum(group["exploratory"]["incomplete_files"] for group in (result, result["replication"]))
    if missing:
        print(f"**Partial exploratory review.** Advice checks did not finish on {missing} file(s). "
              "The exit status covers the frozen comparison only.\n")
    print("Only F821 maps to a labelled cause. This rubric can credit two defects in each group of ten. "
          "Other locations are ungraded. Zero denominators mean no observations.")
    print("\n### Original trial\n")
    table(result)
    print("\n### Ten additional fixes\n")
    table(result["replication"])
    signal_table(result)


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
        return 0 if result["complete"] and result["replication"]["complete"] else 2
    except (OSError, ValueError):
        print("Check the fixed trial files, Git, Ruff and the new report path.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
