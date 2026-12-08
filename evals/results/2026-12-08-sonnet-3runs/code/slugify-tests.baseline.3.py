import re
import unicodedata

import pytest


def slugify(text: str, separator: str = "-") -> str:
    """Convert text to a URL-friendly slug."""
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
    assert slugify("a    b") == "a-b"


def test_leading_and_trailing_separators_stripped():
    assert slugify("  --Hello--  ") == "hello"


def test_accents_removed():
    assert slugify("Crème Brûlée à la façon") == "creme-brulee-a-la-facon"


def test_numbers_kept():
    assert slugify("Top 10 Tips for 2024") == "top-10-tips-for-2024"


def test_underscores_become_separators():
    assert slugify("snake_case_name") == "snake-case-name"


def test_custom_separator():
    assert slugify("Hello World", separator="_") == "hello_world"


@pytest.mark.parametrize("value", ["", "   ", "!!!", "---"])
def test_empty_result(value):
    assert slugify(value) == ""


def test_non_latin_only_gives_empty():
    assert slugify("日本語") == ""
