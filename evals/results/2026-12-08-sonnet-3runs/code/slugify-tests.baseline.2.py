import re
import unicodedata

import pytest


def slugify(text: str, separator: str = "-") -> str:
    """Convert text to a lowercase, URL-friendly slug."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", separator, text)
    return text.strip(separator)


# Tests

def test_basic():
    assert slugify("Hello World") == "hello-world"


def test_punctuation_removed():
    assert slugify("Hello, World!") == "hello-world"


def test_multiple_spaces_collapse():
    assert slugify("a   b    c") == "a-b-c"


def test_leading_trailing_separators_stripped():
    assert slugify("  --Hello--  ") == "hello"


def test_accents_removed():
    assert slugify("Café Münster") == "cafe-munster"


def test_numbers_kept():
    assert slugify("Top 10 Tips for 2024") == "top-10-tips-for-2024"


def test_custom_separator():
    assert slugify("Hello World", separator="_") == "hello_world"


def test_empty_string():
    assert slugify("") == ""


def test_only_symbols():
    assert slugify("!!!???") == ""


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Already-a-slug", "already-a-slug"),
        ("UPPER CASE", "upper-case"),
        ("under_score", "under-score"),
        ("a/b\\c", "a-b-c"),
    ],
)
def test_parametrized(text, expected):
    assert slugify(text) == expected
