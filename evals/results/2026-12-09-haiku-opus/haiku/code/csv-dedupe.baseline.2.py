import csv


def dedupe_csv(input_path, output_path):
    """Write output_path with duplicate rows removed, keeping the first occurrence."""
    seen = set()
    with open(input_path, newline="", encoding="utf-8") as src, \
            open(output_path, "w", newline="", encoding="utf-8") as dst:
        reader = csv.reader(src)
        writer = csv.writer(dst)
        for row in reader:
            key = tuple(row)
            if key in seen:
                continue
            seen.add(key)
            writer.writerow(row)
