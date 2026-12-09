import sys


def main():
    status = 0
    for path in sys.argv[1:]:
        try:
            with open(path, encoding="utf-8") as f:
                count = sum(len(line.split()) for line in f)
        except (OSError, UnicodeDecodeError) as e:
            print(f"{path}: {e}", file=sys.stderr)
            status = 1
            continue
        print(f"{count} {path}")
    return status


if __name__ == "__main__":
    sys.exit(main())
