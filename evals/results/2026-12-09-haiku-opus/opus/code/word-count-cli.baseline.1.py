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

    status = 0
    total = 0
    for path in args.files:
        try:
            n = count_words(path)
        except OSError as e:
            print(f"{path}: {e.strerror}", file=sys.stderr)
            status = 1
            continue
        total += n
        print(f"{n}\t{path}")

    if len(args.files) > 1:
        print(f"{total}\ttotal")
    return status


if __name__ == "__main__":
    sys.exit(main())
