# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check one local pair of source strings without opening the example's file."""
import json
import stat
import uuid
from pathlib import Path

from . import business, web
from .ai_transport import invalid_number, unique_fields

_INVALID = ("Use one regular UTF-8 JSON file up to 64 KiB with version 1, one example "
            "and nonempty original and corrected source strings.")


def _read(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > business.LIMIT:
        raise ValueError
    with web.existing_file(path, info, "rb") as stream:
        raw = stream.read(business.LIMIT + 1)
    if len(raw) > business.LIMIT:
        raise ValueError
    pair = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields, parse_constant=invalid_number)
    if not isinstance(pair, dict) or set(pair) != {"version", "example", "original", "corrected"}:
        raise ValueError
    for key in ("original", "corrected"):
        if not isinstance(pair[key], str) or not pair[key].strip() or "\0" in pair[key]:
            raise ValueError
    manifest = {"version": pair["version"], "cases": [pair["example"]]}
    groups = business.parse(json.dumps(manifest, allow_nan=False).encode())
    return pair, groups[pair["example"]["file"]]


def _check_version(source, examples):
    report = {"status": "passed", "findings": [], "examples_checked": 0}
    outcomes = business.apply(report, source.encode(), examples)
    report["result"] = outcomes.get(1, "unknown")
    if report["examples_checked"] != 1 or report["result"] == "unknown":
        report["status"] = "incomplete"
    return report


def check_versions(original, corrected, examples, *, rule="LOGIC001", line=None):
    """A local pair supplies no reference line. Bundled pairs must also match that line."""
    before = _check_version(original, examples)
    after = _check_version(corrected, examples)
    hits = before["findings"]
    if before["status"] == "incomplete" or after["status"] == "incomplete":
        status = "incomplete"
    elif (before["status"] == "findings" and before["result"] == "mismatch"
          and len(hits) == 1 and hits[0]["rule"] == rule and hits[0]["case"] == 1
          and (line is None or hits[0]["line"] == line)
          and after["status"] == "passed" and after["result"] == "match" and not after["findings"]):
        status = "matched"
    else:
        status = "mismatch"
    return {"original": before, "corrected": after, "status": status}


def replay(path):
    """Return private inputs and real reports separately. Only public_summary is for sharing."""
    try:
        pair, examples = _read(Path(path))
        return pair, check_versions(pair["original"], pair["corrected"], examples)
    except (OSError, ValueError, RecursionError, OverflowError):
        raise ValueError(_INVALID) from None


def public_summary(check):
    """Use a fresh random ID per export. Keep the two snippets and contract private."""
    data = {"version": 1, "scope": "business-replay", "replay_id": uuid.uuid4().hex, "status": check["status"]}
    for name in ("original", "corrected"):
        report = check[name]
        data[name] = {key: report[key] for key in ("status", "result", "examples_checked")}
        data[name]["findings"] = [{"rule": f["rule"], "case": f["case"], "line": f["line"]}
                                  for f in report["findings"]]
    return data
