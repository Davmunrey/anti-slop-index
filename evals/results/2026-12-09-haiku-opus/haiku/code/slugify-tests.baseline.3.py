import re
import unicodedata

import pytest


def slugify(text, max_length=None):
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    if max_length is not None:
        slug = slug[:max_length].rstrip("-")
    return slug


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hello World", "hello-world"),
        ("  Leading and trailing  ", "leading-and-trailing"),
        ("Multiple   spaces -- and symbols!", "multiple-spaces-and-symbols"),
        ("Café Crème", "cafe-creme"),
        ("Ünïcödé", "unicode"),
        ("Python 3.12", "python-3-12"),
        ("already-a-slug", "already-a-slug"),
        ("", ""),
        ("!!!", ""),
    ],
)
def test_slugify(text, expected):
    assert slugify(text) == expected


def test_max_length_cuts_and_strips_trailing_hyphen():
    assert slugify("hello big world", max_length=6) == "hello"


def test_max_length_longer_than_slug_keeps_slug():
    assert slugify("abc", max_length=10) == "abc"
