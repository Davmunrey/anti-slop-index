import re
import unicodedata

import pytest


def slugify(text):
    """Convert text to a lowercase, ASCII, hyphen-separated slug."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    lowered = ascii_text.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", lowered)
    return slug.strip("-")


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hello World", "hello-world"),
        ("  Leading and trailing  ", "leading-and-trailing"),
        ("Multiple   spaces --- and dashes", "multiple-spaces-and-dashes"),
        ("Crème Brûlée", "creme-brulee"),
        ("Python 3.12 & pytest!", "python-3-12-pytest"),
        ("already-a-slug", "already-a-slug"),
        ("", ""),
        ("!!!", ""),
    ],
)
def test_slugify(text, expected):
    assert slugify(text) == expected
