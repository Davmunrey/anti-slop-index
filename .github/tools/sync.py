# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check or update the CI tool versions without installing packages."""
import argparse
import json
import re
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
LINTERS = ("ruff", "oxlint", "ast-grep-py")
INSTALLS = {
    # Both the coverage and smoke tests install the parser.
    "ci": (*LINTERS, "ast-grep-py", "coverage", "playwright-core"),
    "review": LINTERS,
    "compare-prs": LINTERS,
    "cloud-tests": ("playwright-core",),
    "free-model-bench": LINTERS,
    "historical-review": ("ruff",),
    "review-evidence": LINTERS,
    "visual": ("playwright-core",),
}
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"


def unique(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("Duplicate tool or JSON key")
    return values


def versions():
    lines = (TOOLS / "requirements.txt").read_text(encoding="utf-8").splitlines()
    pip = unique([line.split("==") for line in lines])
    package = json.loads((TOOLS / "package.json").read_text(encoding="utf-8"), object_pairs_hook=unique)
    npm = package.pop("devDependencies")
    if package.pop("private") is not True or package != {"name": "anti-slop-ci-tools"}:
        raise ValueError("Expected a private package with only devDependencies")
    if pip.keys() != {"ast-grep-py", "coverage", "ruff"} or npm.keys() != {"oxlint", "playwright-core"}:
        raise ValueError("Unexpected CI tools")
    for ecosystem, tools in (("PyPI", pip), ("npm", npm)):
        for name, version in tools.items():
            if not isinstance(version, str) or not re.fullmatch(VERSION, version):
                raise ValueError(f"Expected an exact version for {name}")
            yield ecosystem, name, version


def changes():
    pins = list(versions())
    workflows = TOOLS.parent / "workflows"
    for workflow, tools in INSTALLS.items():
        path = workflows / f"{workflow}.yml"
        before = after = path.read_text(encoding="utf-8")
        for ecosystem, name, version in pins:
            installer, separator = ("python3 -m pip", "==") if ecosystem == "PyPI" else ("npm", "@")
            prefix = name + separator
            pattern = rf"(?m)^([ \t]*{installer} install\b[^#\n]*? ){re.escape(prefix)}{VERSION}(?!\S)"
            after, count = re.subn(pattern, rf"\g<1>{prefix}{version}", after)
            if count != tools.count(name):
                raise ValueError(f"Unexpected number of {name} pins in {path.name}")
        if after != before:
            yield path, after

    path = TOOLS.parents[1] / "scorer/advisories.py"
    before = after = path.read_text(encoding="utf-8")
    for ecosystem, name, version in pins:
        prefix = f'("{ecosystem}", "{name}", "'
        after, count = re.subn(rf'{re.escape(prefix)}{VERSION}"\)', f'{prefix}{version}")', after)
        if count != 1:
            raise ValueError(f"Expected one advisory pin for {name}")
    if after != before:
        yield path, after


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Update the workflow and advisory pins")
    args = parser.parse_args()
    updates = dict(changes())
    for path, content in updates.items():
        print(path.relative_to(TOOLS.parents[1]))
        if args.write:
            path.write_text(content, encoding="utf-8")
    if updates and not args.write:
        raise SystemExit("Run python3 .github/tools/sync.py --write and review the diff.")
