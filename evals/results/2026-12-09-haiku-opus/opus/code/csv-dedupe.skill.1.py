import csv


def dedupe_csv(src_path, dest_path):
    # A dict keeps insertion order, so the first occurrence of each row wins.
    with open(src_path, newline="") as f:
        rows = dict.fromkeys(tuple(row) for row in csv.reader(f))
    with open(dest_path, "w", newline="") as f:
        csv.writer(f).writerows(rows)
