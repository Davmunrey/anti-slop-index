import re
import unicodedata
from typing import Optional

import pytest


def slugify(text: str, separator: str = "-", max_length: Optional[int] = None) -> str:
    """Turn text into a lowercase ASCII slug.

    Accented letters lose their accents, characters with no ASCII form are
    dropped, and each run of non-alphanumeric characters becomes one separator.
    """
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = separator.join(re.findall(r"[a-z0-9]+", ascii_text))
    if max_length is not None:
        slug = slug[:max_length].rstrip(separator)
    return slug


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hello World", "hello-world"),
        ("  leading and trailing  ", "leading-and-trailing"),
        ("Multiple   spaces", "multiple-spaces"),
        ("already-a-slug", "already-a-slug"),
        ("Punctuation! Is, removed?", "punctuation-is-removed"),
        ("Café déjà vu", "cafe-deja-vu"),
        ("Crème Brûlée", "creme-brulee"),
        ("snake_case_name", "snake-case-name"),
        ("Version 2.0 release", "version-2-0-release"),
        ("---dashes---", "dashes"),
    ],
)
def test_slugify(text, expected):
    assert slugify(text) == expected


def test_empty_string():
    assert slugify("") == ""


def test_only_symbols():
    assert slugify("!@#$%^&*()") == ""


def test_characters_without_ascii_form_are_dropped():
    assert slugify("日本語 text") == "text"


def test_custom_separator():
    assert slugify("Hello World", separator="_") == "hello_world"


def test_max_length_does_not_leave_trailing_separator():
    assert slugify("hello world foo", max_length=6) == "hello"


def test_max_length_longer_than_slug():
    assert slugify("short", max_length=50) == "short"


def test_slugify_is_idempotent():
    slug = slugify("Some Title: With Extra Stuff!")
    assert slugify(slug) == slug
