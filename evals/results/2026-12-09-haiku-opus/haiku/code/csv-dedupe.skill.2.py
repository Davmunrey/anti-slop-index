import csv


def dedupe_csv(input_path, output_path):
    seen = set()
    with open(input_path, newline="", encoding="utf-8") as src, open(
        output_path, "w", newline="", encoding="utf-8"
    ) as dst:
        writer = csv.writer(dst)
        for row in csv.reader(src):
            key = tuple(row)
            if key not in seen:
                seen.add(key)
                writer.writerow(row)
