#!/usr/bin/env python3
import sys


def count_words(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return sum(len(line.split()) for line in f)


def main(argv):
    if len(argv) < 2:
        print(f"Usage: {argv[0]} FILE [FILE ...]", file=sys.stderr)
        return 1

    status = 0
    total = 0
    for path in argv[1:]:
        try:
            n = count_words(path)
        except OSError as e:
            print(f"{path}: {e.strerror}", file=sys.stderr)
            status = 1
            continue
        total += n
        print(f"{n:8d} {path}")

    if len(argv) > 2:
        print(f"{total:8d} total")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv))
