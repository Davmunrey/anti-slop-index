import re
import unicodedata


def slugify(text):
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def test_lowercases_and_joins_words_with_hyphens():
    assert slugify("Hello World") == "hello-world"


def test_collapses_runs_of_separators():
    assert slugify("a  --  b") == "a-b"


def test_strips_accents():
    assert slugify("Crème Brûlée") == "creme-brulee"


def test_trims_leading_and_trailing_separators():
    assert slugify("  -Hi!- ") == "hi"


def test_returns_empty_string_when_nothing_is_left():
    assert slugify("!!!") == ""
