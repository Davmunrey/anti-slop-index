#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check everything a pull request can break. CI runs this; run it before you push.

    python3 scripts/validate.py

Checks index entries, scorer rules (each rule is tested against its own
examples, and every alternative in a pattern or in its ignore pattern needs an
example), skills (size budget, credit line, no commands or outside links),
that the README tables and the site in docs/ are current, and that our own
docs pass our own scorer.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scorer"))

import build_index  # noqa: E402
import build_site  # noqa: E402
import slop_score  # noqa: E402
from common import (CREDIT_MARK, INDEX_DIR, README, REPO_URL, ROOT, RULES_DIR,  # noqa: E402
                    SKILLS_DIR, entry_filename, entry_identity, load_config, load_entries)

SKILL_WORD_BUDGET = 800      # words in a SKILL.md body; the point of this project is small skills
DESCRIPTION_LIMIT = 1024     # Agent Skills limit for the description field
TEXT_LIMITS = (30, 220)      # characters allowed in an entry's summary and verdict
DOC_MAX_SCORE = 6.0          # our docs must stay under this on the writing rules
DOGFOOD_DOCS = ["README.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md", "AGENTS.md",
                "REVIEW.md", "CHANGELOG.md", "BRAND.md", "PRODUCT.md", "THREAT_MODEL.md",
                "index/README.md", "scorer/README.md", "evals/README.md"]

I18N_DIR = ROOT / "i18n"
TRANSLATION_RE = re.compile(r"^README\.[a-z]{2,3}(?:-[A-Z]{2})?\.md$")
_LINK = re.compile(r"\]\(([^)\s]+)\)|\b(?:src|srcset)=\"([^\"]+)\"")
_CODE_BLOCK = re.compile(r"^```.*?^```", re.S | re.M)
REPO_RE = re.compile(r"^[\w.-]+/[\w.-]+$")
RULE_ID_RE = re.compile(r"^[A-Z]{1,2}\d{3}$")
EVASION_RE = re.compile(r"bypass(es|ing)?\s+(ai\s+)?detect|undetectab|turnitin|watermark\s+remov", re.I)
SKILL_COMMAND_RE = re.compile(
    r"\b(curl|wget|npx|npm\s+(i|install)|pip3?\s+install|brew\s+install|sudo|rm\s+-rf|bash\s+-c|eval)\b")
SKILL_INJECTION_RE = re.compile(
    r"ignore (all |any )?(previous|prior|above) instructions|disregard (the )?(system|previous)", re.I)
URL_RE = re.compile(r"https?://[^\s)>\"']+")

errors: list[str] = []


def fail(where, message: str) -> None:
    errors.append(f"{where}: {message}")


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def writing_rules():
    return slop_score.load_rules("writing") if (RULES_DIR / "writing.json").exists() else None


def check_index() -> None:
    config = load_config()
    domains = {d["id"] for d in config["domains"]}
    rules = writing_rules()
    seen: dict[str, str] = {}
    for path, entry in load_entries():
        where = rel(path)
        for key in ("domain", "kind", "tier", "license", "summary", "verdict", "evidence", "added"):
            if not entry.get(key):
                fail(where, f"missing \"{key}\"")
        if errors and errors[-1].startswith(where):
            continue
        if entry.get("repo"):
            if not REPO_RE.match(entry["repo"]):
                fail(where, "\"repo\" must look like owner/name")
            path_in_repo = entry.get("path", "")
            if path_in_repo and (path_in_repo.startswith("/") or ".." in path_in_repo
                                 or "://" in path_in_repo):
                fail(where, "\"path\" must be a folder inside the repository, such as skills/pptx")
        elif not (entry.get("url") and entry.get("slug") and entry.get("title")):
            fail(where, "give \"repo\", or \"url\" + \"slug\" + \"title\" for a non-GitHub resource")
            continue
        if entry["domain"] not in domains:
            fail(where, f"unknown domain \"{entry['domain']}\"")
        if path.parent.name != entry["domain"]:
            fail(where, f"file is in {path.parent.name}/ but says domain \"{entry['domain']}\"")
        if path.name != entry_filename(entry):
            fail(where, f"file should be named {entry_filename(entry)}")
        for key, allowed in (("kind", "kinds"), ("evidence", "evidence"), ("tier", "tiers")):
            if entry[key] not in config[allowed]:
                fail(where, f"\"{key}\" must be one of {config[allowed]}")
        try:
            date.fromisoformat(entry["added"])
        except ValueError:
            fail(where, "\"added\" must be a date like 2026-12-07")
        identity = entry_identity(entry)
        if identity in seen:
            fail(where, f"duplicate of {seen[identity]}")
        seen[identity] = where
        if "github_license" in entry:
            if not entry.get("repo"):
                fail(where, "\"github_license\" needs \"repo\"")
            elif not (isinstance(entry["github_license"], str) and entry["github_license"]):
                fail(where, "\"github_license\" must be what GitHub reports, such as \"custom\"")
            elif entry["github_license"] == entry["license"]:
                fail(where, "\"github_license\" equals \"license\"; remove it")
        if "languages" in entry and not (isinstance(entry["languages"], list) and entry["languages"]):
            fail(where, "\"languages\" must be a non-empty list such as [\"en\"]")
        if "make_it_yours" in entry and not isinstance(entry["make_it_yours"], str):
            fail(where, "\"make_it_yours\" must be a sentence")
            continue
        for key in [k for k in ("summary", "verdict", "make_it_yours") if k in entry]:
            text = entry[key]
            if not TEXT_LIMITS[0] <= len(text) <= TEXT_LIMITS[1]:
                fail(where, f"\"{key}\" is {len(text)} characters; keep it between "
                            f"{TEXT_LIMITS[0]} and {TEXT_LIMITS[1]}")
            if "TODO" in text:
                fail(where, f"\"{key}\" still says TODO")
            if EVASION_RE.search(text):
                fail(where, f"\"{key}\" describes detector or watermark evasion, which the index "
                            "does not list (see CONTRIBUTING.md)")
            if rules:
                for rule in rules["rules"]:
                    if rule.get("weight", 1) >= 2 and slop_score.find_hits(text, rule, "words"):
                        fail(where, f"\"{key}\" trips writing rule {rule['id']} ({rule['title']})")


def regex_branches(pattern: str) -> list[str]:
    """Split a pattern at each "|" that is outside every group and character class."""
    branches, start, depth, in_class, i = [], 0, 0, False, 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\":
            i += 2
            continue
        if in_class:
            in_class = ch != "]"
        elif ch == "[":
            in_class = True
            i += 1 if pattern[i + 1:i + 2] == "^" else 0
            i += 1 if pattern[i + 1:i + 2] == "]" else 0  # "]" first in a class is a literal
        elif ch in "()":
            depth += 1 if ch == "(" else -1
        elif ch == "|" and depth == 0:
            branches.append(pattern[start:i])
            start = i + 1
        i += 1
    return branches + [pattern[start:]]


def untested_branches(rule: dict, unit: str) -> list[str]:
    """Alternatives of a regex rule that none of the rule's should_match examples reaches."""
    branches = regex_branches(rule["regex"])
    if len(branches) < 2:
        return []
    flags = rule["_re"].flags
    missing = []
    for n, branch in enumerate(branches):
        # Empty groups in front keep the numbers of any back-reference inside the branch.
        before = re.compile("|".join(branches[:n]), flags).groups if n else 0
        probe = dict(rule, _re=re.compile("()" * before + branch, flags))
        if not any(slop_score.find_hits(s, probe, unit) for s in rule.get("should_match", [])):
            missing.append(branch)
    return missing


def unused_ignore_branches(rule: dict, unit: str) -> list[str]:
    """Alternatives of a rule's ignore pattern that remove no hit from any should_not_match example."""
    if not rule.get("ignore"):
        return []
    bare = {k: v for k, v in rule.items() if k != "ignore"}
    branches = regex_branches(rule["ignore"])
    flags = rule["_re"].flags
    unused = []
    for n, branch in enumerate(branches):
        before = re.compile("|".join(branches[:n]), flags).groups if n else 0
        probe = dict(rule, ignore="()" * before + branch)
        if not any(len(slop_score.find_hits(s, probe, unit)) < len(slop_score.find_hits(s, bare, unit))
                   for s in rule.get("should_not_match", [])):
            unused.append(branch)
    return unused


def check_rules() -> None:
    seen: dict[str, str] = {}
    for path in sorted(RULES_DIR.glob("*.json")):
        where = rel(path)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            fail(where, f"not valid JSON: {exc}")
            continue
        if data.get("domain") != path.stem:
            fail(where, f"\"domain\" must be \"{path.stem}\"")
        unit = data.get("unit")
        if unit not in ("words", "lines"):
            fail(where, "\"unit\" must be \"words\" or \"lines\"")
            continue
        for rule in data.get("rules", []):
            rid = rule.get("id", "?")
            tag = f"{where} {rid}"
            if not RULE_ID_RE.match(rid):
                fail(tag, "id must look like W001")
            if rid in seen:
                fail(tag, f"id already used in {seen[rid]}")
            seen[rid] = where
            for key in ("title", "why", "sources", "should_match", "should_not_match"):
                if not rule.get(key):
                    fail(tag, f"missing \"{key}\"")
            sources = rule.get("sources") or []
            if len(sources) == 1 and not str(sources[0]).startswith(("http://", "https://")):
                fail(tag, "\"sources\" needs two independent sources, or a link to data")
            for key in ("should_match", "should_not_match"):
                if len(rule.get(key) or []) == 1:
                    fail(tag, f"\"{key}\" needs at least two examples")
            if ("phrases" in rule) == ("regex" in rule):
                fail(tag, "give exactly one of \"phrases\" or \"regex\"")
                continue
            if not 0 < rule.get("weight", 1) <= 5:
                fail(tag, "\"weight\" must be above 0 and at most 5")
            try:
                rule["_re"] = slop_score.compile_rule(rule)
            except (re.error, KeyError) as exc:
                fail(tag, f"pattern does not compile: {exc}")
                continue
            for sample in rule.get("should_match", []):
                if not slop_score.find_hits(sample, rule, unit):
                    fail(tag, f"should match but does not: {sample!r}")
            for sample in rule.get("should_not_match", []):
                if slop_score.find_hits(sample, rule, unit):
                    fail(tag, f"should not match but does: {sample!r}")
            if "regex" in rule:
                for branch in untested_branches(rule, unit):
                    fail(tag, f"no should_match example reaches the alternative {branch!r}")
            for branch in unused_ignore_branches(rule, unit):
                fail(tag, f"no should_not_match example shows the ignore alternative {branch!r} at work")


def split_skill(text: str):
    match = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", text, re.S)
    if not match:
        return None, text
    meta = {}
    for line in match.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip("\"'")
    return meta, match.group(2)


def check_skills() -> None:
    if not SKILLS_DIR.exists():
        return
    for folder in sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir()):
        skill = folder / "SKILL.md"
        where = rel(skill)
        if not skill.exists():
            fail(rel(folder), "missing SKILL.md")
            continue
        meta, body = split_skill(skill.read_text(encoding="utf-8"))
        if meta is None:
            fail(where, "missing front matter (--- name / description ---)")
            continue
        if meta.get("name") != folder.name:
            fail(where, f"front matter name must be \"{folder.name}\"")
        description = meta.get("description", "")
        if not description:
            fail(where, "front matter needs a description")
        if len(description) > DESCRIPTION_LIMIT:
            fail(where, f"description is {len(description)} characters; limit is {DESCRIPTION_LIMIT}")
        words = len(body.split())
        if words > SKILL_WORD_BUDGET:
            fail(where, f"body is {words} words; the budget is {SKILL_WORD_BUDGET}. "
                        "Cut or merge a rule before adding one.")
        if CREDIT_MARK not in body or REPO_URL not in body:
            fail(where, f"must end with the credit line naming {CREDIT_MARK} and {REPO_URL}")
        if SKILL_COMMAND_RE.search(body):
            fail(where, "skills must not contain shell or install commands: "
                        f"found \"{SKILL_COMMAND_RE.search(body).group(0)}\"")
        if SKILL_INJECTION_RE.search(body):
            fail(where, "contains instruction-override wording")
        for url in URL_RE.findall(body):
            if not url.startswith(REPO_URL):
                fail(where, f"skills must not link outside this repository: {url} "
                            "(put references in SOURCES.md)")
        sources = folder / "SOURCES.md"
        if not sources.exists() or not sources.read_text(encoding="utf-8").strip():
            fail(rel(folder), "missing SOURCES.md crediting where the rules come from")


def check_generated() -> None:
    text = README.read_text(encoding="utf-8")
    overview = build_index.OVERVIEW
    if build_index.START not in text:
        fail("README.md", "index markers are missing")
    elif not overview.exists() or build_index.AREAS_START not in overview.read_text(encoding="utf-8"):
        fail(rel(overview), "the areas markers are missing")
    else:
        for path in build_index.outdated():
            fail(rel(path), "out of date: run python3 scripts/build_index.py")
    for path in build_site.stale_files():
        fail(rel(path), "out of date: run python3 scripts/build_site.py")


def check_translations() -> None:
    """Each translated README keeps the links, code blocks and credit line of i18n/SOURCE.md,
    and i18n/README.md lists exactly the translations that exist."""
    source = I18N_DIR / "SOURCE.md"
    if not source.exists():
        return
    src = source.read_text(encoding="utf-8")
    links, code = link_targets(src), _CODE_BLOCK.findall(src)
    credit = next((line for line in src.splitlines() if line.startswith("> Based on Anti-Slop Index")), None)
    for target in links:
        if not re.match(r"[a-z]+:|#", target) and not (I18N_DIR / target.split("#")[0]).exists():
            fail("i18n/SOURCE.md", f"link to {target}, which does not exist")
    listing_path = I18N_DIR / "README.md"
    listing = listing_path.read_text(encoding="utf-8") if listing_path.exists() else ""
    listed = set(re.findall(r"\]\((README\.[\w-]+\.md)\)", listing))
    for path in sorted(I18N_DIR.glob("README.*.md")):
        where = rel(path)
        if not TRANSLATION_RE.match(path.name):
            fail(where, "name a translation README.<language code>.md, such as README.pt-BR.md")
            continue
        text = path.read_text(encoding="utf-8")
        if link_targets(text) != links:
            fail(where, "its links differ from i18n/SOURCE.md: keep every link target, in the same order")
        if _CODE_BLOCK.findall(text) != code:
            fail(where, "its code blocks differ from i18n/SOURCE.md: copy them unchanged")
        if credit and credit not in text:
            fail(where, "keep the credit line in English, word for word")
        if path.name not in listed:
            fail(where, "not listed in i18n/README.md")
    for name in sorted(listed):
        if not (I18N_DIR / name).exists():
            fail("i18n/README.md", f"lists {name}, which does not exist")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for name in re.findall(r"\]\(i18n/([^)#\s]+)\)", readme):
        if not (I18N_DIR / name).exists():
            fail("README.md", f"links to i18n/{name}, which does not exist")


def link_targets(text: str) -> list[str]:
    """Targets of Markdown links and images, and of src and srcset attributes, in order."""
    return [a or b for a, b in _LINK.findall(text)]


def check_own_writing() -> None:
    rules = writing_rules()
    if not rules:
        return
    files = ([ROOT / name for name in DOGFOOD_DOCS] + sorted(SKILLS_DIR.glob("*/*.md"))
             + sorted((ROOT / "evals" / "results").glob("*/README.md")) + sorted(I18N_DIR.glob("*.md")))
    loaded = {"writing": rules}
    for path in files:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for start, end in build_index.QUOTED_REGIONS:  # generated tables quote other projects
            if start in text and end in text:
                text = text.split(start, 1)[0] + text.split(end, 1)[1]
        domain = slop_score.localise(["writing"], text)[0]  # a translation gets its language's rules
        if domain not in loaded:
            loaded[domain] = slop_score.load_rules(domain)
        result = slop_score.score_text(text, domain, loaded[domain])
        if result["score"] > DOC_MAX_SCORE:
            top = ", ".join(f"{f['id']} x{f['hits']}" for f in result["findings"][:4])
            fail(rel(path), f"scores {result['score']} on our own writing rules "
                            f"(limit {DOC_MAX_SCORE}): {top}")


def main() -> int:
    for check in (check_rules, check_index, check_skills, check_generated, check_translations,
                  check_own_writing):
        check()
    if errors:
        print(f"{len(errors)} problem(s):\n", file=sys.stderr)
        for line in errors:
            print("  " + line, file=sys.stderr)
        return 1
    entries = len(load_entries())
    rule_count = sum(len(json.loads(p.read_text(encoding="utf-8"))["rules"])
                     for p in RULES_DIR.glob("*.json"))
    skills = len(list(SKILLS_DIR.glob("*/SKILL.md")))
    print(f"ok: {entries} index entries, {rule_count} scorer rules, {skills} skills")
    return 0


if __name__ == "__main__":
    sys.exit(main())
