import csv


def dedupe_csv(src, dst):
    seen = set()
    with open(src, newline="") as fin, open(dst, "w", newline="") as fout:
        writer = csv.writer(fout)
        for row in csv.reader(fin):
            key = tuple(row)
            if key not in seen:
                seen.add(key)
                writer.writerow(row)
