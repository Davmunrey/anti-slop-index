#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Run every scorer rule over text that people wrote, to find rules that misfire.

    python3 scripts/false_positives.py DOCS_DIR --domain writing
    python3 scripts/false_positives.py SRC_DIR --domain code --exclude "*/test/*"

Give it files you know a person wrote, such as documentation or source code
from before 2022. A rule that fires often on them is either a pattern people
use too, or a rule that matches something other than what its title says.
Read the examples to tell which. HTML files given for a prose domain are
reduced to their text first. Minified code is skipped. Standard library only.
"""
from __future__ import annotations

import argparse
import fnmatch
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scorer"))
import slop_score  # noqa: E402

PROSE_DOMAINS = {"writing", "writing-es", "writing-any", "chat-style"}
MINIFIED_LINE = 500  # characters; in code, a line this long was made by a build step


def html_to_text(source: str) -> str:
    """The prose a reader sees, with code and page navigation dropped, and headings and table cells kept as Markdown."""
    text = re.sub(r"(?is)<(script|style|pre|code|kbd|samp|var|nav|header|footer)\b.*?</\1>", " ", source)
    text = re.sub(r"(?is)<div class=\"nav(?:header|footer)\">.*?</div>", " ", text)  # DocBook page navigation
    text = re.sub(r"\s+", " ", text)  # a line break in the source is a space on the page
    text = re.sub(r"(?i)<(br|/p|/div|/h\d|/li|/tr|/dt|/dd)\b[^>]*>", "\n", text)
    text = re.sub(r"(?i)<t[dh]\b[^>]*>", " | ", text)  # cells keep a separator, as in a Markdown table
    text = re.sub(r"(?i)<h(\d)\b[^>]*>", lambda m: "\n" + "#" * int(m.group(1)) + " ", text)
    text = re.sub(r"(?i)<li\b[^>]*>", "\n- ", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return "\n".join(" ".join(line.split()) for line in text.splitlines())


def files_under(paths: list[str], excludes: list[str]):
    for raw in paths:
        path = Path(raw)
        for f in sorted(path.rglob("*")) if path.is_dir() else [path]:
            if f.is_file() and ".git" not in f.parts and not any(fnmatch.fnmatch(str(f), p) for p in excludes):
                yield f


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", help="files or folders written by people")
    parser.add_argument("--domain", required=True, choices=slop_score.available_domains())
    parser.add_argument("--exclude", action="append", default=[], help="glob of paths to skip; repeatable")
    parser.add_argument("--suffix", action="append", default=[], help="only read files with this suffix; repeatable")
    parser.add_argument("--examples", type=int, default=3, help="examples to print per rule")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    rules = slop_score.load_rules(args.domain)
    unit, size, read, skipped = rules["unit"], 0, 0, 0
    found = {r["id"]: {"title": r["title"], "hits": 0, "files": 0, "examples": []} for r in rules["rules"]}
    for f in files_under(args.paths, args.exclude):
        if args.suffix and f.suffix not in args.suffix:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        if args.domain == "code" and max((len(line) for line in text.splitlines()), default=0) > MINIFIED_LINE:
            skipped += 1
            continue
        if args.domain in PROSE_DOMAINS and f.suffix in (".html", ".htm"):
            text = html_to_text(text)
        read += 1
        if unit == "words":
            size += len(slop_score._WORD.findall(slop_score.prose_view(text)))
        else:
            size += sum(1 for line in text.splitlines() if line.strip())
        for rule in rules["rules"]:
            hits = slop_score.find_hits(text, rule, unit)
            if not hits:
                continue
            entry = found[rule["id"]]
            entry["hits"] += len(hits)
            entry["files"] += 1
            if len(entry["examples"]) < args.examples:
                entry["examples"].append(f"{f}: {' '.join(hits[0].group(0).split())[:80]}")

    per = 1000 if unit == "words" else 100
    for entry in found.values():
        entry["rate"] = round(entry["hits"] / max(size, 1) * per, 3)
    if args.json:
        print(json.dumps({"domain": args.domain, "files": read, "skipped": skipped, "size": size,
                          "unit": unit, "rules": found}, indent=2))
        return 0
    print(f"{args.domain}: {read} files, {size} {unit}" + (f", {skipped} minified files skipped" if skipped else ""))
    print(f"hits per {per} {unit}; a rule's allowance forgives that many before it counts\n")
    allowance = {r["id"]: r.get("allowance", 0) for r in rules["rules"]}
    for rid, entry in sorted(found.items(), key=lambda kv: -kv[1]["rate"]):
        if entry["hits"]:
            print(f"{rid} {entry['title']}: {entry['hits']} hits in {entry['files']} files, "
                  f"{entry['rate']} per {per} (allowance {allowance[rid]})")
            for example in entry["examples"]:
                print(f"    {example}")
    quiet = [rid for rid, entry in found.items() if not entry["hits"]]
    print(f"\nno hits: {' '.join(quiet) if quiet else 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
