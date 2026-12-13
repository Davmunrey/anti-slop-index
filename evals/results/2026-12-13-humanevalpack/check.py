# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Look for static review signals on paired HumanEvalPack edits. Never run the samples."""
import argparse
import difflib
import hashlib
import json
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scorer import review_diff, verify

REVISION = "e17a8f6470264286bc6a52eb8263582083bf3bf6"
DATA = Path("evaluation/create/humaneval-x/data")
PACKS = {
    "python": ("Python", "py", "b1376d72be4bd016a62ad043d9de3846edb8d63edf1222da802a31330c14c3a7"),
    "js": ("JavaScript", "js", "04c86c1fac5f33818d9187cba278ed1dfc66cc259372dd8342126aa580fb7569"),
    "java": ("Java", "java", "a8d077d300bbdc2eda91e1a733deb2944678bce8fcc7eb272214626516768cc1"),
    "go": ("Go", "go", "0ee2cdca46d70afb33d913a0d4b205624fe4ded2f28c2efdb241727221837993"),
    "rust": ("Rust", "rs", "01ece28eaf490d7af037ce53095083dacfd38022cf5b82662ccb78024dc269a1"),
    "cpp": ("CPP", "cpp", "891a390c1b9d2cb85dd8fbebcf1d88dbdd565734a6b2b3259f9ddb3fe95e33d7"),
}
LIMIT = 1024 * 1024
TASKS = 164


def read_pack(path, language, digest):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > LIMIT:
        raise ValueError
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError
    rows = [json.loads(line) for line in data.splitlines()]
    if len(rows) != TASKS:
        raise ValueError
    required = ("bug_type", "declaration", "buggy_solution", "canonical_solution", "test")
    for number, row in enumerate(rows):
        if (row["task_id"] != f"{language}/{number}" or row["buggy_solution"] == row["canonical_solution"]
                or not all(isinstance(row[k], str) and row[k] for k in required)):
            raise ValueError
    return rows


def edits(before, after):
    # Keep one alignment for both sides, with the same blob, line and patch
    # bounds as a local review. A pure omission has no target on the buggy side.
    review_diff.unified_patch(before, after, "snippet")
    matcher = difflib.SequenceMatcher(None, review_diff._lines(before), review_diff._lines(after))
    removed, added = set(), set()
    for tag, a, b, c, d in matcher.get_opcodes():
        if tag != "equal":
            removed.update(range(a + 1, b + 1))
            added.update(range(c + 1, d + 1))
    return removed, added


def inspect(suffix, source, changed):
    inputs = verify.ReviewInputs()
    inputs.select_added = changed.intersection
    report = verify.check_input("snippet." + suffix, source.encode(), inputs)
    inputs.finish([report])
    if report["status"] == "incomplete":
        return {"error": "unavailable"}
    if (any(report.get(key) for key in ("edge_checks_limited", "calls_limited", "duplicates_limited"))
            or any(item["rule"] == "invalid-syntax" for item in report["findings"])
            or suffix == "py" and not report.get("edge_checks")
            or suffix not in ("py", "js") and not report.get("checks")):
        return {"error": "unsupported"}
    signals = {"edit": [], "other": []}
    for kind in ("findings", "advice"):
        for item in report.get(kind, []):
            location = "edit" if item["line"] in changed else "other"
            signals[location].append([kind, item["rule"], item["line"]])
    return signals


def evaluate(row, suffix):
    header = ("package sample\n" + row["import"] if suffix == "go" else "") + row["declaration"]
    before, after = header + row["buggy_solution"], header + row["canonical_solution"]
    removed, added = edits(before, after)
    return {"task_id": row["task_id"], "bug_type": row["bug_type"], "no_target": not removed,
            "original": inspect(suffix, before, removed), "reference": inspect(suffix, after, added)}


def summarize(cases):
    counts = {"total": len(cases), "unavailable": 0, "unsupported": 0, "checked": 0, "no_target": 0,
              "original_edit": 0, "reference_edit": 0, "reference_anywhere": 0,
              "candidate_finding": 0, "candidate_advice_only": 0}
    for case in cases:
        original, reference = case["original"], case["reference"]
        errors = {original.get("error"), reference.get("error")}
        if "unavailable" in errors or "unsupported" in errors:
            counts["unavailable" if "unavailable" in errors else "unsupported"] += 1
            continue
        counts["checked"] += 1
        counts["no_target"] += case["no_target"]
        counts["original_edit"] += bool(original["edit"])
        counts["reference_edit"] += bool(reference["edit"])
        counts["reference_anywhere"] += bool(reference["edit"] or reference["other"])
        if not reference["edit"]:
            # A repeated warning on an unchanged line is weak evidence.
            persistent = {rule for _, rule, _ in reference["other"]}
            fresh = {kind for kind, rule, _ in original["edit"] if rule not in persistent}
            if fresh:
                counts["candidate_finding" if "findings" in fresh else "candidate_advice_only"] += 1
    return counts


def run(root):
    # Check every input before starting even one linter.
    groups = {name: read_pack(root / DATA / lang / "data/humanevalpack.jsonl", name, digest)
              for lang, (name, _, digest) in PACKS.items()}
    cases = {name: [evaluate(row, suffix) for row in groups[name]] for name, suffix, _ in PACKS.values()}
    families = {}
    for rows in cases.values():
        for case in rows:
            families.setdefault(case["bug_type"], []).append(case)
    return {"revision": REVISION, "languages": {name: summarize(rows) for name, rows in cases.items()},
            "by_bug_type": {kind: summarize(rows) for kind, rows in families.items()}, "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    if not verify.inspect_types("sample.java", "class Sample {}"):
        print("Install ast-grep-py and set ANTI_SLOP_AST=1.", file=sys.stderr)
        return 2
    try:
        report = run(args.checkout)
    except (OSError, ValueError):
        print(f"Expected the six unmodified HumanEvalPack files from OctoPack {REVISION}.", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 2 if any(group["unavailable"] for group in report["languages"].values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
