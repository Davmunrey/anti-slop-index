# slugify.py
import re
import unicodedata


def slugify(text: str, separator: str = "-", max_length: int | None = None) -> str:
    """Convert text to a lowercase, ASCII, URL-friendly slug."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", separator, text)
    text = text.strip(separator)
    if max_length is not None:
        text = text[:max_length].rstrip(separator)
    return text


# test_slugify.py
import pytest

from slugify import slugify


def test_basic():
    assert slugify("Hello World") == "hello-world"


def test_punctuation_is_removed():
    assert slugify("Hello, World!") == "hello-world"


def test_collapses_repeated_separators():
    assert slugify("a   b --- c") == "a-b-c"


def test_strips_leading_and_trailing_separators():
    assert slugify("  --Hello--  ") == "hello"


def test_accents_are_transliterated():
    assert slugify("Café Crème Brûlée") == "cafe-creme-brulee"


def test_numbers_are_kept():
    assert slugify("Top 10 Tips for 2024") == "top-10-tips-for-2024"


def test_custom_separator():
    assert slugify("Hello World", separator="_") == "hello_world"


def test_max_length():
    assert slugify("hello wonderful world", max_length=10) == "hello-wond"


def test_max_length_does_not_leave_trailing_separator():
    assert slugify("hello world", max_length=6) == "hello"


@pytest.mark.parametrize("text", ["", "   ", "!!!", "日本語"])
def test_empty_result(text):
    assert slugify(text) == ""
