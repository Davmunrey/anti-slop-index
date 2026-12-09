#!/usr/bin/env python3
import sys


def count_words(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return sum(len(line.split()) for line in f)


def main(argv):
    if not argv:
        print("usage: word_count.py FILE [FILE ...]", file=sys.stderr)
        return 1
    status = 0
    for path in argv:
        try:
            print(f"{count_words(path)} {path}")
        except OSError as exc:
            print(f"{path}: {exc.strerror}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
