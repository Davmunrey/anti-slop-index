# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Visibility rules for the public directory, index and feeds."""
import urllib.parse

MIN_PROJECT_STARS = 500


def listed_project(entry: dict) -> bool:
    """Apply the publication threshold only to recommendations, never to source collection."""
    stats = entry.get("stats")
    stars = stats.get("stars") if isinstance(stats, dict) else None
    return bool(entry.get("repo")) and type(stars) is int and stars >= MIN_PROJECT_STARS


def web_reference(entry: dict) -> bool:
    """A reference outside GitHub has no project star count."""
    url = urllib.parse.urlsplit(entry.get("url", ""))
    host = (url.hostname or "").rstrip(".")
    return (not entry.get("repo") and url.scheme in ("https", "http") and bool(host)
            and host != "github.com" and not host.endswith(".github.com"))
