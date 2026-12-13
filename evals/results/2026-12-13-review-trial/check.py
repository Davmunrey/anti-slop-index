# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review historical Python files offline. Keep the labels away from the reviewer."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from scorer import slop_score, verify, verify_compare  # noqa: E402

CAUSES = {"name", "precision", "zero", "attribute", "index", "directness", "other"}
SIDES = ("before", "after")


def unique_keys(items):
    if len(dict(items)) != len(items):
        raise ValueError
    return dict(items)


def manifest():
    rows = json.loads((HERE / "pairs.json").read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if len(rows) != 10 or len({p[side]["sha256"] for p in rows for side in SIDES}) != 20:
        raise ValueError
    return rows


def read_blob(mirrors, pair, side):
    repo = mirrors / (pair["project"].split("/")[-1] + ".git")
    commit = pair["fix"] + ("^1" if side == "before" else "")
    target = commit + ":" + pair["file"]

    def git(*args):
        return verify_compare._git("--git-dir=" + str(repo), "-c", "protocol.allow=never", "cat-file", *args)

    size = int(git("-s", target))
    if not 0 < size <= 128 * 1024:
        raise ValueError
    data = git("blob", target).encode("utf-8")
    if (len(data) != size or hashlib.sha256(data).hexdigest() != pair[side]["sha256"]
            or not all(1 <= n <= len(data.splitlines()) for n in pair[side]["lines"])):
        raise ValueError
    return data


def snapshots(mirrors, pairs):
    files = {}
    for pair in pairs:
        for side in SIDES:
            key = pair[side]["sha256"]
            try:
                files[key] = read_blob(mirrors, pair, side)
            except (OSError, ValueError, slop_score.GitError):
                files[key] = None
    return dict(sorted(files.items()))


def packet(folder, files):
    # The caller chooses a fresh private folder. No labels, Git data or executable names.
    folder = folder.resolve()
    if ROOT in (folder, *folder.parents) or not all(files.values()):
        raise ValueError
    folder.mkdir(mode=0o700)
    for key, data in files.items():
        (folder / (key + ".txt")).write_bytes(data)


def review(data):
    """The reviewer receives one file with no path, partner, commit or expected outcome."""
    calls = verify.ReviewInputs()
    report = verify.check_input("sample.py", data, calls)
    calls.finish([report])
    if (report["status"] not in {"passed", "findings"} or report.get("level")
            or report.get("calls_limited") or report.get("duplicates_limited")):
        return None
    # Retain functional diagnostics only. A new mapped rule needs a rubric change.
    return {(item["line"], "name" if item["rule"] == "F821" else "other")
            for item in report["findings"] if item["rule"].startswith(("F", "B", "PY-CALL", "TYPE"))}


def submission(path, files):
    """An explicit empty findings array means checked. A missing row never means clear."""
    if not path.is_file():
        raise ValueError
    with path.open("rb") as stream:
        raw = stream.read(256 * 1024 + 1)
    if len(raw) > 256 * 1024:
        raise ValueError
    rows = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(rows, dict) or rows.keys() - files.keys():
        raise ValueError
    result = {}
    for key, values in rows.items():
        if values is None:
            result[key] = None
            continue
        if not isinstance(values, list):
            raise ValueError
        found = set()
        for item in values:
            if not isinstance(item, dict) or set(item) != {"line", "cause"}:
                raise ValueError
            line, cause = item["line"], item["cause"]
            if (type(line) is not int or line < 1 or not isinstance(cause, str) or cause not in CAUSES
                    or (line, cause) in found):
                raise ValueError
            found.add((line, cause))
        if files[key] is not None and max((line for line, _ in found), default=0) > len(files[key].splitlines()):
            raise ValueError
        result[key] = found if files[key] is not None else None
    return result


def grade(pairs, answers):
    results = dict(detected=0, missed=0, false_alarms=0, clear=0, missing=0, incomplete=0,
                   other_locations=0, complete_pairs=0)
    outcomes = []
    for pair in pairs:
        row = {}
        for side in SIDES:
            key = pair[side]["sha256"]
            found = answers.get(key)
            if found is None:
                outcome = "incomplete" if key in answers else "missing"
            else:
                target = {(line, pair["cause"]) for line in pair[side]["lines"]}
                results["other_locations"] += len(found - target)
                if side == "before":
                    outcome = "detected" if found & target else "missed"
                else:
                    outcome = "false_alarms" if found & target else "clear"
            row[side] = outcome
            results[outcome] += 1
        results["complete_pairs"] += not {"incomplete", "missing"}.intersection(row.values())
        outcomes.append(row)
    return dict(counts=results, outcomes=outcomes)


def compare(pairs, files, other=None):
    local = {key: review(data) if data is not None else None for key, data in files.items()}
    result = {"anti_slop": grade(pairs, local)}
    if other is not None:
        common = [p for p in pairs if all(local.get(p[s]["sha256"]) is not None and
                                         other.get(p[s]["sha256"]) is not None for s in SIDES)]
        result["submitted"] = grade(pairs, other)
        first, second = grade(common, local), grade(common, other)
        joint = {"both": 0, "anti_slop_only": 0, "submitted_only": 0, "neither": 0}
        for index, row in enumerate(first["outcomes"]):
            left = row["before"] == "detected"
            right = second["outcomes"][index]["before"] == "detected"
            if left:
                joint["both" if right else "anti_slop_only"] += 1
            else:
                joint["submitted_only" if right else "neither"] += 1
        result["same_complete_pairs"] = {
            "anti_slop": first["counts"], "submitted": second["counts"], "detections": joint,
            "fixes": [p["fix"] for p in common],
        }
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mirrors", type=Path, help="Local folder with Python.git, click.git and pytest.git")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--packet", type=Path, help="Prepare a private folder of unlabeled snapshots")
    modes.add_argument("--compare", type=Path, help="Compare a second set of blinded observations")
    args = parser.parse_args(argv)
    try:
        pairs = manifest()
        files = snapshots(args.mirrors.resolve(), pairs)
        if args.packet:
            packet(args.packet, files)
            return 0
        other = submission(args.compare, files) if args.compare else None
        result = compare(pairs, files, other)
        print(json.dumps(result, indent=2))
        if any(result[name]["counts"]["complete_pairs"] != len(pairs)
               for name in ("anti_slop", "submitted") if name in result):
            return 2
    except (OSError, ValueError, RecursionError):
        print("Check the mirrors, packet directory and submission format in README.md.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
