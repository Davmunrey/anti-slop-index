#!/usr/bin/env python3
"""Count the words in each file given on the command line."""

import argparse
import sys


def count_words(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return sum(len(line.split()) for line in f)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Count the words in each file.")
    parser.add_argument("files", nargs="+", help="files to count")
    args = parser.parse_args(argv)

    total = 0
    status = 0
    for path in args.files:
        try:
            count = count_words(path)
        except OSError as e:
            print(f"{path}: {e.strerror}", file=sys.stderr)
            status = 1
            continue
        total += count
        print(f"{count:>8} {path}")

    if len(args.files) > 1:
        print(f"{total:>8} total")
    return status


if __name__ == "__main__":
    sys.exit(main())
