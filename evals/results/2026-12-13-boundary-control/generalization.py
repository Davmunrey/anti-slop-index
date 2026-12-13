# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review frozen pairs and valid programs without running sample code."""
import hashlib
import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIGESTS = {
    "blind-v7.json": "1bfe15b179c10abffca0235449649f4060737e752848397fc7f6963a658a4745",
    "controls-v7.json": "2e8dc0a80367868d008d0037a39b104fc11f2ea92d4b99b569181473291a77ac",
    "independent-v3.json": "b97c5f941fa87901f3aac72e48fc16fd49b74d31e0823c30fdc63b988f4b55ca",
    "blind-v4.json": "e10b8f4026488cb1da0138f3c60c07057b7f54712af271514c94c6e13c328c76",
    "controls.json": "b2e21f503976fa51304c7b6d7feaa8721c2de984daa9d0c16bd8b1b61c6e22d0",
    "blind-v5.json": "0e40b2f4951fc97375665cab61bc6115e8b1a82bd71ee1b777a09d0b9377ffdf",
    "blind-v6.json": "b640316ced735d803962120f472fe56c72c2344b563a579989128e9d30751f9b",
    "controls-v5.json": "ccdd916f17242e009a330e5155964ef9880ac0562f5f506ffee625736b8d872a",
    "controls-v6.json": "bd3f2a4a1a8103800174dc1b1efb27d04606b04f80c09478876808070653c353",
}
base = runpy.run_path(str(HERE / "measure.py"))
RULES = dict(base["RULES"])
RULES["denominator"] = RULES.pop("zero")


def load(path):
    data = path.read_text(encoding="utf-8").encode("utf-8")
    if hashlib.sha256(data).hexdigest() != DIGESTS[path.name]:
        raise ValueError(f"{path.name} changed")
    return json.loads(data)


def measure(cases, review=base["observe"]):
    """Count a hit once per complete pair. Keep every unexpected suggestion."""
    groups = {}
    for case in cases:
        key, cause = case["id"], case["cause"]
        group = groups.setdefault(cause, {"cases": 0, "hits": [], "misses": [], "other": {},
                                         "after": {}, "incomplete": []})
        group["cases"] += 1
        if "source" in case:
            signals = review(case["source"])
            if signals is None:
                group["incomplete"].append(key)
            elif signals:
                group["other"][key] = sorted(signals)
            continue
        before, after = (review(case[side]["source"]) for side in base["SIDES"])
        if before is None or after is None:
            group["incomplete"].append(key)
            continue
        targets = {(RULES[cause], line) for line in case["before"]["lines"]}
        group["hits" if before & targets else "misses"].append(key)
        if before - targets:
            group["other"][key] = sorted(before - targets)
        if after:
            group["after"][key] = sorted(after)
    return groups


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parents[2]))
    inputs = {name: load(HERE / name) for name in DIGESTS}
    scores = {name: measure(cases) for name, cases in inputs.items()}
    print(json.dumps(scores, indent=2, sort_keys=True))
    sys.exit(int(any(row["incomplete"] for groups in scores.values() for row in groups.values())))
