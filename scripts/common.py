# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Shared helpers for the index scripts. Standard library only."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_DIR = ROOT / "index"
SKILLS_DIR = ROOT / "skills"
RULES_DIR = ROOT / "scorer" / "rules"
README = ROOT / "README.md"
REPO_URL = "https://github.com/Davmunrey/anti-slop-index"
CREDIT_MARK = "Anti-Slop Index"


def load_config() -> dict:
    return json.loads((INDEX_DIR / "domains.json").read_text(encoding="utf-8"))


def entry_files() -> list[Path]:
    return sorted(p for p in INDEX_DIR.glob("*/*.json"))


def load_entries() -> list[tuple[Path, dict]]:
    return [(path, json.loads(path.read_text(encoding="utf-8"))) for path in entry_files()]


def entry_filename(entry: dict) -> str:
    """owner/name -> owner--name.json; a folder inside a repository adds --<last folder>;
    non-GitHub resources use web--<slug>.json."""
    if entry.get("repo"):
        name = entry["repo"].replace("/", "--")
        if entry.get("path"):
            name += "--" + entry["path"].strip("/").split("/")[-1]
        return name + ".json"
    return "web--" + entry["slug"] + ".json"


def entry_identity(entry: dict) -> str:
    """What makes an entry unique: the repository (plus folder, if any) or the URL."""
    if entry.get("repo"):
        return (entry["repo"] + ("#" + entry["path"].strip("/") if entry.get("path") else "")).lower()
    return entry.get("url", "").lower()


def entry_name(entry: dict) -> str:
    if entry.get("title"):
        return entry["title"]
    if entry.get("path"):
        return f"{entry['repo']}: {entry['path'].strip('/').split('/')[-1]}"
    return entry["repo"]


def entry_url(entry: dict) -> str:
    if entry.get("url"):
        return entry["url"]
    if entry.get("path"):
        return f"https://github.com/{entry['repo']}/tree/HEAD/{entry['path'].strip('/')}"
    return f"https://github.com/{entry['repo']}"


def write_entry(path: Path, entry: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _token() -> str | None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token
    # Only use a CLI installed on an absolute PATH outside the checkout.
    dirs = [folder for folder in os.get_exec_path() if Path(folder).is_absolute()
            and Path(folder).resolve() != ROOT and ROOT not in Path(folder).resolve().parents]
    binary = shutil.which("gh", path=os.pathsep.join(dirs))
    if not binary:
        return None

    async def read_token():
        pipe = asyncio.subprocess
        child = await asyncio.create_subprocess_exec(binary, "auth", "token", "--hostname", "github.com",
                                                    stdin=pipe.DEVNULL, stdout=pipe.PIPE, stderr=pipe.DEVNULL)
        try:
            stdout, _ = await asyncio.wait_for(child.communicate(), 10)
            return None if child.returncode else stdout.decode().strip() or None
        finally:
            if child.returncode is None:
                child.kill()
                await child.wait()

    try:
        return asyncio.run(read_token())
    except (OSError, UnicodeError, asyncio.TimeoutError):
        return None


class GitHubRedirects(urllib.request.HTTPRedirectHandler):
    """Repository renames may redirect within the API. Keep lookups on that origin."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urlsplit(newurl)
        if (target.scheme, target.netloc.lower()) != ("https", "api.github.com"):
            raise urllib.error.URLError("Expected a redirect within the GitHub API")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def github_get(path: str) -> dict | None:
    """GET api.github.com/<path>. Returns None on 404; raises on other errors."""
    request = urllib.request.Request(
        f"https://api.github.com/{path.lstrip('/')}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "anti-slop-index"},
    )
    token = _token()
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.build_opener(GitHubRedirects()).open(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        # Callers need only the response status. Always release the error stream.
        exc.close()
        if exc.code == 404:
            return None
        raise


def repo_stats(repo: str) -> dict | None:
    """Live facts about a repository, in the shape stored under an entry's "stats" key."""
    data = github_get(f"repos/{repo}")
    if data is None:
        return None
    license_info = data.get("license") or {}
    spdx = license_info.get("spdx_id")
    return {
        "full_name": data["full_name"],
        "description": data.get("description") or "",
        # GitHub reports NOASSERTION when a license file exists but is not a known license.
        "license": "custom" if spdx == "NOASSERTION" else spdx,
        "stars": data["stargazers_count"],
        "pushed": (data.get("pushed_at") or "")[:10],
        "archived": bool(data.get("archived")),
    }
