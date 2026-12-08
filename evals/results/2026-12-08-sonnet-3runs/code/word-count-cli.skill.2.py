import argparse
import sys


def main():
    parser = argparse.ArgumentParser(description="Count the words in each file.")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

    failed = False
    for path in args.files:
        try:
            with open(path, encoding="utf-8") as f:
                print(f"{len(f.read().split())} {path}")
        except OSError as e:
            print(f"{path}: {e.strerror}", file=sys.stderr)
            failed = True
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
