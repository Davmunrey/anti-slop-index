import csv


def remove_duplicate_rows(input_path, output_path=None, encoding="utf-8"):
    """Remove duplicate rows from a CSV file, keeping the first occurrence.

    If output_path is None, the input file is overwritten.
    Returns the number of duplicate rows removed.
    """
    output_path = output_path or input_path
    seen = set()
    unique_rows = []
    removed = 0

    with open(input_path, newline="", encoding=encoding) as f:
        for row in csv.reader(f):
            key = tuple(row)
            if key in seen:
                removed += 1
                continue
            seen.add(key)
            unique_rows.append(row)

    with open(output_path, "w", newline="", encoding=encoding) as f:
        csv.writer(f).writerows(unique_rows)

    return removed
