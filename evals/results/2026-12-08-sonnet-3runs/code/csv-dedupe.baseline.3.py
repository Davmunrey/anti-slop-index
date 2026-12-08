import csv


def remove_duplicate_rows(input_path, output_path=None, encoding="utf-8"):
    """Remove duplicate rows from a CSV file, keeping the first occurrence.

    If output_path is None, the input file is overwritten.
    Returns the number of duplicate rows removed.
    """
    seen = set()
    unique_rows = []
    removed = 0

    with open(input_path, newline="", encoding=encoding) as f:
        reader = csv.reader(f)
        for row in reader:
            key = tuple(row)
            if key in seen:
                removed += 1
                continue
            seen.add(key)
            unique_rows.append(row)

    with open(output_path or input_path, "w", newline="", encoding=encoding) as f:
        writer = csv.writer(f)
        writer.writerows(unique_rows)

    return removed
