# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Run the public static verifier against small pairs. The sample text never runs."""
from pathlib import Path
import tempfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scorer.verify import review  # noqa: E402

# Each label describes the intended contract. Test both sides even when no lint rule covers it.
PAIRS = [
    ("Python name", "py",
     "def subtotal(price, discount):\n    return price - disc\n",
     "def subtotal(price, discount):\n    return price - discount\n"),
    ("Independent lists", "py",
     "def add(item, bag=[]):\n    bag.append(item)\n    return bag\n",
     "def add(item, bag=None):\n    if bag is None:\n        bag = []\n    bag.append(item)\n    return bag\n"),
    ("Runtime quantity check", "py",
     "def count(n):\n    assert n > 0\n    return n\n",
     "def count(n):\n    if n <= 0:\n        raise ValueError\n    return n\n"),
    ("Remove dead import", "py",
     "import decimal\n\ndef total(items):\n    return sum(items)\n",
     "def total(items):\n    return sum(items)\n"),
    ("No breakpoint", "js",
     "export function sum(a, b) { debugger; return a + b; }",
     "export function sum(a, b) { return a + b; }"),
    ("No unused binding", "ts",
     "const spare = 2; export const max = 10;",
     "export const max = 10;"),
    ("Valid TS syntax", "ts",
     "export const size: number = ;",
     "export const size: number = 4;"),
    ("Render plain text", "jsx",
     "export function Title({text}) {return <p dangerouslySetInnerHTML={{__html:text}}/>}",
     "export function Title({text}) {return <p>{text}</p>}"),
    ("Subtract the discount", "py",
     "def subtotal(price, discount):\n    return price + discount\n",
     "def subtotal(price, discount):\n    return price - discount\n"),
    ("Include the last day", "py",
     "def days(last):\n    return list(range(1, last))\n",
     "def days(last):\n    return list(range(1, last + 1))\n"),
    ("Convert minutes to seconds", "ts",
     "export const seconds = (minutes: number) => minutes / 60;",
     "export const seconds = (minutes: number) => minutes * 60;"),
    ("Include the threshold", "js",
     "export const qualifies = (n, minimum) => n > minimum;",
     "export const qualifies = (n, minimum) => n >= minimum;"),
]


def run():
    totals = [0, 0]
    with tempfile.TemporaryDirectory() as folder:
        for label, ext, original, corrected in PAIRS:
            path = Path(folder) / ("sample." + ext)
            row = [label]
            for i, source in enumerate((original, corrected)):
                path.write_text(source, encoding="utf-8")
                result = review(str(path))
                if result["status"] == "incomplete":
                    raise SystemExit(result["reason"] + " " + result["next_step"])
                rules = sorted({item["rule"] for item in result["findings"]})
                totals[i] += bool(rules)
                row.append(", ".join(rules) or "—")
            print("| " + " | ".join(row) + " |")
    print(f"Flagged {totals[0]}/{len(PAIRS)} originals and {totals[1]}/{len(PAIRS)} corrections.")


if __name__ == "__main__":
    run()
