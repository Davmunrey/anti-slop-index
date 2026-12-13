# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Recount the recorded judgements. No model or renderer is involved."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(filename):
    return json.loads((HERE / filename).read_text(encoding="utf-8"))


def counts(rows, keys):
    if len(rows) != 3:
        raise ValueError("Expected three replies per task and instruction")
    for row in rows:
        if set(row) != set(keys) | {"evidence"} or not row["evidence"].strip():
            raise ValueError("Incomplete grade")
        if not all(isinstance(row[k], bool) for k in keys):
            raise ValueError("Grades must be boolean")
    totals = {k: sum(row[k] for row in rows) for k in keys}
    if "L" in keys:
        totals["L+C"] = sum(row["L"] and row["C"] for row in rows)
    return totals


def decisions(headers, posters, followup):
    """Apply the two plans in order. Never mix headers and posters from different tests."""
    old, new = headers
    first, second = posters
    changed = old["L+C"] < new["L+C"] or first["P"] < second["P"]
    safe = all(old[k] <= new[k] for k in ("L+C", "R", "F"))
    safe &= all(first[k] <= second[k] for k in ("P", "R", "F", "T"))
    poster_pass = followup["P"] >= 2 and all(followup[k] == 3 for k in "RFT")
    return changed and safe, poster_pass


def report(grades, arms, extra):
    if grades.keys() != arms.keys() or grades.keys() & extra.keys():
        raise ValueError("Mismatched or overlapping keys")
    tasks = {"llm-header": "RFLC", "jazz-poster": "RFTP"}
    original = {f"{task}.{n:02}" for task in tasks for n in range(1, 7)}
    new = {f"jazz-poster.{n:02}" for n in range(7, 10)}
    replies = {p.stem for p in (HERE / "replies").glob("*.svg")}
    if grades.keys() != original or extra.keys() != new or replies != original | new:
        raise ValueError("Unexpected or missing SVG or grade")

    def compare(task):
        rows = {"before": [], "after": []}
        for name, grade in grades.items():
            if name.startswith(task + "."):
                rows[arms[name]].append(grade)
        return counts(rows["before"], tasks[task]), counts(rows["after"], tasks[task])

    headers = compare("llm-header")
    posters = compare("jazz-poster")
    followup = counts(list(extra.values()), "RFTP")
    lines = ["| Brief and test | Instruction | R | F | T | P | L | C | L+C |",
             "|---|---|---|---|---|---|---|---|---|"]
    for task, label, row in [
        ("Header 1", "Original", headers[0]), ("Header 1", "Revision 1", headers[1]),
        ("Poster 1", "Original", posters[0]), ("Poster 1 and 2", "Revision 1", posters[1]),
        ("Poster 2", "Revision 2", followup),
    ]:
        values = " | ".join(str(row.get(k, "–")) for k in ("R", "F", "T", "P", "L", "C", "L+C"))
        lines.append(f"| {task} | {label} | {values} |")
    totals = [headers[i]["L+C"] + posters[i]["P"] for i in (0, 1)]
    lines.append(f"\nIn test 1, {totals[0]}/6 original drawings and {totals[1]}/6 revised drawings met the specificity test.")
    return "\n".join(lines), decisions(headers, posters, followup)


if __name__ == "__main__":
    table, decisions_met = report(read("grades.json"), read("arms.json"), read("poster-grades.json"))
    print(table)
    print("First revision accepted", decisions_met[0])
    print("Poster revision accepted", decisions_met[1])
