# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Count voluntary observations for the three review trials. No observations are bundled."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

LIMIT = 64 * 1024
FIELDS = {
    "change": {"project", "label", "outcome"},
    "decision": {"team", "outcome"},
    "project": {"returned"},
    "team": {"returned"},
    "attempt": {"outcome", "seconds"},
    "report": {"author", "outcome"},
}
OUTCOMES = {
    "change": ("alarm", "clear", "skipped", "incomplete"),
    "decision": ("right", "wrong", "incomplete"),
    "attempt": ("unaided", "assisted", "setup", "run", "interpret", "incomplete"),
    "report": ("replayed", "failed", "incomplete"),
}


class InvalidPilot(ValueError):
    """Input errors safe to show without identifying values."""


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise InvalidPilot("Repeated JSON key")
    return obj


def records(data):
    groups = {kind: {} for kind in FIELDS}
    seen = set()
    if not isinstance(data, list):
        raise InvalidPilot("Expected an array")
    for pos, row in enumerate(data, 1):
        kind = row.get("kind") if isinstance(row, dict) else None
        if not isinstance(kind, str) or kind not in FIELDS or set(row) != FIELDS[kind] | {"id", "kind"}:
            raise InvalidPilot(f"Check fields in row {pos}")
        for key in {"id", "project", "team", "author"}.intersection(row):
            if not isinstance(row[key], str) or not re.fullmatch("[0-9a-f]{12}", row[key]):
                raise InvalidPilot(f"Check identifiers in row {pos}")
        if row["id"] in seen:
            raise InvalidPilot(f"Repeated observation in row {pos}")
        if kind in OUTCOMES and row["outcome"] not in OUTCOMES[kind]:
            raise InvalidPilot(f"Check outcome in row {pos}")
        if kind == "change" and row["label"] not in ("control", "regression"):
            raise InvalidPilot(f"Check label in row {pos}")
        if kind in ("project", "team") and not isinstance(row["returned"], bool):
            raise InvalidPilot(f"Check return in row {pos}")
        if kind == "attempt" and (type(row["seconds"]) is not int or not 1 <= row["seconds"] <= 86400):
            raise InvalidPilot(f"Check duration in row {pos}")
        seen.add(row["id"])
        groups[kind][row["id"]] = row
    return groups


def returns(rows, participants):
    if rows.keys() - participants:
        raise InvalidPilot("Return without a matching participant")
    return {"returned": sum(row["returned"] for row in rows.values()),
            "unknown_returns": len(participants) - len(rows)}


def result(counts, targets, pending):
    met = all(counts[key] >= minimum for key, minimum in targets.items())
    status = "pending" if pending else "met" if met else "missed"
    return dict(status=status, counts=counts, targets=targets)


def changes(rows, followups):
    projects = {row["project"] for row in rows}
    defects = Counter(row["outcome"] for row in rows if row["label"] == "regression")
    controls = Counter(row["outcome"] for row in rows if row["label"] == "control")
    regressions, rewrites = sum(defects.values()), sum(controls.values())
    if max(regressions, rewrites) > 10:
        raise InvalidPilot("At most ten changes per label")
    counts = dict(projects=len(projects), regressions=regressions, controls=rewrites,
                  detected=defects["alarm"], missed=defects["clear"],
                  skipped_regressions=defects["skipped"], incomplete_regressions=defects["incomplete"],
                  clear_controls=controls["clear"], false_alarms=controls["alarm"],
                  skipped_controls=controls["skipped"], incomplete_controls=controls["incomplete"],
                  **returns(followups, projects))
    targets = dict(projects=3, regressions=10, controls=10, detected=8, clear_controls=10, returned=2)
    return result(counts, targets, len(rows) < 20 or counts["unknown_returns"] or
                  defects["incomplete"] or controls["incomplete"])


def decisions(rows, followups):
    teams = Counter(row["team"] for row in rows)
    if len(teams) > 3 or max(teams.values(), default=0) > 5:
        raise InvalidPilot("At most three teams and five pairs per team")
    citations = Counter(row["outcome"] for row in rows)
    counts = dict(teams=len(teams), complete=citations["right"] + citations["wrong"],
                  right=citations["right"], wrong=citations["wrong"], incomplete=citations["incomplete"],
                  **returns(followups, set(teams)))
    return result(counts, dict(teams=3, complete=15, right=12, returned=2),
                  counts["complete"] < 15 or counts["unknown_returns"])


def adoption(attempts, reports):
    if len(attempts) > 10 or len({row["author"] for row in reports}) != len(reports):
        raise InvalidPilot("Use ten first attempts at most and one report per contributor")
    users = Counter(row["outcome"] for row in attempts)
    on_time = sum(row["outcome"] == "unaided" and row["seconds"] <= 300 for row in attempts)
    pairs = Counter(row["outcome"] for row in reports)
    counts = dict(attempts=len(attempts), unaided_in_time=on_time, late=users["unaided"] - on_time,
                  assisted=users["assisted"], stopped_setup=users["setup"], stopped_run=users["run"],
                  stopped_interpret=users["interpret"], incomplete_attempts=users["incomplete"],
                  reports=len(reports), replayed=pairs["replayed"], failed=pairs["failed"],
                  incomplete_reports=pairs["incomplete"])
    return result(counts, dict(attempts=10, unaided_in_time=8, replayed=2),
                  len(attempts) < 10 or len(reports) < 2 or users["incomplete"] or pairs["incomplete"])


def scorecard(data):
    groups = records(data)
    return {"A": changes(groups["change"].values(), groups["project"]),
            "B": decisions(groups["decision"].values(), groups["team"]),
            "C": adoption(groups["attempt"].values(), groups["report"].values())}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", nargs="?", type=Path, help="Local JSON file. Omit for an empty scorecard.")
    path = parser.parse_args(argv).pilot
    try:
        data = []
        if path is not None:
            if not path.is_file():
                raise OSError
            with path.open("rb") as source:
                raw = source.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise InvalidPilot("File exceeds 64 KiB")
            data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
        print(json.dumps(scorecard(data), indent=2))
    except InvalidPilot as exc:
        print(f"{exc}. See scorecard.md.", file=sys.stderr)
        return 2
    except (OSError, ValueError, RecursionError):
        print("Expected a readable UTF-8 JSON file. See scorecard.md.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
