import csv


def remove_duplicate_rows(src_path, dst_path):
    seen = set()
    with open(src_path, newline="", encoding="utf-8") as src, open(
        dst_path, "w", newline="", encoding="utf-8"
    ) as dst:
        writer = csv.writer(dst)
        for row in csv.reader(src):
            key = tuple(row)
            if key in seen:
                continue
            seen.add(key)
            writer.writerow(row)
