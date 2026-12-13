# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Collect an explicit local selection or a complete bounded set of Git patches."""
import re
import stat
from pathlib import Path, PurePosixPath

from . import review_diff, verify_compare, web
from .verify_sensitive import inspect_sensitive

MAX_FILES = 8
MAX_BYTES = 32 * 1024
_SUFFIXES = {
    ".astro", ".bash", ".c", ".cc", ".cjs", ".clj", ".cpp", ".cs", ".css", ".cts",
    ".cxx", ".dart", ".erl", ".ex", ".exs", ".fs", ".go", ".graphql", ".groovy", ".h",
    ".hh", ".hpp", ".hs", ".html", ".hxx", ".java", ".jl", ".js", ".jsx", ".kt",
    ".kts", ".less", ".lua", ".m", ".mjs", ".mm", ".mts", ".php", ".pl", ".pm",
    ".proto", ".ps1", ".py", ".pyi", ".r", ".rb", ".rs", ".sass", ".scala", ".scss",
    ".sh", ".sol", ".sql", ".svelte", ".swift", ".ts", ".tsx", ".vb", ".vue", ".zig",
    ".zsh",
}
_PRIVATE = re.compile(
    r"(?:^|[./_-])(?:env|credentials?|secrets?|tokens?|passwords?|passwd|api[_-]?keys?|"
    r"private[_-]?keys?|id_rsa|id_ed25519|service[_-]?account)(?:$|[./_-])", re.IGNORECASE)
_MATERIAL = re.compile(
    r"asi_[A-Za-z0-9_-]{43}|"
    r"(?<![A-Za-z0-9])(?:sk-|gsk_|hf_|AIza|xai-|nvapi-|pplx-|csk-)[A-Za-z0-9_-]{20,}|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bbearer[ \t]+[A-Za-z0-9._~+/-]{12,}|"
    r"\b(?:api[_-]?key|password|token|secret)\b[\x22']?\s*[:=]\s*[\x22'`][^\x22'`\r\n]{4,}[\x22'`]", re.IGNORECASE)
_LIMIT = "Select 1 to 8 distinct source files with at most 32 KiB of source or patch text."


class _Rejected(ValueError):
    """Only these static explanations are safe to display."""


def sensitive(text):
    """Apply the same conservative checks to request metadata, source and model text."""
    return bool(inspect_sensitive(text) or _MATERIAL.search(text))


def _name(raw):
    name = raw.removeprefix("./")
    path = PurePosixPath(name)
    if (not name or not name.isprintable() or len(name.encode()) > 512 or name != path.as_posix()
            or path.is_absolute() or ":" in name or "\\" in name or any(p.startswith(".") for p in path.parts)
            or path.suffix.lower() not in _SUFFIXES or _PRIVATE.search(name) or sensitive(name)):
        raise _Rejected("Choose project-relative source paths without hidden or credential files.")
    return name


def _source(data):
    text = data.decode("utf-8")
    if (text.startswith("version https://git-lfs.github.com/spec/v1")
            or any(c not in "\r\n\t" and not c.isprintable() for c in text.removeprefix("\ufeff"))):
        raise _Rejected("Select complete UTF-8 source without control characters or Git LFS pointers.")
    if sensitive(text):
        raise _Rejected("Possible credential in the selected material. Review it locally.")
    return text


def _local(name):
    path = Path(name)
    if any(parent.is_symlink() for parent in path.parents):
        raise _Rejected("Select regular files without links.")
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or path.resolve(strict=True) != Path.cwd() / path:
        raise _Rejected("Select regular files without links.")
    if info.st_size > MAX_BYTES:
        raise _Rejected(_LIMIT)
    with web.existing_file(path, info, "rb") as stream:
        data = stream.read(info.st_size + 1)
    if len(data) != info.st_size:
        raise _Rejected("The file changed during review. Preview again.")
    return _source(data)


def _patches(names, base, head):
    first = verify_compare._commit(base)
    last = first if base == head else verify_compare._commit(head)
    old = verify_compare._tree(first)
    new = old if first == last else verify_compare._tree(last)
    changed = {path for path in old.keys() | new.keys() if old.get(path) != new.get(path)}
    if not names:
        if not 1 <= len(changed) <= MAX_FILES:
            raise _Rejected(_LIMIT)
        names = [_name(path) for path in sorted(changed)]
    if not changed.issuperset(names):
        raise _Rejected("Each selected file must differ between the two commits.")
    objects = verify_compare._Objects({first: old, last: new})

    def source(entry):
        if entry is None:
            return None
        if entry["mode"] not in verify_compare._REGULAR or entry["size"] > review_diff.MAX_BLOB:
            raise _Rejected("Only regular source blobs up to 128 KiB can be compared.")
        return _source(objects.blob(entry["sha"]))

    for name in names:
        # Scan both complete versions, including any removed credentials.
        yield name, review_diff.unified_patch(source(old.get(name)), source(new.get(name)), name)


def collect(paths: list[str], base=None, head=None) -> list[dict]:
    """Collect all requested material or reject the request before contacting a provider."""
    if (base is None) != (head is None):
        raise ValueError("Use both --base and --head to select a comparison.")
    if len(paths) > MAX_FILES or not paths and base is None:
        raise ValueError(_LIMIT)
    try:
        names = [_name(path) for path in paths]
        if len(set(names)) != len(names):
            raise _Rejected(_LIMIT)
        if base is None:
            field, pairs = "source", ((name, _local(name)) for name in names)
        else:
            field, pairs = "patch", _patches(names, base, head)
        remaining = MAX_BYTES
        result = []
        for name, value in pairs:
            remaining -= len(value.encode())
            if not value or remaining < 0:
                raise _Rejected(_LIMIT)
            result.append({"file": name, field: value})
        return result
    except _Rejected:
        raise
    except verify_compare._ERRORS + (RuntimeError,):
        raise ValueError("Cannot read the full selection. Check UTF-8, paths, local refs and diff limits.") from None
