import argparse
import sys


def main():
    parser = argparse.ArgumentParser(description="Count the words in each file.")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

    status = 0
    for path in args.files:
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
