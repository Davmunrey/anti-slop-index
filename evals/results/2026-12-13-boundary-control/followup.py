# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Score extra Python pairs separately, keeping IDs for inspection."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
DIGESTS = {
    "reserved.json": "9cf06419642521c37f36ecf65ce8123e1026079d6b1af92d1140b6e503d7b9c1",
    "followup.json": "f49c8b44c76f3a4f17dcb449332b96025f1f39dfd8273a8728a9b2aca6b5ae25",
}
observe = runpy.run_path(str(HERE / "measure.py"))["observe"]


def load_pairs(path):
    data = path.read_text(encoding="utf-8").encode("utf-8")
    if hashlib.sha256(data).hexdigest() != DIGESTS[path.name]:
        raise ValueError(f"{path.name} changed")
    return json.loads(data)


def measure(pairs, review=observe):
    """Count complete pairs only. Any advice on a fix matters, even at another line."""
    groups = {}
    for pair in pairs:
        before, after = review(pair["before"]), review(pair["after"])
        rule, key = pair["rule"], pair["id"]
        row = groups.setdefault(rule, dict(pairs=0, hits=[], other={}, after={}, incomplete=[]))
        row["pairs"] += 1
        if before is None or after is None:
            row["incomplete"].append(key)
            continue
        target = (rule, pair["line"])
        if target in before:
            row["hits"].append(key)
        other = before - {target}
        if other:
            row["other"][key] = sorted(other)
        if after:
            row["after"][key] = sorted(after)
    return groups


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parents[2]))
    scores = {name: measure(load_pairs(HERE / name)) for name in DIGESTS}
    print(json.dumps(scores, indent=2, sort_keys=True))
    sys.exit(int(any(row["incomplete"] for groups in scores.values() for row in groups.values())))
