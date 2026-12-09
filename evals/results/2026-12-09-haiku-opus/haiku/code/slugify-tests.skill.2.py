import re
import unicodedata

import pytest


def slugify(text):
    decomposed = unicodedata.normalize("NFKD", text)
    ascii_text = decomposed.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hello World", "hello-world"),
        ("  Leading and trailing  ", "leading-and-trailing"),
        ("Crème brûlée", "creme-brulee"),
        ("Python 3.12 & pytest!", "python-3-12-pytest"),
        ("already-a-slug", "already-a-slug"),
        ("", ""),
    ],
)
def test_slugify(text, expected):
    assert slugify(text) == expected
