import re
import unicodedata

import pytest


def slugify(text, separator="-"):
    """Turn text into a lowercase ASCII slug.

    Accented letters lose their accents, every run of characters other than
    ASCII letters and digits becomes one separator, and separators are
    trimmed from both ends.
    """
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    words = re.findall(r"[a-z0-9]+", ascii_text.lower())
    return separator.join(words)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hello World", "hello-world"),
        ("Hello, World!", "hello-world"),
        ("  leading and trailing  ", "leading-and-trailing"),
        ("many   spaces --- and dashes", "many-spaces-and-dashes"),
        ("snake_case_name", "snake-case-name"),
        ("Python 3.12 released", "python-3-12-released"),
        ("Crème Brûlée", "creme-brulee"),
        ("Ångström", "angstrom"),
        ("already-a-slug", "already-a-slug"),
    ],
)
def test_slugify(text, expected):
    assert slugify(text) == expected


@pytest.mark.parametrize("text", ["", "   ", "!!!", "---", "日本語"])
def test_slugify_returns_empty_string_when_nothing_is_left(text):
    assert slugify(text) == ""


def test_custom_separator():
    assert slugify("Hello World Again", separator="_") == "hello_world_again"


@pytest.mark.parametrize("text", ["Hello, World!", "Crème Brûlée", "a  b--c"])
def test_slugify_is_idempotent(text):
    once = slugify(text)
    assert slugify(once) == once


def test_non_string_input_raises_type_error():
    with pytest.raises(TypeError):
        slugify(None)
