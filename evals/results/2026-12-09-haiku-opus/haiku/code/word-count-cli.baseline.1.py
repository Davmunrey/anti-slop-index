import sys


def count_words(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return sum(len(line.split()) for line in handle)


def main(argv):
    if not argv:
        print("usage: word_count.py FILE [FILE ...]", file=sys.stderr)
        return 2
    status = 0
    for path in argv:
        try:
            print(f"{count_words(path)}\t{path}")
        except OSError as error:
            print(f"{path}: {error}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
