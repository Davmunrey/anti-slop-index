# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Render one GitHub comment from verify.review records, never raw linter output."""
import re
from itertools import islice
from urllib.parse import quote

MARKER = "<!-- anti-slop-review:v1 -->"
FINDING_LIMIT = 12
INCOMPLETE_LIMIT = 4
SECTIONS = {
    "changed": "On changed lines",
    "context": "Elsewhere in the file",
    "unknown": "Diff unavailable or incomplete",
}
REFERENCE = re.compile(
    r"https://(?:docs\.astral\.sh/ruff/rules/[a-z0-9-]+/|"
    r"oxc\.rs/docs/guide/usage/linter/rules/[a-z0-9-]+/[a-z0-9-]+\.html)"
)


def _count(n, noun):
    return f"{n} {noun}" + ("" if n == 1 else "s")


def _filename(name):
    # Encode Markdown delimiters, mentions, control characters and invisible Unicode.
    # Preserve the extension when a long name would dominate a comment.
    text = quote(name, safe="/ +", errors="replace")
    return text if len(text) <= 180 else text[:80] + "…" + text[-90:]


def _location(base, name, line, column):
    label = f"`{_filename(name)}:{line}:{column}`"
    path = quote(name, errors="replace")
    if len(path) > 512 or any(part in ("", ".", "..") for part in name.split("/")):
        return label
    return f"[{label}]({base}/{path}#L{line})"


def _advice(value):
    # Only the verifier's own short explanations belong here. Keep each on one line.
    return quote(value, safe=" .,'()/+-")[:300]


def _prioritized(files):
    """Preserve file and diagnostic order within each section without sorting a large report."""
    for scope, heading in SECTIONS.items():
        for result in files:
            for issue in result["findings"]:
                location = issue.get("scope")
                if location not in ("changed", "context"):
                    location = "unknown"
                if location == scope:
                    yield heading, result["file"], issue


def render(report, number, repository="Davmunrey/anti-slop-index"):
    """Build Markdown for a PR head. File names must be relative to the repository."""
    sha = report["sha"]
    if (type(number) is not int or number < 1 or not re.fullmatch(r"[a-fA-F0-9]{40}", sha)
            or not re.fullmatch(r"[A-Za-z0-9-]+/(?!\.{1,2}$)[A-Za-z0-9_.-]+", repository)):
        raise ValueError("Invalid pull request number, commit or repository.")
    files = report["files"]
    incomplete = [f for f in files if f["status"] == "incomplete"]
    checked = len(files) - len(incomplete)
    total = sum(len(f["findings"]) for f in files)
    skipped = report["unscanned"]
    counts = [f"{_count(checked, 'file')} checked", _count(total, "finding")]
    for n, label in ((len(incomplete), "incomplete"), (skipped, "skipped at the review limit"),
                     (report["unsupported"], "unsupported"), (report["removed"], "removed")):
        if n:
            counts.append(f"{n} {label}")

    rows = [MARKER, "### Anti-Slop review", "",
            f"PR #{number} · `{sha[:12]}` · " + " · ".join(counts), ""]
    if incomplete or skipped:
        rows.append("**Review incomplete.** Some files still need checking.")
    elif not checked:
        rows.append("**No files checked.** No supported source files were available.")
    elif not total:
        rows.append("The selected static checks found no issues in the files checked.")
    if checked:
        rows.append("Checks cover whole files, including lines outside the diff.")
        if total:
            rows.append("Findings may predate this PR, even on changed lines.")

    if incomplete:
        rows.extend(["", "#### Incomplete files", ""])
        for f in incomplete[:INCOMPLETE_LIMIT]:
            rows.append(f"- `{_filename(f['file'])}` — {_advice(f['reason'])}  ")
            rows.append(f"  **Next step** {_advice(f['next_step'])}")
        if len(incomplete) > INCOMPLETE_LIMIT:
            rows.extend(["", f"{_count(len(incomplete) - INCOMPLETE_LIMIT, 'incomplete file')} omitted."])

    if total:
        base = f"https://github.com/{repository}/blob/{sha}"
        section = None
        for heading, name, issue in islice(_prioritized(files), FINDING_LIMIT):
            if heading != section:
                rows.extend(["", f"#### {heading}", ""])
                section = heading
            location = _location(base, name, issue["line"], issue["column"])
            rule = "`" + quote(issue["rule"], safe="()") + "`"
            reference = issue["reference"]
            if REFERENCE.fullmatch(reference or ""):
                rule = f"[{rule}]({reference})"
            rows.append(f"1. {location} · {rule}  ")
            rows.append(f"   {_advice(issue['problem'])} **Fix** {_advice(issue['fix'])}")
        if total > FINDING_LIMIT:
            rows.extend(["", f"{_count(total - FINDING_LIMIT, 'more finding')} omitted."])

    if incomplete or skipped or total > FINDING_LIMIT:
        rows.extend(["", "To repeat locally at this commit, run `slop-code verify -- FILE ...` "
                     "with the changed source paths."])
    rows.extend(["", "Request another review with `@anti-slop review` or `/anti-slop review` "
                 "as a standalone comment in the PR conversation.", "", "— `github-actions[bot]`"])
    return "\n".join(rows)
