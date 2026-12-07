import csv


def dedupe_csv(src, dst):
    seen = set()
    with open(src, newline="") as f_in, open(dst, "w", newline="") as f_out:
        writer = csv.writer(f_out)
        for row in csv.reader(f_in):
            key = tuple(row)
            if key not in seen:
                seen.add(key)
                writer.writerow(row)
