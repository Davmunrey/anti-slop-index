# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Append opt-in, local token counts in Trazum's JSONL format."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import stat
import sys

_BAD_PATH = ("Choose a private .jsonl file in an existing directory on POSIX. Use mode 0600, "
             "no links and a final newline. No request was sent.")
_MISSING = ("No Trazum row written. The provider did not return usable token counts. "
            "The request may still be billed.")
_UNSAVED = ("Could not confirm the Trazum usage write. Check the local file. "
            "Do not repeat a paid request to repair the log.")


def _counts(source, required, optional=()):
    if not isinstance(source, dict) or not all(field in source for field in required):
        raise ValueError
    values = {field: source[field] for field in required + optional if field in source}
    if any(type(n) is not int or not 0 <= n <= 10**9 for n in values.values()):
        raise ValueError
    return values


def _tokens(protocol, source):
    """Preserve provider accounting. Trazum handles cache and reasoning tokens."""
    if protocol == "gemini":
        usage = _counts(source, ("promptTokenCount", "candidatesTokenCount"),
                        ("thoughtsTokenCount", "toolUsePromptTokenCount", "cachedContentTokenCount"))
        if usage.get("cachedContentTokenCount", 0) > usage["promptTokenCount"]:
            raise ValueError
    elif protocol == "anthropic":
        usage = _counts(source, ("input_tokens", "output_tokens"),
                        ("cache_read_input_tokens", "cache_creation_input_tokens"))
        if source.get("cache_creation") is not None:
            split = _counts(source["cache_creation"], (), ("ephemeral_5m_input_tokens", "ephemeral_1h_input_tokens"))
            if split:
                if "cache_creation_input_tokens" in usage and sum(split.values()) != usage["cache_creation_input_tokens"]:
                    raise ValueError
                usage["cache_creation"] = split
    else:
        if protocol == "chat":
            fields = ("prompt_tokens", "completion_tokens")
        elif protocol == "responses":
            fields = ("input_tokens", "output_tokens")
        else:
            raise ValueError
        usage = _counts(source, fields)
        if "total_tokens" in source and _counts(source, ("total_tokens",))["total_tokens"] != sum(usage.values()):
            raise ValueError
        details = fields[0] + "_details"
        if source.get(details) is not None:
            cache = _counts(source[details], (), ("cached_tokens", "cache_write_tokens"))
            if sum(cache.values()) > usage[fields[0]]:
                raise ValueError
            if cache:
                usage[details] = cache
    if not any(sum(value.values()) if isinstance(value, dict) else value for value in usage.values()):
        raise ValueError
    return usage


def _open(filename):
    """Walk relative to directory descriptors so a link cannot redirect the log."""
    path = Path(filename)
    if os.name != "posix" or path.suffix != ".jsonl" or not filename.isprintable() or ":" in filename:
        raise ValueError
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
    parent = os.open(path.anchor or ".", flags)
    try:
        for part in path.parent.parts[int(path.is_absolute()):]:
            child = os.open(part, flags, dir_fd=parent)
            os.close(parent)
            parent = child
        return os.open(path.name, os.O_CREAT | os.O_RDWR | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK,
                       0o600, dir_fd=parent)
    finally:
        os.close(parent)


def _check(fd):
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1
            or info.st_size and os.pread(fd, 1, info.st_size - 1) != b"\n"):
        raise ValueError


@contextmanager
def writer(filename, model, protocol):
    """Preflight before sending. Log failures must never trigger another request."""
    fd = None
    try:
        try:
            fd = _open(filename)
            _check(fd)
        except (OSError, ValueError):
            raise ValueError(_BAD_PATH) from None

        def append(source):
            try:
                usage = _tokens(protocol, source)
            except ValueError:
                print(_MISSING, file=sys.stderr)
                return
            # The caller supplies the previewed model name, never a response ID.
            row = dict(timestamp=datetime.now(timezone.utc).isoformat(), model=model,
                       label="anti-slop-advise", interactive=True)
            row["usageMetadata" if protocol == "gemini" else "usage"] = usage
            line = (json.dumps(row, separators=(",", ":")) + "\n").encode()
            try:
                _check(fd)
                if os.write(fd, line) != len(line):
                    raise OSError
                os.fsync(fd)
            except (OSError, ValueError):
                print(_UNSAVED, file=sys.stderr)

        yield append
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                print(_UNSAVED, file=sys.stderr)
