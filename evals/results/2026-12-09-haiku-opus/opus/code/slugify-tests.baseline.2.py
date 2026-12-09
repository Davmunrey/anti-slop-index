import re
import unicodedata

import pytest


def slugify(text: str, separator: str = "-") -> str:
    """Turn text into a lowercase ASCII slug suitable for URLs."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    ascii_text = re.sub(r"['\"]", "", ascii_text)
    slug = re.sub(r"[^a-z0-9]+", separator, ascii_text)
    return slug.strip(separator)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Hello World", "hello-world"),
        ("  leading and trailing  ", "leading-and-trailing"),
        ("multiple   spaces", "multiple-spaces"),
        ("Hello, World!", "hello-world"),
        ("Café déjà vu", "cafe-deja-vu"),
        ("Don't stop", "dont-stop"),
        ("already-a-slug", "already-a-slug"),
        ("under_score and-dash", "under-score-and-dash"),
        ("Python 3.12 released", "python-3-12-released"),
        ("---extra---dashes---", "extra-dashes"),
        ("Hello 日本 World", "hello-world"),
    ],
)
def test_slugify(text, expected):
    assert slugify(text) == expected


def test_empty_string():
    assert slugify("") == ""


def test_only_punctuation():
    assert slugify("!!! ??? ...") == ""


def test_only_non_latin_characters():
    assert slugify("日本語") == ""


def test_custom_separator():
    assert slugify("Hello, World!", separator="_") == "hello_world"


@pytest.mark.parametrize("text", ["Hello World", "Café déjà vu", "a--b  c"])
def test_idempotent(text):
    once = slugify(text)
    assert slugify(once) == once


def test_output_contains_only_allowed_characters():
    slug = slugify("Ünïcödé & Symbols: #1 @home (2024)")
    assert slug == "unicode-symbols-1-home-2024"
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug)
