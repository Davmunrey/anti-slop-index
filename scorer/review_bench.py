# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Score any code reviewer against known defects with the same rules for every tool.

The truth file lists defects by case, file and line. Each findings file holds one
tool's output, either as JSON or as SARIF 2.1.0. A finding detects a defect when it
names the same file, the same case if both give one, and a line range within the
tolerance of a labelled line. Each finding can detect at most one defect.

Recall is detected defects divided by known defects. Strict precision divides the
findings that detect a defect, plus findings a maintainer labelled valid, by every
finding in scope. Adjudicated precision leaves out unlabelled findings. A second
finding on a defect that is already detected counts as wrong in both. A finding
labelled invalid detects nothing, even at the right line, so a wrong cause earns no
credit. Both are
reported, with Wilson 95% intervals, so a small sample is never read as a firm score.
"""
import argparse
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

MAX_BYTES = 16 * 1024 * 1024
MAX_ROWS = 100_000
DEFAULT_TOLERANCE = 3
_LANGUAGES = {
    ".py": "python", ".pyi": "python", ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript",
    ".cjs": "javascript", ".ts": "typescript", ".tsx": "typescript", ".mts": "typescript",
    ".cts": "typescript", ".vue": "vue", ".svelte": "svelte", ".go": "go", ".rs": "rust", ".java": "java",
    ".kt": "kotlin", ".rb": "ruby", ".php": "php", ".cs": "csharp", ".c": "c", ".h": "c", ".cc": "cpp",
    ".cpp": "cpp", ".hpp": "cpp", ".swift": "swift", ".scala": "scala",
}
_INVALID = "Supply a truth file and findings files as JSON or SARIF 2.1.0 with project-relative paths."


class BenchError(ValueError):
    """A static explanation that is safe to print."""


def _read(path):
    path = Path(path)
    try:
        if not path.is_file() or path.stat().st_size > MAX_BYTES:
            raise BenchError(_INVALID)
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        raise BenchError(_INVALID) from None


def _path(value):
    if not isinstance(value, str) or not value or len(value) > 1024:
        raise BenchError(_INVALID)
    name = unquote(value.removeprefix("file://")) if value.startswith("file://") else value
    name = name.replace("\\", "/").removeprefix("./")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or not name.isprintable():
        raise BenchError(_INVALID)
    return path.as_posix()


def _line(value):
    if type(value) is not int or not 1 <= value <= 10_000_000:
        raise BenchError(_INVALID)
    return value


def language(name):
    return _LANGUAGES.get(PurePosixPath(name).suffix.lower(), "other")


def _case(row):
    case = row.get("case")
    if case is None:
        return None
    if not isinstance(case, str) or not case or len(case) > 256:
        raise BenchError(_INVALID)
    return case


def load_truth(data):
    """Accept {"defects": [...]} or a manifest of historical fixes like evals/results/*/pairs.json."""
    if isinstance(data, dict) and "defects" in data:
        rows, manifest = data["defects"], False
    elif isinstance(data, dict) and "rows" in data:
        rows, manifest = data["rows"], True
    elif isinstance(data, list):
        rows, manifest = data, True
    else:
        raise BenchError(_INVALID)
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
        raise BenchError(_INVALID)
    defects, seen = [], set()
    for row in rows:
        if not isinstance(row, dict):
            raise BenchError(_INVALID)
        if manifest:
            if not isinstance(row.get("repo"), str) or not isinstance(row.get("commit"), str):
                raise BenchError(_INVALID)
            case = f'{row["repo"]}@{row["commit"][:12]}'
            ident, name = f'{case}:{row.get("path")}', row.get("path")
        else:
            case = _case(row)
            ident, name = row.get("id"), row.get("file")
        lines = row.get("lines")
        if not isinstance(ident, str) or not ident or ident in seen:
            raise BenchError(_INVALID)
        if not isinstance(lines, list) or not 1 <= len(lines) <= 1000:
            raise BenchError(_INVALID)
        seen.add(ident)
        name = _path(name)
        tongue = row.get("language") or language(name)
        if not isinstance(tongue, str):
            raise BenchError(_INVALID)
        defects.append({"id": ident, "case": case, "file": name,
                        "lines": sorted({_line(n) for n in lines}), "language": tongue})
    return defects


def _dict(value):
    return value if isinstance(value, dict) else {}


def _sarif(data):
    runs = data.get("runs")
    if data.get("version") != "2.1.0" or not isinstance(runs, list):
        raise BenchError(_INVALID)
    tool, findings = None, []
    for run in runs:
        if not isinstance(run, dict) or not isinstance(run.get("results", []), list):
            raise BenchError(_INVALID)
        driver = run.get("tool", {}).get("driver", {}) if isinstance(run.get("tool"), dict) else {}
        tool = tool or (driver.get("name") if isinstance(driver, dict) else None)
        case = run.get("properties", {}).get("case") if isinstance(run.get("properties"), dict) else None
        for result in run.get("results", []):
            locations = result.get("locations") if isinstance(result, dict) else None
            if not locations or not isinstance(locations, list):
                continue
            physical = _dict(_dict(locations[0]).get("physicalLocation"))
            region, artifact = _dict(physical.get("region")), _dict(physical.get("artifactLocation"))
            uri = artifact.get("uri")
            message = _dict(result.get("message")).get("text", "")
            props = _dict(result.get("properties"))
            findings.append({"case": props.get("case", case), "file": unquote(uri) if isinstance(uri, str) else uri,
                             "line": region.get("startLine"), "end_line": region.get("endLine"),
                             "message": message, "kind": result.get("level", "warning"), "sarif": True})
    return tool, findings


def load_findings(data, fallback="tool"):
    """Return (tool name, normalized findings) from bench JSON, an advise report or SARIF."""
    if not isinstance(data, dict):
        raise BenchError(_INVALID)
    if "runs" in data:
        tool, rows = _sarif(data)
    else:
        tool, rows = data.get("tool"), data.get("findings")
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise BenchError(_INVALID)
    tool = tool if isinstance(tool, str) and tool.strip() and len(tool) <= 200 and tool.isprintable() else fallback
    findings = []
    for row in rows:
        if not isinstance(row, dict):
            raise BenchError(_INVALID)
        if row.get("sarif") and row.get("line") is None:
            # A SARIF result without a line cannot match a defect, but it still counts as output.
            name = _path(row["file"]) if row.get("file") is not None else ""
            findings.append({"key": hashlib.sha256(("\0".join((name, str(len(findings))))).encode()).hexdigest()[:16],
                             "case": None, "file": name, "line": None, "end_line": None,
                             "kind": str(row.get("kind") or "warning")[:40], "message": ""})
            continue
        start = _line(row.get("line"))
        end = row.get("end_line")
        end = start if end is None else _line(end)
        if end < start:
            raise BenchError(_INVALID)
        name, case = _path(row.get("file")), _case(row)
        message = row.get("message", row.get("claim", ""))
        message = message if isinstance(message, str) else ""
        kind = row.get("kind", row.get("severity", "finding"))
        kind = kind if isinstance(kind, str) and kind else "finding"
        key = hashlib.sha256("\0".join((case or "", name, str(start), message)).encode()).hexdigest()[:16]
        findings.append({"key": key, "case": case, "file": name, "line": start, "end_line": end,
                         "kind": kind[:40], "message": message[:600]})
    return tool.strip(), findings


def _hits(finding, defect, tolerance):
    # The caller only pairs findings and defects in the same file.
    if finding["case"] is not None and defect["case"] is not None and finding["case"] != defect["case"]:
        return False
    low, high = finding["line"] - tolerance, finding["end_line"] + tolerance
    return any(low <= n <= high for n in defect["lines"])


def _match(findings, defects, tolerance):
    """Maximum one-to-one matching, so the order of findings never changes the score."""
    by_file = defaultdict(list)
    for j, defect in enumerate(defects):
        by_file[defect["file"]].append(j)
    edges = [[j for j in by_file.get(f["file"], ())
              if f["line"] is not None and not f.get("vetoed") and _hits(f, defects[j], tolerance)]
             for f in findings]
    owner = {}
    for start in range(len(findings)):
        # Iterative augmenting path search, so a long chain cannot exhaust the stack.
        parent, seen, stack = {}, set(), [(start, iter(edges[start]))]
        while stack:
            i, options = stack[-1]
            j = next((j for j in options if j not in seen), None)
            if j is None:
                stack.pop()
                continue
            seen.add(j)
            parent[j] = i
            if j not in owner:
                while j is not None:
                    i = parent[j]
                    previous = next((k for k, v in owner.items() if v == i), None)
                    owner[j] = i
                    j = previous
                break
            stack.append((owner[j], iter(edges[owner[j]])))
    return {i: j for j, i in owner.items()}, edges


def wilson(hits, total, z=1.96):
    if not total:
        return None
    p = hits / total
    centre = (p + z * z / (2 * total)) / (1 + z * z / total)
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return [round(max(0.0, centre - margin), 4), round(min(1.0, centre + margin), 4)]


def _ratio(hits, total):
    return round(hits / total, 4) if total else None


def score(defects, findings, labels=None, tolerance=DEFAULT_TOLERANCE, tool="tool"):
    labels = labels or {}
    cases = {d["case"] for d in defects if d["case"] is not None}
    scoped = [f for f in findings if not cases or f["case"] is None or f["case"] in cases]
    # A maintainer can reject a finding at the right line with the wrong cause. It then detects nothing.
    scoped = [dict(f, vetoed=labels.get(f["key"]) == "invalid") for f in scoped]
    matched, edges = _match(scoped, defects, tolerance)
    detected = set(matched.values())
    valid = invalid = duplicates = 0
    unmatched = []
    for i, finding in enumerate(scoped):
        if i in matched:
            continue
        if edges[i]:
            duplicates += 1
            continue
        label = labels.get(finding["key"])
        if label == "valid":
            valid += 1
        elif label == "invalid":
            invalid += 1
        else:
            unmatched.append({k: finding[k] for k in ("key", "case", "file", "line")})
    total, good = len(scoped), len(matched) + valid
    recall, precision = _ratio(len(detected), len(defects)), _ratio(good, total)
    f1 = round(2 * recall * precision / (recall + precision), 4) if recall and precision else 0.0
    languages = defaultdict(lambda: {"defects": 0, "detected": 0, "findings": 0, "matched": 0})
    for j, defect in enumerate(defects):
        languages[defect["language"]]["defects"] += 1
        languages[defect["language"]]["detected"] += j in detected
    for i, finding in enumerate(scoped):
        languages[language(finding["file"])]["findings"] += 1
        languages[language(finding["file"])]["matched"] += i in matched
    kinds = defaultdict(lambda: {"findings": 0, "matched": 0})
    for i, finding in enumerate(scoped):
        kinds[finding["kind"]]["findings"] += 1
        kinds[finding["kind"]]["matched"] += i in matched
    return {
        "tool": tool, "tolerance": tolerance, "defects": len(defects), "detected": len(detected),
        "recall": recall, "recall_ci": wilson(len(detected), len(defects)),
        "findings": total, "out_of_scope": len(findings) - total, "matched": len(matched),
        "duplicates": duplicates, "labelled_valid": valid, "labelled_invalid": invalid,
        "unlabelled": len(unmatched), "precision": precision, "precision_ci": wilson(good, total),
        "precision_adjudicated": _ratio(good, good + invalid + duplicates), "f1": f1,
        "by_language": dict(sorted(languages.items())), "by_kind": dict(sorted(kinds.items())),
        "missed": [d["id"] for j, d in enumerate(defects) if j not in detected],
        "matches": [{"key": scoped[i]["key"], "defect": defects[j]["id"], "line": scoped[i]["line"]}
                    for i, j in sorted(matched.items())],
        "to_label": unmatched,
    }


def _labels(path):
    if path is None:
        return {}
    data = _read(path)
    rows = data.get("labels") if isinstance(data, dict) else None
    if not isinstance(rows, dict) or any(v not in ("valid", "invalid") for v in rows.values()):
        raise BenchError(_INVALID)
    return rows


def _percent(value):
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _interval(pair):
    return "n/a" if pair is None else f"{pair[0] * 100:.0f}–{pair[1] * 100:.0f}%"


def markdown(reports):
    order = sorted(reports, key=lambda r: (-(r["f1"] or 0), -(r["recall"] or 0), r["tool"]))
    rows = ["| Tool | Recall | 95% CI | Strict precision | 95% CI | Adjudicated precision | F1 | Findings | Unlabelled |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in order:
        rows.append(f'| {r["tool"].replace("|", "/")} | {r["detected"]}/{r["defects"]} ({_percent(r["recall"])}) | '
                    f'{_interval(r["recall_ci"])} | {_percent(r["precision"])} | {_interval(r["precision_ci"])} | '
                    f'{_percent(r["precision_adjudicated"])} | {_percent(r["f1"])} | {r["findings"]} | '
                    f'{r["unlabelled"]} |')
    return "\n".join(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="slop-code bench", description=__doc__.split("\n\n")[0],
                                     allow_abbrev=False)
    parser.add_argument("truth", help="Known defects as JSON, or a manifest of historical fixes.")
    parser.add_argument("findings", nargs="+", help="One findings file per tool, as JSON or SARIF 2.1.0.")
    parser.add_argument("--labels", help="Maintainer labels for findings that match no known defect.")
    parser.add_argument("--tolerance", type=int, default=DEFAULT_TOLERANCE,
                        help=f"Lines of slack around a labelled line (default {DEFAULT_TOLERANCE}).")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true")
    output.add_argument("--markdown", action="store_true", help="Print a leaderboard table.")
    args = parser.parse_args(argv)
    try:
        if not 0 <= args.tolerance <= 50:
            raise BenchError("Choose a tolerance from 0 to 50 lines.")
        defects = load_truth(_read(args.truth))
        labels = _labels(args.labels)
        reports = []
        for path in args.findings:
            tool, findings = load_findings(_read(path), Path(path).stem)
            reports.append(score(defects, findings, labels, args.tolerance, tool))
    except BenchError as error:
        print(f"slop-code bench: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"reports": reports}, indent=2))
    elif args.markdown:
        print(markdown(reports))
    else:
        for r in reports:
            print(f'{r["tool"]} · recall {r["detected"]}/{r["defects"]} {_percent(r["recall"])} '
                  f'({_interval(r["recall_ci"])}) · strict precision {_percent(r["precision"])} '
                  f'· adjudicated {_percent(r["precision_adjudicated"])} · F1 {_percent(r["f1"])}')
            print(f'  {r["findings"]} findings · {r["matched"]} matched · {r["duplicates"]} duplicates · '
                  f'{r["unlabelled"]} unlabelled · {r["out_of_scope"]} outside the benchmark')
    return 0


if __name__ == "__main__":
    sys.exit(main())
