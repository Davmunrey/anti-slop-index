import sys


def count_words(path):
    with open(path, encoding="utf-8") as f:
        return len(f.read().split())


def main(paths):
    status = 0
    for path in paths:
        try:
            count = count_words(path)
        except (OSError, UnicodeDecodeError) as err:
            print(f"{path}: {err}", file=sys.stderr)
            status = 1
            continue
        print(f"{count} {path}")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
