#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Count surface tells of generic AI output in prose, code, UI markup, charts and slides.

    python3 scorer/slop_score.py PATH [PATH ...]
    python3 scorer/slop_score.py draft.md --domain writing --max-score 8
    cat draft.md | python3 scorer/slop_score.py - --domain writing --json
    python3 scorer/slop_score.py docs/ --changed-since origin/main --max-score 8

The score is weighted hits per 1,000 words for prose and per 100 non-blank
lines for everything else. It only sees surface patterns: a low score does not
mean the work is good, and a high score means a reader will probably notice.
Rules live in scorer/rules/<domain>.json. When the area is guessed, prose in a language with
its own rules, such as Spanish, is scored with writing-<code>, such as writing-es, and prose
in any other language with writing-any, the checks that hold in every language. With
--changed-since, only the lines a branch adds or changes are scored. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import unicodedata
from bisect import bisect_left
from pathlib import Path

if __package__:
    from . import review_report, terminal
else:  # Running the script directly or through the pre-commit hook.
    import review_report
    import terminal

RULES_DIR = Path(__file__).resolve().parent / "rules"

EXT_DOMAINS = {
    ".md": ["writing"], ".mdx": ["writing"], ".txt": ["writing"], ".rst": ["writing"],
    ".html": ["design"], ".htm": ["design"], ".css": ["design"], ".scss": ["design"],
    ".vue": ["design", "shipping"], ".svelte": ["design", "shipping"], ".astro": ["design", "shipping"],
    ".jsx": ["code", "design", "shipping"], ".tsx": ["code", "design", "shipping"],
    ".py": ["code", "shipping"], ".js": ["code", "shipping"], ".mjs": ["code", "shipping"],
    ".cjs": ["code", "shipping"], ".ts": ["code", "shipping"], ".go": ["code", "shipping"],
    ".rs": ["code", "shipping"], ".java": ["code", "shipping"], ".kt": ["code", "shipping"],
    ".rb": ["code", "shipping"], ".php": ["code", "shipping"], ".swift": ["code", "shipping"],
    ".cs": ["code", "shipping"], ".c": ["code"], ".h": ["code"], ".cpp": ["code"], ".sh": ["code", "shipping"],
}
CHART_HINT = re.compile(
    r"matplotlib|seaborn|plotly|altair|bokeh|ggplot|new Chart\(|chart\.js|echarts|recharts|"
    r"\bd3\.|vega|highcharts",
    re.I,
)
SLIDE_HINT = re.compile(r"reveal\.js|class=\"slide\"|<section[^>]*data-|python-pptx|pptxgenjs|^marp:", re.I | re.M)
SKIP_DIRS = {".git", "node_modules", "dist", "build", ".venv", "venv", "__pycache__", ".next"}
MIN_UNITS = 0.2  # 200 words or 20 lines: keeps tiny inputs from producing huge scores
# Common function words, used to guess whether a prose file is in Spanish. Words that are
# also common in the other language (a, no, me, he, has) are left out of both lists.
SPANISH_WORDS = frozenset("""de la que el en y los del se las por un para con una su al lo como más pero
    sus le ya o este porque esta entre cuando muy sin sobre también hasta hay donde desde todo nos
    durante todos uno les ni contra otros ese eso ante ellos esto antes algunos qué unos otro otras
    otra él tanto esa estos mucho quienes nada muchos cual poco ella estar estas algunas algo es son
    está fue""".split())
ENGLISH_WORDS = frozenset("""the of and to in is that it for was on are with as be this by at or from
    have an not but which you they we his her their had were been will would can""".split())
# Common function words of other languages written in the Latin script. A word may sit in more
# than one list; the language with the most hits wins. Common English words (in, on, a, is, to)
# are left out of every list, so terse English is not mistaken for another language.
FUNCTION_WORDS = {code: frozenset(words.split()) for code, words in {
    "fr": "le la les des de du au aux est une un pour pas qui que dans sur avec ce cette sont mais "
          "nous vous ils elle et en être été très aussi ou où leur",
    "de": "der die das und ist nicht mit sich auf dem den ein eine einen auch oder wird sind werden zu "
          "von für bei noch nach wie über aus es ich wir sie dass",
    "it": "il lo la le gli di che è e per non una uno della del delle dei nel nella anche più sono "
          "questo questa come da ma si",
    "pt": "o os as de do da dos das que não uma um com para ao pelo pela você isso também mais muito "
          "seu sua em e é são foi",
    "nl": "de het een en van dat die niet zijn op te met voor ook maar wordt deze worden naar bij uit "
          "nog door ze er als om aan",
    "pl": "się nie jest że jak ale przez być są oraz który która które w z na do i to co od",
    "sv": "och att det som är för på med inte av till en ett den de har jag om",
    # Danish and Bokmål share most short words. The words after "om" are spelt differently in the two.
    "da": "og at det som er for på med ikke af til en et den de har jeg om "
          "noget meget hvad gennem bliver efter",
    "nb": "og at det som er for på med ikke av til en et den de har jeg om "
          "noe mye hva gjennom blir ble etter seg meg deg",
    "fi": "ja ei että joka mutta kun ovat myös tämä se on oli hän hänen sen niin kuin sekä jos mukaan vuonna "
          "jonka olivat ollut jälkeen kanssa aikana",
    "cs": "se je že na v s z jsou není ale také který to jako pro od po za byl byla bylo které která nebo ze při",
    "sk": "sa je že na v s z sú nie ale aj ktorý to ako pre od po za bol bola bolo ktoré ktorá alebo pri",
    "hu": "az és hogy nem egy van meg csak már vagy de is volt mint pedig még majd ez azt amely aki után "
          "között szerint által valamint lett ami",
    "ro": "și în de la cu nu pe care este mai din sunt o un",
    "ca": "el la els les de i que amb és això però aquest aquesta per un una "
          "dels als pel pels més també perquè seva seves són hi encara només segons aquests "
          "aquestes fins com des sense quan què altres va van",
    "tr": "ve bir bu için ile da de olarak çok değil ne olan gibi daha sonra kadar ise ancak fakat veya "
          "göre arasında tarafından",
    "id": "dan yang di ini itu dengan untuk tidak adalah dari ke akan bisa karena saja yaitu sudah bahwa",
    "ms": "dan yang di ini itu dengan untuk tidak dari ke akan boleh kerana sahaja iaitu bahawa selepas",
    "vi": "và của có là không được cho này những các một với đã sẽ trong cũng khi từ đến về theo nhưng như "
          "thì để ở bởi tại nhiều người",
    "sw": "na ya wa kwa ni katika hii za",
    "fil": "ang ng mga sa na ay ito",
    "lt": "ir kad yra su į ne tai kaip bet ar iš o per apie taip dėl nuo prie už jei buvo kuris kuri "
          "kurie kurių jų dar kai nes arba tarp iki savo",
    "lv": "un ir ka ar no uz kas par arī bet vai tas šo kā lai pie",
    "et": "ja ei on et ning see kui ka mis aga oma või nagu ole",
    "hr": "je i u na da se za od su kao ali ne",
    "sl": "in je se na da za so v z ki pa ne to tudi kot od ali po pri",
}.items()}
MIN_GUESS_WORDS = 50
# Share of words that must be the guessed language's function words. Spanish keeps the floor it was
# tuned with. Every other language needs 8%: Slavic and Baltic ones inflect where others use short words.
GUESS_FLOOR = {"es": 0.15}
MIN_GUESS_LETTERS = 100
# Han characters, hiragana, katakana and Thai letters. Text in these scripts has no spaces between
# words, so each character counts as one word, as word processors count Chinese and Japanese.
_CJK = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u0e01-\u0e30\u0e32\u0e33\u0e3f-\u0e46\u0e4f-\u0e5b]")
# Combining marks: vowel and tone marks in Thai, vowel points in Hebrew and Arabic, accents typed as a
# separate character. They sit inside a word, so they are removed before words are counted.
_MARKS = {cp: None for cp in range(0x300, 0x10000) if unicodedata.category(chr(cp)).startswith("M")}
_KANA = re.compile(r"[\u3040-\u30ff]")
# Scripts other than Latin, each with the language it names. Arabic and Cyrillic are each written by
# several languages, so letters only one of them uses decide between them (see _script_language).
_SCRIPTS = {
    "cjk": re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]"),
    "ko": re.compile(r"[\u1100-\u11ff\u3130-\u318f\uac00-\ud7af]"),
    "th": re.compile(r"[\u0e00-\u0e7f]"),
    "el": re.compile(r"[\u0370-\u03ff\u1f00-\u1fff]"),
    "he": re.compile(r"[\u0590-\u05ff\ufb1d-\ufb4f]"),
    "arabic": re.compile(r"[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]"),
    "cyrillic": re.compile(r"[\u0400-\u052f]"),
}
_LATIN_LETTER = re.compile(r"[A-Za-z\u00c0-\u024f]")
_LETTER = re.compile(r"[^\W\d_]")

_FENCE = re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.M | re.S)
_FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.S)
_INLINE_CODE = re.compile(r"`[^`\n]+`")
_URL = re.compile(r"https?://\S+")
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
_IGNORE = re.compile(r"slop-ignore-start.*?slop-ignore-end", re.S)
_WORD = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*")


def _blank(match: re.Match) -> str:
    """Replace a match with spaces, keeping newlines so line numbers survive."""
    return re.sub(r"[^\n]", " ", match.group(0))


def raw_view(text: str) -> str:
    return _IGNORE.sub(_blank, text)


def prose_view(text: str) -> str:
    """Text a reader sees: no code, URLs, comments or front matter; quotes straightened."""
    text = raw_view(text)
    for pattern in (_FRONTMATTER, _FENCE, _HTML_COMMENT, _INLINE_CODE, _URL):
        text = pattern.sub(_blank, text)
    return text.translate({0x2019: "'", 0x2018: "'", 0x201C: '"', 0x201D: '"'})


def compile_rule(rule: dict) -> re.Pattern:
    flags = re.M
    for ch in rule.get("flags", "i"):
        flags |= {"i": re.I, "s": re.S, "x": re.X}[ch]
    if "ignore" in rule:
        re.compile(rule["ignore"], flags)  # fail early, like the main pattern
    if "phrases" in rule:
        alternatives = []
        for phrase in rule["phrases"]:
            stem = re.escape(phrase.rstrip("*")).replace("\\ ", r"\s+")
            alternatives.append(stem + (r"\w*" if phrase.endswith("*") else ""))
        alternatives.sort(key=len, reverse=True)
        return re.compile(r"(?<![\w-])(?:" + "|".join(alternatives) + r")(?![\w-])", flags)
    return re.compile(rule["regex"], flags)


def available_domains() -> list[str]:
    return sorted(p.stem for p in RULES_DIR.glob("*.json"))


def load_rules(domain: str) -> dict:
    data = json.loads((RULES_DIR / f"{domain}.json").read_text(encoding="utf-8"))
    for rule in data["rules"]:
        rule["_re"] = compile_rule(rule)
    return data


def find_hits(text: str, rule: dict, unit: str) -> list[re.Match]:
    scope = rule.get("scope") or ("prose" if unit == "words" else "raw")
    view = prose_view(text) if scope == "prose" else raw_view(text)
    return _view_hits(view, rule)


def _view_hits(view: str, rule: dict) -> list[re.Match]:
    hits = list(rule["_re"].finditer(view))
    if hits and rule.get("ignore"):
        # A hit that starts inside a match of the rule's ignore pattern does not count.
        spans = [m.span() for m in re.compile(rule["ignore"], rule["_re"].flags).finditer(view)]
        hits = [h for h in hits if not any(a <= h.start() < b for a, b in spans)]
    return hits


def only_lines(view: str, lines: set[int] | None) -> str:
    """The lines of a view whose numbers, counted from 1, are in LINES; all of them when LINES is None."""
    if lines is None:
        return view
    return "\n".join(line for number, line in enumerate(view.split("\n"), 1) if number in lines)


def _range(offsets: list[int], match: re.Match) -> tuple[int, int]:
    # A trailing newline belongs to the line it ends.
    return (bisect_left(offsets, match.start()) + 1,
            bisect_left(offsets, max(match.start(), match.end() - 1)) + 1)


def touches(text: str, match: re.Match, lines: set[int], offsets: list[int] | None = None) -> bool:
    """Whether a hit lies on one of LINES. A hit that spans lines needs only one of them."""
    if offsets is None:
        offsets = [m.start() for m in re.finditer("\n", text)]
    first, last = _range(offsets, match)
    return any(number in lines for number in range(first, last + 1))


def score_text(text: str, domain: str, rules: dict | None = None,
               lines: set[int] | None = None, *,
               locations: dict[str, list[tuple[int, int]]] | None = None) -> dict:
    """Score TEXT with the rules of DOMAIN. Given LINES, line numbers counted from 1, score only
    those lines, as if they were the whole text: hits elsewhere do not count, and neither do the
    words or lines elsewhere toward the size. The views keep every newline in place, so a hit
    found in the whole text has the same line number as in the file. If supplied, LOCATIONS
    collects every matching line range by rule, independently of the three display examples."""
    # Composed accents, so a pattern with é also matches an e followed by a combining accent.
    text = unicodedata.normalize("NFC", text)
    rules = rules or load_rules(domain)
    unit = rules.get("unit", "lines")
    # Most rules read the same view. Prepare each view at most once per file and domain.
    default_scope = "prose" if unit == "words" else "raw"
    views = {}

    def view(scope: str) -> str:
        if scope not in views:
            views[scope] = prose_view(text) if scope == "prose" else raw_view(text)
        return views[scope]

    selected = only_lines(view(default_scope), lines)
    if unit == "words":
        size = count_words(selected)
        units = size / 1000
    else:
        size = sum(1 for line in selected.splitlines() if line.strip())
        units = size / 100
    units = max(units, MIN_UNITS)

    # Counting newlines from the start for every hit is quadratic on long reports.
    need_index = locations is not None or lines is not None
    offsets = [m.start() for m in re.finditer("\n", text)] if need_index else []

    findings, notices, total = [], [], 0.0
    for rule in rules["rules"]:
        hits = _view_hits(view(rule.get("scope") or default_scope), rule)
        if lines is not None:
            hits = [hit for hit in hits if touches(text, hit, lines, offsets)]
        if not hits:
            continue
        if locations is not None:
            locations[rule["id"]] = [_range(offsets, m) for m in hits]
        # A match for the live-key rule can itself be a credential. Never quote it in a report.
        examples = [{"line": text.count("\n", 0, m.start()) + 1,
                     "text": "[redacted]" if rule["id"] == "P003" else " ".join(m.group(0).split())[:70]}
                    for m in hits[:3]]
        if rule.get("scored", True) is False:
            # A notice: worth checking before publishing, but not a tell, so it never counts.
            notices.append({"id": rule["id"], "title": rule["title"], "hits": len(hits),
                            "examples": examples})
            continue
        counted = max(0.0, len(hits) - rule.get("allowance", 0) * units)
        weighted = counted * rule.get("weight", 1)
        total += weighted
        findings.append({
            "id": rule["id"],
            "title": rule["title"],
            "hits": len(hits),
            "weighted": round(weighted, 2),
            "examples": examples,
        })
    findings.sort(key=lambda f: (-f["weighted"], f["id"]))
    return {
        "domain": domain,
        "unit": unit,
        "size": size,
        "changed_only": lines is not None,
        "score": round(total / units, 1),
        "weighted_hits": round(total, 2),
        "findings": findings,
        "notices": notices,
    }


def count_words(prose: str) -> int:
    """Words in prose. Each Han, hiragana, katakana or Thai character counts as one word."""
    prose = prose.translate(_MARKS)
    return len(_WORD.findall(_CJK.sub(" ", prose))) + len(_CJK.findall(prose))


def _share(letters: str, chars: str) -> int:
    return sum(letters.count(c) for c in chars)


def _script_language(letters: str) -> str:
    """The language of text written mostly in a script other than Latin, or "other"."""
    counts = {name: len(pattern.findall(letters)) for name, pattern in _SCRIPTS.items()}
    script = max(counts, key=lambda name: counts[name])
    n = counts[script]
    if n < 0.5 * len(letters):
        return "other"
    if script == "cjk":
        # Japanese mixes kana with Han characters; Chinese uses no kana.
        return "ja" if len(_KANA.findall(letters)) >= 0.1 * n else "zh"
    if script == "he":
        return "other" if _share(letters, "\u05f0\u05f1\u05f2") else "he"  # Yiddish digraphs
    if script == "arabic":
        if _share(letters, "ٹڈڑںےۓہټډړږښګڼېۍڕڵۆێەۇۈۋ") >= 0.01 * n:
            return "other"  # Urdu, Pashto, Kurdish, Uyghur
        persian = _share(letters, "پچژگ")
        if persian >= 0.01 * n or _share(letters, "یک") > _share(letters, "يكة"):
            return "fa"
        return "ar"
    if script == "cyrillic":
        if _share(letters, "ўђћјљњџѓќѕәғқңөұүһҳҷӣӯҗ") >= 0.01 * n:
            return "other"  # Belarusian, Serbian, Macedonian, Kazakh, Mongolian and others
        uk, ru, bg = _share(letters, "іїєґ"), _share(letters, "ыэё"), _share(letters, "ъ")
        if uk and not letters.count("и"):
            return "other"  # Belarusian, which writes і where Ukrainian writes и
        if uk > ru + bg:
            return "uk"
        if bg > ru:
            return "bg"
        return "ru" if ru else "other"
    return script


def guess_language(text: str) -> str:
    """Return the language of prose as a code: "en", "es", another code such as "fr" or "ru", or
    "other" for a language the guesser cannot name. Short texts count as English.

    Another language needs positive evidence: most letters in a script other than Latin, or that
    language's function words. Few English words alone is not enough, because terse English, such
    as slide bullets, has few of them.
    """
    prose = prose_view(unicodedata.normalize("NFC", text))
    letters = "".join(_LETTER.findall(prose))
    if len(letters) >= MIN_GUESS_LETTERS and len(_LATIN_LETTER.findall(letters)) < 0.5 * len(letters):
        return _script_language(letters)
    words = [w.lower() for w in _WORD.findall(prose)]
    if len(words) < MIN_GUESS_WORDS:
        return "en"
    counts = {"es": sum(w in SPANISH_WORDS for w in words)}
    counts.update({code: sum(w in group for w in words) for code, group in FUNCTION_WORDS.items()})
    best = max(counts, key=lambda code: counts[code])
    group = SPANISH_WORDS if best == "es" else FUNCTION_WORDS[best]
    # Words both languages use, such as Slovenian "in" or Polish "to", are evidence of neither, so
    # the deciding comparison counts only the words that belong to one side.
    theirs = sum(w in group and w not in ENGLISH_WORDS for w in words)
    english = sum(w in ENGLISH_WORDS and w not in group for w in words)
    if counts[best] >= GUESS_FLOOR.get(best, 0.08) * len(words) and theirs > 3 * english:
        return best
    return "en"


def localise(domains: list[str], text: str) -> list[str]:
    """Swap an area for its rules in the text's language: writing becomes writing-es for Spanish,
    writing-ru for Russian and so on, and writing-any, the checks that hold in every language, for
    a language with no rules of its own."""
    language = guess_language(text) if "writing" in domains else "en"
    if language == "en":
        return domains
    have = set(available_domains())
    out = []
    for d in domains:
        if f"{d}-{language}" in have:
            out.append(f"{d}-{language}")
        elif f"{d}-any" in have and d == "writing":
            out.append(f"{d}-any")
        else:
            out.append(d)
    return out


def detect_domains(path: Path, text: str) -> list[str]:
    domains = list(EXT_DOMAINS.get(path.suffix.lower(), []))
    have = set(available_domains())
    if path.suffix.lower() not in (".md", ".mdx", ".txt", ".rst"):
        if CHART_HINT.search(text):
            domains.append("dataviz")
        if SLIDE_HINT.search(text):
            domains.append("slides")
    elif SLIDE_HINT.search(text):
        domains.append("slides")
    return localise([d for d in dict.fromkeys(domains) if d in have], text)


def iter_files(paths: list[str]):
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.is_file() and not (set(child.parts) & SKIP_DIRS) \
                        and child.suffix.lower() in EXT_DOMAINS:
                    yield child
        else:
            yield path


class GitError(Exception):
    """git could not say which lines changed."""


def _git(args: list[str], where: Path) -> str:
    try:
        done = subprocess.run(["git", *args], cwd=where, capture_output=True)
    except FileNotFoundError:
        raise GitError("git is not installed or not on the PATH") from None
    if done.returncode:
        message = done.stderr.decode("utf-8", "replace").strip()
        raise GitError(message or f"git {args[0]} exited with {done.returncode}")
    return done.stdout.decode("utf-8", "surrogateescape")


_HUNK = re.compile(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
_ESCAPES = {"a": 7, "b": 8, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13, '"': 34, "\\": 92}


def _unquote(name: str) -> str:
    """Undo git's quoting of a path with unusual characters, such as "b/a\\tb" for a tab."""
    if len(name) < 2 or not (name.startswith('"') and name.endswith('"')):
        return name
    out, body, i = bytearray(), name[1:-1], 0
    while i < len(body):
        char = body[i]
        if char == "\\" and i + 1 < len(body):
            code = body[i + 1]
            if code in "01234567":
                out.append(int(body[i + 1:i + 4], 8))
                i += 4
                continue
            out += bytes([_ESCAPES[code]]) if code in _ESCAPES else code.encode("utf-8", "surrogateescape")
            i += 2
            continue
        out += char.encode("utf-8", "surrogateescape")
        i += 1
    return out.decode("utf-8", "surrogateescape")


def parse_diff(diff: str) -> dict[str, set[int]]:
    """Map each file a unified diff without context lines (git diff -U0) adds lines to, by its
    path after the diff's b/ prefix, to the numbers of the lines it adds or changes."""
    changed: dict[str, set[int]] = {}
    current, body = None, 0
    for line in diff.split("\n"):
        if body:
            # Inside a hunk every line is content, even one that starts with "+++ ".
            # "\\ No newline at end of file" is a remark, not a line of the hunk.
            if not line.startswith("\\"):
                body -= 1
            continue
        if line.startswith("diff --git "):
            current = None
        elif line.startswith("+++ "):
            # git adds a tab after a path with a space in it; a real tab would be quoted.
            name = _unquote(line[4:].rstrip("\t"))
            current = name[2:] if name.startswith("b/") else None  # +++ /dev/null: deleted
        else:
            hunk = _HUNK.match(line)
            if hunk:
                old = 1 if hunk.group(1) is None else int(hunk.group(1))
                start = int(hunk.group(2))
                new = 1 if hunk.group(3) is None else int(hunk.group(3))
                body = old + new
                if current is not None and new:
                    changed.setdefault(current, set()).update(range(start, start + new))
    return changed


def changed_lines(ref: str, where: Path) -> dict[Path, set[int] | None]:
    """The lines added or changed since the branch left REF, committed or not, by resolved path.
    "Left" means the last commit REF and HEAD share, so changes made on REF since then do not
    count. A file git does not track yet maps to None: all of it is new."""
    root = Path(_git(["rev-parse", "--show-toplevel"], where).strip()).resolve()
    try:
        base = _git(["merge-base", ref, "HEAD"], where).strip()
    except GitError as exc:
        message = str(exc)
        if message.startswith("git merge-base exited"):
            message = f"{ref} and HEAD share no commit"
        if _git(["rev-parse", "--is-shallow-repository"], where).strip() == "true":
            message += ("\nThis clone is shallow, so the commit the branch started from may be "
                        "missing. Fetch the history first, for example with fetch-depth: 0 in "
                        "actions/checkout.")
        raise GitError(message) from None
    diff = _git(["-c", "core.quotePath=false", "-c", "diff.relative=false", "diff", "--no-color",
                 "--no-ext-diff", "--no-textconv", "--unified=0", "--find-renames",
                 "--src-prefix=a/", "--dst-prefix=b/", base], where)
    changed: dict[Path, set[int] | None] = {
        (root / name).resolve(): numbers for name, numbers in parse_diff(diff).items()}
    for name in _git(["ls-files", "--others", "--exclude-standard", "-z"], root).split("\0"):
        if name:
            changed[(root / name).resolve()] = None
    return changed


def format_report(name: str, result: dict, top: int) -> str:
    per = "1,000 words" if result["unit"] == "words" else "100 lines"
    unit = result["unit"][:-1] if result["size"] == 1 else result["unit"]
    changed = " changed" if result.get("changed_only") else ""
    lines = [f"{name}  [{result['domain']}]  {result['size']} {unit}{changed}  "
             f"score {result['score']} per {per}"]
    for finding in result["findings"][:top]:
        examples = "; ".join(f"L{e['line']} \"{e['text']}\"" for e in finding["examples"])
        lines.append(f"  {finding['id']:<5} x{finding['hits']:<3} {finding['title']}: {examples}")
    hidden = len(result["findings"]) - top
    if hidden > 0:
        lines.append(f"  ... {hidden} more rules matched (use --top to see them)")
    for notice in result.get("notices", []):
        examples = "; ".join(f"L{e['line']} \"{e['text']}\"" for e in notice["examples"])
        lines.append(f"  {notice['id']:<5} x{notice['hits']:<3} {notice['title']} (not scored): {examples}")
    return "\n".join(lines)


def main(argv: list[str] | None = None, *, sarif_path: Path | None = None) -> int:
    """Run the CLI. The Action can request a SARIF file alongside its usual report."""
    parser = argparse.ArgumentParser(description="Anti-Slop Index. " + __doc__.split("\n\n")[0],
                                     epilog="Try slop-score README.md or slop-score --explain W007.")
    parser.add_argument("paths", nargs="*", help="files or folders; '-' reads stdin")
    parser.add_argument("--stdin-filename", metavar="PATH",
                        help="report stdin as this file and use its extension to guess the area")
    parser.add_argument("--domain", help="comma-separated; default: guessed from each file, "
                        "including the writing language when recognized")
    parser.add_argument("--theme", choices=terminal.THEMES, default="auto",
                        help="interactive report colors. Pipes and machine output stay plain")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="machine-readable output")
    output.add_argument("--sarif", action="store_true", help="write SARIF 2.1.0 to stdout")
    parser.add_argument("--ignore-rule", metavar="ID", action="append", type=str.upper, default=[],
                        help="skip a rule by ID for this run; repeat to skip several")
    parser.add_argument("--max-score", type=float, help="exit 1 if any file scores above this")
    parser.add_argument("--changed-since", metavar="REF",
                        help="score only the lines added or changed since the branch left REF, "
                             "such as main: committed or not, and files git does not track yet")
    parser.add_argument("--top", type=int, default=12, help="rules to show per file")
    lookup = parser.add_mutually_exclusive_group()
    lookup.add_argument("--list-rules", action="store_true", help="print every rule and exit")
    lookup.add_argument("--explain", metavar="ID", type=str.upper,
                        help="show a rule's purpose, scoring, examples and sources")
    args = parser.parse_args(argv)

    display = None if args.json or args.sarif else terminal.for_stdout(args.theme)
    if (args.list_rules or args.explain is not None) and args.sarif:
        parser.error("--sarif requires scoring input")
    ignored = set(args.ignore_rule)
    if ignored or args.explain is not None or (args.list_rules and args.json):
        catalogue = review_report.catalogue(RULES_DIR)
        requested = ignored | ({args.explain} if args.explain is not None else set())
        missing = requested - catalogue.keys()
        if missing:
            parser.error(f"unknown rule {sorted(missing)}; see --list-rules")
        if args.explain is not None:
            rule = catalogue[args.explain]
            detail = json.dumps(rule, indent=2, ensure_ascii=False) if args.json else review_report.explain(rule)
            print(display.explain(detail) if display else detail)
            return 0
        if args.list_rules and args.json:
            print(json.dumps(list(catalogue.values()), indent=2, ensure_ascii=False))
            return 0
    if args.list_rules:
        try:
            if display:
                print(display.header("Rule catalog") + "\n")
            for domain in available_domains():
                for rule in load_rules(domain)["rules"]:
                    weight = "-" if rule.get("scored", True) is False else rule.get("weight", 1)
                    print(display.rule(rule, domain, weight) if display else
                          f"{rule['id']:<6} {domain:<10} w={weight:<4} {rule['title']}")
            sys.stdout.flush()
        except BrokenPipeError:
            # A reader such as head has enough rows. Avoid another flush on shutdown.
            if sys.stdout is sys.__stdout__:
                sys.stdout = None
        return 0
    if not args.paths:
        parser.error("give at least one path, or '-' for stdin")
    if args.max_score is not None and (not math.isfinite(args.max_score) or args.max_score < 0):
        parser.error("--max-score must be a finite nonnegative number")
    if args.top < 0:
        parser.error("--top must be a nonnegative number")
    if args.paths.count("-") > 1:
        parser.error("stdin can only be read once")
    if args.stdin_filename is not None and ("-" not in args.paths or not args.stdin_filename.strip()):
        parser.error("--stdin-filename needs a filename and '-' for stdin")
    if (args.sarif or sarif_path is not None) and "-" in args.paths and not args.stdin_filename:
        parser.error("SARIF needs --stdin-filename for stdin")

    forced = [d.strip() for d in args.domain.split(",")] if args.domain else None
    unknown = set(forced or []) - set(available_domains())
    if unknown:
        parser.error(f"unknown domain {sorted(unknown)}; choose from {available_domains()}")

    changed = None
    if args.changed_since:
        if "-" in args.paths:
            parser.error("--changed-since scores files, not stdin")
        # git runs where the files are, which may be another repository than the current folder.
        first = Path(args.paths[0])
        where = first if first.is_dir() else first.parent
        try:
            changed = changed_lines(args.changed_since, where if where.is_dir() else Path("."))
        except GitError as exc:
            print(f"--changed-since {args.changed_since}: {exc}", file=sys.stderr)
            return 2

    cache: dict[str, dict] = {}
    sarif = review_report.Sarif(ignored) if args.sarif or sarif_path is not None else None
    results, worst = [], 0.0
    for path in iter_files(args.paths):
        lines = None
        if str(path) == "-":
            name, text = args.stdin_filename or "<stdin>", sys.stdin.read()
            domains = forced or (detect_domains(Path(name), text) if args.stdin_filename
                                 else localise(["writing"], text))
            if not domains:
                parser.error(f"cannot infer an area for {name}; pass --domain")
        else:
            if changed is not None and path.resolve() not in changed:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError) as exc:
                print(f"skipped {path}: {exc}", file=sys.stderr)
                continue
            # The area and the language come from the whole file, which says more than a few lines.
            name, domains = str(path), forced or detect_domains(path, text)
            if changed is not None:
                lines = changed[path.resolve()]
                if lines is None:  # not tracked yet, so every line is new
                    lines = set(range(1, text.count("\n") + 2))
        for domain in domains:
            if domain not in cache:
                data = load_rules(domain)
                data["rules"] = [rule for rule in data["rules"] if rule["id"] not in ignored]
                cache[domain] = data
            rules = cache[domain]
            locations = {} if sarif is not None else None
            result = score_text(text, domain, rules, lines, locations=locations)
            result["file"] = name
            if sarif is not None:
                sarif.add(result, rules, locations)
            if not args.sarif:
                results.append(result)
            worst = max(worst, result["score"])

    if sarif_path is not None:
        sarif_path.write_text(json.dumps(sarif.document(), ensure_ascii=False) + "\n", encoding="utf-8")
    if args.sarif:
        print(json.dumps(sarif.document(), indent=2, ensure_ascii=False))
    elif args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    elif display and results:
        print(display.review(results, args.top, args.max_score))
    else:
        if not results and changed is not None:
            print(f"nothing to score (no supported file changed since {args.changed_since})",
                  file=sys.stderr)
        elif not results:
            print("nothing to score (no supported files found)", file=sys.stderr)
        print("\n\n".join(format_report(r["file"], r, args.top) for r in results))
    if args.max_score is not None and worst > args.max_score:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
