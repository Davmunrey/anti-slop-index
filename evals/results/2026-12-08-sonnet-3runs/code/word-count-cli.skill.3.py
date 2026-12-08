import sys


def main():
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            print(f"{len(f.read().split())} {path}")


if __name__ == "__main__":
    main()
