import csv
import os
import tempfile


def remove_duplicate_rows(path):
    """Remove duplicate rows from a CSV file in place, keeping the first occurrence."""
    seen = set()
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp_path = tempfile.mkstemp(dir=directory, suffix=".csv")
    try:
        with open(path, newline="", encoding="utf-8") as src, \
                os.fdopen(fd, "w", newline="", encoding="utf-8") as dst:
            writer = csv.writer(dst)
            for row in csv.reader(src):
                key = tuple(row)
                if key not in seen:
                    seen.add(key)
                    writer.writerow(row)
        os.replace(tmp_path, path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
