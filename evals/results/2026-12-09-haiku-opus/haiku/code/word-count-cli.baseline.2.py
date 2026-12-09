import sys


def count_words(text):
    return len(text.split())


def main(argv):
    if not argv:
        print("usage: word_count.py FILE [FILE ...]", file=sys.stderr)
        return 1

    status = 0
    for path in argv:
        try:
            with open(path, encoding="utf-8") as handle:
                print(f"{count_words(handle.read())}\t{path}")
        except OSError as exc:
            print(f"error: {path}: {exc.strerror}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
