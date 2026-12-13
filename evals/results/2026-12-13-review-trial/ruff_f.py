# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Turn a blind packet into a local Ruff F baseline without reading the label file."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scorer.verify_python import check_python  # noqa: E402


def baseline(folder):
    result = {}
    for path in sorted(folder.glob("*.txt")):
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 128 * 1024:
            raise ValueError
        data = path.read_bytes()
        if path.stem != hashlib.sha256(data).hexdigest():
            raise ValueError
        try:
            issues = check_python(data.decode("utf-8"), ".py")
        except (OSError, ValueError, subprocess.TimeoutExpired):
            result[path.stem] = None
            continue
        if any(i["rule"] == "invalid-syntax" for i in issues):
            result[path.stem] = None
            continue
        findings = {(i["line"], "name" if i["rule"] == "F821" else "other")
                    for i in issues if i["rule"].startswith("F")}
        result[path.stem] = [dict(line=n, cause=c) for n, c in sorted(findings)]
    return result


if __name__ == "__main__":
    print(json.dumps(baseline(Path(sys.argv[1]))))
