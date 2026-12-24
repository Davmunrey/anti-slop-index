# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Build docs/bench/index.html, the public scores of our reviews on known defects.

Every number is computed here from the findings and labels that evals/leaderboard.json
names, with the same rules as `slop-code bench`. Nothing on the page is typed by hand.
Standard library only.
"""
import html
import json
import sys
from pathlib import Path

from common import REPO_URL, ROOT
import site_frame

sys.path.insert(0, str(ROOT))
from scorer import review_bench  # noqa: E402

DATA = ROOT / "evals" / "leaderboard.json"
_TEXT = ("reviewer", "hardware", "cost")
CSS = """
.bench .table{overflow-x:auto;margin:1rem 0 2rem}
.bench table{border-collapse:collapse;width:100%;font-size:.95rem}
.bench th,.bench td{border-bottom:1px solid var(--line,#ddd);padding:.45rem .5rem;text-align:left;vertical-align:top}
.bench td.num{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.bench .note,.bench td small{color:var(--grey)}
.bench td small{display:block}
.bench ol li{margin:.35rem 0}
"""


def _path(name):
    """Accept only files and folders inside the repository, named relative to its root."""
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        raise ValueError(f"{name!r} must be a path inside the repository.")
    path = (ROOT / name).resolve()
    if ROOT.resolve() not in path.parents:
        raise ValueError(f"{name!r} must be a path inside the repository.")
    return path


def _bench(name, read):
    """Read a file with the same size limit and JSON checks as `slop-code bench`, and name the
    file when it fails. The command keeps its error generic; this page is built from our own data."""
    path = _path(name)
    try:
        return read(path)
    except review_bench.BenchError as error:
        raise ValueError(f"{name!r}: {error}") from None


def _load(name, shape=None):
    """Read a file and, when given, check its shape. A failure names the file."""
    return _bench(name, lambda path: (shape or (lambda data: data))(review_bench._read(path)))


def score(entry, truth):
    """Score one entry with its own labels and with the strict labels."""
    tool, findings = _load(entry["findings"], review_bench.load_findings)
    labels = _bench(entry["labels"], review_bench._labels) if entry.get("labels") else {}
    strict = _bench(entry["strict"], review_bench._labels) if entry.get("strict") else labels
    report = review_bench.score(truth, findings, labels=labels, tool=tool)
    harsh = review_bench.score(truth, findings, labels=strict, tool=tool)
    return {"report": report, "strict_report": harsh}


def rows(data=None):
    """Return each set with its scored entries, best recall first."""
    data = data if data is not None else json.loads(DATA.read_text(encoding="utf-8"))
    ids = [item.get("id") for item in data["sets"]]
    if any(not isinstance(name, str) or not name for name in ids) or len(set(ids)) != len(ids):
        raise ValueError("Each set needs its own id as text.")
    # Compare the raw values, so a set of 1 cannot pass as the set "1" and then drop out.
    unknown = [entry.get("set") for entry in data["entries"] if entry.get("set") not in ids]
    if unknown:
        raise ValueError(f"Entries name a set that does not exist: {', '.join(map(repr, unknown))}.")
    result = []
    for item in data["sets"]:
        truth = _load(item["truth"], review_bench.load_truth)
        scored = []
        for entry in data["entries"]:
            if entry["set"] != item["id"]:
                continue
            if any(not isinstance(entry.get(key), str) or not entry[key] for key in _TEXT):
                raise ValueError("Each entry needs a reviewer, hardware and cost.")
            if not isinstance(entry.get("run"), str) or not entry["run"].startswith("https://"):
                raise ValueError("Each entry needs a link to the run that produced it.")
            if not isinstance(entry.get("note", ""), str):
                raise ValueError("A note must be text.")
            scored.append(dict(entry, **score(entry, truth)))
        if not scored:
            raise ValueError(f"Set {item['id']!r} has no entries.")
        if not _path(item["about"]).is_dir():
            raise ValueError(f"Set {item['id']!r} must link to a folder in the repository.")
        scored.sort(key=lambda e: (-e["report"]["detected"], -e["strict_report"]["detected"], e["reviewer"]))
        result.append(dict(item, entries=scored, defects=len(truth)))
    return result


def headline(sets=None):
    """Return the one entry marked as the headline. It must be on the holdout, so the landing page
    never shows a development score or another reviewer's row under the free review's name."""
    sets = rows() if sets is None else sets
    marked = [(item, entry) for item in sets for entry in item["entries"] if entry.get("headline") is True]
    if len(marked) != 1 or marked[0][0]["id"] != "holdout":
        raise ValueError("Mark exactly one holdout entry as the headline.")
    return marked[0][1]


def introduced(sets=None):
    """Return the headline reviewer's entry on the set of commits that introduced a bug. The landing page
    shows it next to the headline, so the easier holdout never stands alone."""
    sets = rows() if sets is None else sets
    top = headline(sets)
    found = [entry for item in sets if item["id"] == "introduced" for entry in item["entries"]
             if entry["reviewer"] == top["reviewer"]]
    if len(found) != 1:
        raise ValueError("Give the headline reviewer exactly one entry on the introduced set.")
    return found[0]


def _percent(value):
    return "n/a" if value is None else f"{value * 100:.0f}%"


def _interval(pair):
    return "" if pair is None else f" ({pair[0] * 100:.0f}–{pair[1] * 100:.0f}%)"


def _row(entry):
    report, strict = entry["report"], entry["strict_report"]
    note = f'<small>{html.escape(entry["note"])}</small>' if entry.get("note") else ""
    run = entry["run"].rstrip("/").rsplit("/", 1)[-1]
    label = f"Run {run}" if run.isdigit() else "Run"
    cells = [
        ("", html.escape(entry["reviewer"]) + note),
        ("num", f'{report["detected"]} of {report["defects"]}{html.escape(_interval(report["recall_ci"]))}'),
        ("num", f'{strict["detected"]} of {strict["defects"]}'),
        ("num", _percent(report["precision"])),
        ("num", str(report["findings"])),
        ("", f'{html.escape(entry["hardware"])} · {html.escape(entry["cost"])}'),
        ("", f'<a href="{html.escape(entry["run"])}">{html.escape(label)}</a>'),
    ]
    return "<tr>" + "".join(f'<td class="{c}">{v}</td>' if c else f"<td>{v}</td>" for c, v in cells) + "</tr>"


def _table(item):
    head = ("<thead><tr><th>Reviewer</th><th>Right cause (95% interval)</th><th>Strict</th>"
            "<th>Correct findings</th><th>Findings</th><th>Runs on</th><th>Run</th></tr></thead>")
    body = "\n".join(_row(entry) for entry in item["entries"])
    about = f'{REPO_URL}/tree/HEAD/{html.escape(item["about"])}'
    return (f'<h2>{html.escape(item["title"])}</h2>\n<p class="note">{html.escape(item["note"])} '
            f'<a href="{about}">Method, outputs and labels</a>.</p>\n'
            f'<div class="table" role="region" tabindex="0" aria-label="{html.escape(item["title"])}">'
            f"<table>{head}\n<tbody>\n{body}\n</tbody></table></div>")


def build(base_css, mark, credit=None):
    sets = rows()
    tables = "\n".join(_table(item) for item in sets)
    guide = f"{REPO_URL}/blob/HEAD/examples/pr-review/models.md#score-a-reviewer-on-known-defects"
    return "\n".join([
        site_frame.start("Reviewer scores · Anti-Slop Index",
                         "Recall and precision of our code reviews on known defects, with every output and label "
                         "published.", "bench", CSS, base_css=base_css, mark=mark),
        site_frame.intro("Score any", "reviewer.",
                         "Each set is a list of real bugs that a later fix proved. A finding counts when it "
                         "points near the bug and a person agrees that it names the cause."),
        '<section class="bench paper" aria-label="Reviewer scores">',
        tables,
        "<h2>How to read it</h2>",
        "<p><strong>Right cause</strong> counts the bugs a reviewer found with a correct explanation. "
        "<strong>Strict</strong> also rejects claims that point at the right place with a vague or partly "
        "wrong account. <strong>Correct findings</strong> is the share of all findings that named a known "
        "bug with the right cause, so a finding about another real problem counts against it.</p>",
        "<h2>Score your own reviewer in private</h2>",
        "<p>This page lists only our own reviews. You can run the same cases on your machine.</p>",
        "<ol>",
        f'<li>Export your reviewer\'s comments on these pull requests as JSON or SARIF 2.1.0, with the file '
        f'and line of each finding. The <a href="{guide}">guide</a> shows the format.</li>',
        "<li>Score them with <code>slop-code bench</code> on the truth file of the set. Add "
        "<code>--markdown</code> for a table with 95% intervals. The command uploads nothing.</li>",
        "<li>Read each match before you compare it with <strong>Right cause</strong>. Without "
        "<code>--labels</code>, the command counts any finding close to the bug, even one that gives the wrong "
        "cause, so its scores can be higher than the ones on this page.</li>",
        "</ol>",
        "</section>",
        site_frame.footer(),
        "</body></html>",
    ])
