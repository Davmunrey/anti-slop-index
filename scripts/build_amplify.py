# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Stage only the static report viewer in a fresh Amplify build directory."""
from pathlib import Path
import sys

FILES = ("index.html", "app.css", "app.js")
OUTPUT = "review-public"


def build(root):
    source = root
    for part in ("examples", "amplify", "app"):
        source = source / part
        if source.is_symlink() or not source.is_dir():
            raise ValueError("Expected the static viewer directory.")
    assets = {}
    for name in FILES:
        path = source / name
        if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 2 * 1024 * 1024:
            raise ValueError(f"Invalid viewer asset: {name}")
        assets[name] = path.read_bytes()
    # Do not publish stale output or follow an existing destination link.
    output = root / OUTPUT
    output.mkdir()
    for name, content in assets.items():
        with (output / name).open("xb") as handle:
            handle.write(content)


def main():
    try:
        build(Path.cwd())
    except (OSError, ValueError):
        print("Build failed. Check the three viewer files and use a clean checkout.", file=sys.stderr)
        return 1
    print(f"Prepared {len(FILES)} files in {OUTPUT}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
