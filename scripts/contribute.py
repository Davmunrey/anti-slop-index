# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Plan a contribution from file names. No checks, edits, downloads or model calls.

    python3 scripts/contribute.py
    python3 scripts/contribute.py --staged
    python3 scripts/contribute.py --base main --json
    python3 scripts/contribute.py scorer/rules/writing-es.json

Run in a trusted checkout. The default includes staged, unstaged and untracked
files, except ignored files. Git discovery requires Git with --no-lazy-fetch.
Explicit paths need no Git and may name files you plan to add or remove.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scorer import slop_score, verify_compare  # noqa: E402
_INDEX = "python3 scripts/build_index.py"
_SITE = "python3 scripts/build_site.py"
_REQUIRED = ["python3 scripts/validate.py", "python3 -m unittest discover -s tests"]


def _git(*args):
    # Use the same Git reader as the verifier. Don't download missing objects,
    # run a file system monitor, invoke an external diff or refresh the index.
    return verify_compare._git("--no-optional-locks", "-c", "core.fsmonitor=false",
                               "-c", "protocol.allow=never", *args)


def changed(base, staged):
    if Path.cwd().resolve() != ROOT:
        raise ValueError
    # Keep both the old and new names of a move across contribution areas.
    diff = ["diff", "--name-only", "-z", "--no-renames", "--no-ext-diff", "--no-textconv",
            "--ignore-submodules=dirty"]
    if base is not None:
        oid = verify_compare._commit(base)
        raw = _git(*diff, "--merge-base", oid, "HEAD", "--")
    else:
        raw = _git(*diff, "--cached", "--")
        if not staged:
            raw += _git("ls-files", "-z", "--modified", "--others", "--exclude-standard")
    if raw and not raw.endswith("\0"):
        raise ValueError
    return raw.split("\0")[:-1]


def plan(paths):
    paths = sorted(set(paths))
    rebuild, checks, checklist = [], [], []
    if paths:
        checks.extend(_REQUIRED)
        checklist.append("Explain the effect, report checks you skipped and remove private data from examples and logs.")

    def touches(*prefixes):
        return any(name.startswith(prefixes) for name in paths)

    skills = touches("skills/")
    rules = touches("scorer/rules/")
    editor = rules or touches("scorer/slop_score.py", "scripts/web_rules.py", "scripts/review", "docs/review/")
    site = touches("docs/", "scripts/build_site.py", "scripts/site_frame.py", "scripts/skill_picker.py",
                   "scripts/compare_page.py", "scripts/trends_page.py", "scripts/examples.py", "evals/compare.json")
    samples = touches("scorer/console/", "scorer/console_reports.py", "examples/console/shipping.json",
                      "examples/maintenance/fee.json", "scorer/case_replay.py",
                      "anti-slop.contracts.json", "examples/pr-review/checkout/shipping.ts",
                      "research/star-history/bootstrap.json", "assets/favicon.svg", "assets/social-preview.png")
    if skills or touches("index/", "scripts/build_index.py", "scripts/common.py", "evals/results/"):
        rebuild.append(_INDEX)
    if rebuild or editor or site or samples or any(re.fullmatch(r"scripts/.*\.(css|js|html)", name) for name in paths):
        rebuild.append(_SITE)
    if "README.md" in paths:
        checklist.append("Keep manual README edits outside the generated sections.")
    if touches("docs/") or any(re.fullmatch(r"index/[^/]+\.md", name) for name in paths):
        checklist.append("Edit the sources for generated pages. Rebuild and inspect the resulting diff.")
    if any(re.fullmatch(r"index/[^/]+/[^/]+\.json", name) for name in paths):
        checklist.append("Cite the main files you read. Disclose ownership and leave your own verdict to a maintainer.")
    if rules:
        checklist.append("Cite two independent sources. Add two positive and two negative examples, cover every "
                         "alternative and include a human near miss.")
        for area in _areas(paths, r"scorer/rules/([a-z][a-z0-9-]*)\.json"):
            checklist.append(f"Read the hits on human work. Replace FOLDER in "
                             f"python3 scripts/false_positives.py FOLDER --domain {area}")
    if skills:
        checklist.append("Keep the body under 800 words. Retain the credit and cite two sources per new instruction "
                         "in SOURCES.md. Exclude shell commands and external links.")
        checklist.append("Compare three runs before and after with the same model and prompts. Paste both tables "
                         "and note lost facts. Live evaluations use your model account. A dry run only lists jobs.")
        for area in _areas(paths, r"skills/anti-slop-([a-z][a-z0-9-]*)/.*"):
            if (ROOT / f"evals/prompts/{area}.json").is_file() and (ROOT / f"skills/anti-slop-{area}/SKILL.md").is_file():
                checks.append(f"python3 evals/run_evals.py --domain {area} --runs 3 --dry-run")
            else:
                checklist.append(f"Check the skill and evaluation prompts for {area} before comparing runs.")
    if editor:
        checks.append("python3 scripts/check_web_rules.py --evals")
        checklist.append("Compare browser and Python scores with Node 18 or newer.")
    if _SITE in rebuild and (editor or site or touches("scripts/")):
        checks.append("python3 scripts/check_site_browser.py firefox")
        checklist.append("Try the changed pages at phone and desktop widths. The browser check also accepts google-chrome.")
    if touches("scorer/console", "Dockerfile", "compose.yaml", ".dockerignore"):
        checklist.append("Test console sign-in, permissions and persistence with a disposable database and test keys.")
    if touches("examples/amplify/app/", "tests/amplify_browser.cjs"):
        if _SITE not in rebuild:
            rebuild.append(_SITE)
        checks.append("node tests/amplify_browser.cjs")
        checklist.append("Use an invented comparison. Check that opening a report makes no network requests.")
    if touches("scripts/build_amplify.py", "examples/amplify/amplify.yml", "examples/amplify/customHttp.yml"):
        checklist.append("Use a clean checkout to test the hosting build. Check the three files and response headers.")
    if touches("Formula/"):
        checklist.append("Check the pinned commit and review the macOS install job for the proposed formula.")
    if touches("bin/", "package.json", "tests/test_npx.cjs"):
        checks.append("node tests/test_npx.cjs")
    if touches("scripts/", "tests/", "evals/", "bin/", "action.yml") or any(
            name.startswith("scorer/") and not name.startswith("scorer/rules/") for name in paths):
        checklist.append("Add a regression test for the changed behavior and check one failure case.")
    if touches(".github/workflows/"):
        checklist.append("Explain any changes to workflow permissions, secrets or third-party actions for the maintainer.")
    return {"paths": paths, "rebuild": rebuild, "checks": checks, "checklist": checklist}


def _areas(paths, pattern):
    # Only literal domain names may appear in suggested commands.
    return sorted({match[1] for name in paths if (match := re.fullmatch(pattern, name))})


def render(report):
    count = len(report["paths"])
    if not count:
        return "No changed paths found. Try --base main for committed changes or pass file names."
    mode = {"paths": "explicit selection", "commits": "committed changes", "staged": "staged changes",
            "worktree": "working tree"}[report["mode"]]
    lines = [f"Contribution plan for {mode} ({count} path{'s' if count != 1 else ''}). No checks ran."]
    for key, title, prefix in (("rebuild", "Save manual edits first. These commands rewrite generated files.", "  "),
                               ("checks", "Run from the repository root", "  "),
                               ("checklist", "Before opening the pull request", "- [ ] ")):
        if report[key]:
            lines.extend(["", title, *(prefix + value for value in report[key])])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--base", metavar="REF", help="commits since the merge base of a local ref and HEAD")
    mode.add_argument("--staged", action="store_true", help="only changes staged for the next commit")
    parser.add_argument("--json", action="store_true", help="include all selected file names, which may be private")
    parser.add_argument("paths", nargs="*", help="repository-relative paths instead of Git discovery")
    args = parser.parse_args(argv)
    if args.paths:
        if args.staged or args.base is not None:
            parser.error("Choose explicit paths or a Git mode.")
        paths = [name.removeprefix("./") for name in args.paths]
        if any(re.match(r"[/\\]|[a-zA-Z]:", name) or "\\" in name or
               any(part in ("", ".", "..") for part in name.split("/")) for name in paths):
            parser.error("Use repository-relative file names with forward slashes.")
        source = "paths"
    else:
        source = "commits" if args.base is not None else "staged" if args.staged else "worktree"
        try:
            paths = changed(args.base, args.staged)
        except (OSError, ValueError, slop_score.GitError):
            parser.error("Could not read local changes. Check the Git version, ref and history, or pass paths.")
    report = dict(mode=source, **plan(paths))
    print(json.dumps(report, indent=2) if args.json else render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
