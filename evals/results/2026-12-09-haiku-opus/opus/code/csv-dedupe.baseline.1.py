import csv


def remove_duplicate_rows(input_path, output_path, encoding="utf-8"):
    """Copy a CSV file to output_path, keeping only the first occurrence of each row.

    Rows are compared field by field after CSV parsing, so quoting differences
    do not matter. The header, if any, is kept because it is the first row.
    Returns the number of duplicate rows removed.
    """
    seen = set()
    removed = 0
    with open(input_path, newline="", encoding=encoding) as src, open(
        output_path, "w", newline="", encoding=encoding
    ) as dst:
        reader = csv.reader(src)
        writer = csv.writer(dst)
        for row in reader:
            key = tuple(row)
            if key in seen:
                removed += 1
                continue
            seen.add(key)
            writer.writerow(row)
    return removed
