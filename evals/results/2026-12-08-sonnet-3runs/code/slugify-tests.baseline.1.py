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


def test_basic():
    assert slugify("Hello World") == "hello-world"


def test_punctuation():
    assert slugify("Hello, World!") == "hello-world"


def test_multiple_spaces_and_symbols():
    assert slugify("  a   b -- c  ") == "a-b-c"


def test_accents():
    assert slugify("Crème Brûlée à la façon") == "creme-brulee-a-la-facon"


def test_numbers():
    assert slugify("Top 10 Tips for 2024") == "top-10-tips-for-2024"


def test_custom_separator():
    assert slugify("Hello World", separator="_") == "hello_world"


def test_empty_string():
    assert slugify("") == ""


def test_only_symbols():
    assert slugify("!!!") == ""


@pytest.mark.parametrize(
    "text, expected",
    [
        ("already-a-slug", "already-a-slug"),
        ("UPPER CASE", "upper-case"),
        ("snake_case_name", "snake-case-name"),
        ("-leading and trailing-", "leading-and-trailing"),
    ],
)
def test_parametrized(text, expected):
    assert slugify(text) == expected
