#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Start an index entry for a GitHub repository.

    python3 scripts/new_entry.py owner/name --domain writing --kind skill
    python3 scripts/new_entry.py owner/name --path skills/pptx --domain slides --kind skill

Fetches stars, license and last push, then writes index/<domain>/owner--name.json
with a summary and verdict for you to fill in. The validator rejects the entry
until both are written.
"""
from __future__ import annotations

import argparse
import sys
from datetime import date

from common import INDEX_DIR, entry_filename, load_config, repo_stats, write_entry


def main() -> int:
    config = load_config()
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("repo", help="owner/name")
    parser.add_argument("--domain", required=True, choices=[d["id"] for d in config["domains"]])
    parser.add_argument("--kind", required=True, choices=config["kinds"])
    parser.add_argument("--tier", default="notable", choices=config["tiers"])
    parser.add_argument("--path", help="folder inside the repository, when the entry is one skill "
                                       "of a larger collection (for example skills/pptx)")
    args = parser.parse_args()

    live = repo_stats(args.repo)
    if live is None:
        print(f"{args.repo} not found on GitHub", file=sys.stderr)
        return 1
    today = date.today().isoformat()
    entry = {
        "repo": live["full_name"],
        **({"path": args.path.strip("/")} if args.path else {}),
        "domain": args.domain,
        "kind": args.kind,
        "tier": args.tier,
        "license": live["license"] or "none",
        "languages": ["en"],
        "summary": "TODO one plain sentence: what it does. Upstream says: " + live["description"][:120],
        "verdict": "TODO one plain sentence: why it earns a place, or the caveat a reader should know.",
        "evidence": "none",
        "added": today,
        "stats": {"stars": live["stars"], "pushed": live["pushed"],
                  "archived": live["archived"], "checked": today},
    }
    path = INDEX_DIR / args.domain / entry_filename(entry)
    if path.exists():
        print(f"{path} already exists", file=sys.stderr)
        return 1
    write_entry(path, entry)
    print(f"wrote {path}\nFill in summary, verdict and evidence, then run:\n"
          "  python3 scripts/build_index.py && python3 scripts/build_site.py && python3 scripts/validate.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
