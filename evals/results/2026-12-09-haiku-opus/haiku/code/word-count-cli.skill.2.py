import sys


def count_words(path):
    with open(path, encoding="utf-8") as handle:
        return len(handle.read().split())


def main(argv):
    if len(argv) < 2:
        print("usage: word_count.py FILE [FILE ...]", file=sys.stderr)
        return 2
    status = 0
    for path in argv[1:]:
        try:
            count = count_words(path)
        except (OSError, UnicodeDecodeError) as error:
            print(f"{path}: {error}", file=sys.stderr)
            status = 1
            continue
        print(f"{count} {path}")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv))
