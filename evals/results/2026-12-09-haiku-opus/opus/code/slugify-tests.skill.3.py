import re
import unicodedata

import pytest


def slugify(text):
    # Characters with no ASCII base form, such as "ß", are dropped.
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-z0-9]+", "-", text.lower())
    return text.strip("-")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Hello World", "hello-world"),
        ("  Leading and trailing  ", "leading-and-trailing"),
        ("Rock & Roll!!", "rock-roll"),
        ("Crème brûlée", "creme-brulee"),
        ("snake_case_name", "snake-case-name"),
        ("Version 2.0", "version-2-0"),
        ("already-a-slug", "already-a-slug"),
        ("many---dashes", "many-dashes"),
        ("!!!", ""),
        ("", ""),
    ],
)
def test_slugify(text, expected):
    assert slugify(text) == expected
