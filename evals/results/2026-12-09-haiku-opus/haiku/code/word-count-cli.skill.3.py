import sys


def count_words(path):
    with open(path, encoding="utf-8") as handle:
        return sum(len(line.split()) for line in handle)


def main(paths):
    status = 0
    for path in paths:
        try:
            print(f"{count_words(path)} {path}")
        except (OSError, UnicodeDecodeError) as error:
            print(f"{path}: {error}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
