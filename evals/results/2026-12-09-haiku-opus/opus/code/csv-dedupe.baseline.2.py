import csv


def remove_duplicate_rows(input_path, output_path, encoding="utf-8"):
    """Write the rows of input_path to output_path, keeping only the first
    occurrence of each row. Returns the number of duplicate rows removed."""
    seen = set()
    removed = 0
    with open(input_path, newline="", encoding=encoding) as infile, open(
        output_path, "w", newline="", encoding=encoding
    ) as outfile:
        reader = csv.reader(infile)
        writer = csv.writer(outfile)
        for row in reader:
            key = tuple(row)
            if key in seen:
                removed += 1
                continue
            seen.add(key)
            writer.writerow(row)
    return removed
