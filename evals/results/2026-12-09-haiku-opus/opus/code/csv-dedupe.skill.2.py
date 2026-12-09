import csv


def remove_duplicate_rows(src_path, dst_path):
    seen = set()
    with open(src_path, newline="") as src, open(dst_path, "w", newline="") as dst:
        writer = csv.writer(dst)
        for row in csv.reader(src):
            key = tuple(row)
            if key not in seen:
                seen.add(key)
                writer.writerow(row)
