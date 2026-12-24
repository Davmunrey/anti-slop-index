# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Shared page layout. Inline assets so a downloaded editor still works offline."""
from html import escape as esc

from common import REPO_URL, ROOT

SITE_URL = "https://davmunrey.github.io/anti-slop-index/"
NAVIGATION = (("setup", "Set up"), ("skills", "Skills"), ("directory", "Directory"), ("review", "Editor"),
              ("compare", "Compare replies"), ("bench", "Reviewer scores"))

MARK = ('<svg viewBox="0 0 64 64" aria-hidden="true" focusable="false">'
        '<rect class="mark-ink" x="3" y="36" width="38" height="18" rx="1.5"/>'
        '<path class="mark-cut" d="M1 45H36C48 45 56 36 56 25C56 15 44 13 43 23C42 32 50 37 60 33"/>'
        '</svg>')

# Basic typography and colors apply to static content too.
BASE_CSS = """
:root{--paper:#fff;--ink:#16181d;--red:#e5321b;--red-text:#c4260f;--blue:#1f49b6;--grey:#6b7078;
--rule:#d9dbdf;--tint:#f5f6f7;
--strike:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'%3E%3Crect width='100%25' height='100%25' fill='%23e5321b'/%3E%3C/svg%3E");
--text:system-ui,-apple-system,"Segoe UI","Noto Sans",sans-serif;
--mono:ui-monospace,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace}
@media (prefers-color-scheme:dark){:root{--paper:#111317;--ink:#e9eaec;--red-text:#f04a32;
--blue:#8fb0ff;--grey:#9ca2aa;--rule:#2e323a;--tint:#191c21}}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{color-scheme:light dark;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg-grouped);color:var(--ink);font:1rem/1.55 var(--text);letter-spacing:-.015em}
.wrap{max-width:76rem;margin:0 auto;padding:env(safe-area-inset-top) clamp(1rem,4vw,3.5rem) 0}
a{color:var(--blue);text-decoration-thickness:1px;text-underline-offset:.18em}
a:hover{text-decoration-thickness:2px}
:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
.skip{position:absolute;left:-999rem}
.skip:focus{left:1rem;top:1rem;background:var(--paper);padding:.5rem .75rem;z-index:1}
code,pre,kbd{font-family:var(--mono);font-size:.875em}
pre{margin:.6rem 0 1.1rem;padding:.8rem 1rem;background:var(--tint);border-radius:2px;overflow:auto;
line-height:1.5;font-size:.8125rem}
pre b{font-weight:inherit;color:var(--red-text)}
h1,h2,h3,p{margin:0}
h2{font-size:1.6rem;line-height:1.2;font-weight:650;letter-spacing:-.012em;margin:0 0 .7rem}
p+p{margin-top:.7rem}
.small{font-size:.8125rem;color:var(--grey)}
.small code,.legend code{font-size:.75rem}
pre code{font-size:inherit}

.mast{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.4rem 2rem;
padding:.75rem 0}
.brand{display:flex;align-items:center;gap:.55rem;font-size:1.2rem;font-weight:650;letter-spacing:-.01em}
.brand svg{width:2.5rem;height:2.5rem;flex:none;margin-top:-.55rem}
.mark-ink{fill:var(--ink)}
.mark-cut{fill:none;stroke:var(--red);stroke-width:5.5;stroke-linecap:round;stroke-linejoin:round}
.mast nav{display:flex;flex-wrap:wrap;gap:.2rem 1.2rem;font-size:.9375rem}
"""

def asset(name):
    return (ROOT / "scripts" / name).read_text(encoding="utf-8")


def intro(lead, subject, description):
    """The red pencil underlines the subject without crossing out an action."""
    return f"""<header class="page-intro">
<h1>{esc(lead)} <span class="inked">{esc(subject)}<svg aria-hidden="true" viewBox="0 0 230 46"
preserveAspectRatio="none" fill="none">
<path pathLength="1" d="M5 38 Q85 28 174 31 C204 32 218 22 215 10 C212 -1 197 1 199 13 C201 24 215 23 226 18"/>
</svg></span></h1>
<p>{esc(description)}</p>
</header>"""


def start(title, description, area="", css="", *, base_css=BASE_CSS, mark=MARK):
    prefix = "../" if area else ""
    route = f"{area}/" if area else ""
    links = []
    for key, label in NAVIGATION:
        current = ' aria-current="page"' if key == area else ''
        links.append(f'<a href="{prefix}{key}/"{current}>{label}</a>')
    icon = f"{prefix}favicon.svg"
    policy = ""
    if area == "compare":
        policy = '<meta name="robots" content="noindex">'
    if area == "setup":
        # The page only builds a link. Block requests, so a repository name cannot leave the browser from here.
        policy = """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'none'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">"""
    if area == "review":
        icon = "data:,"
        policy = """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; worker-src blob:; img-src data: blob:; connect-src 'none'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">"""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
{policy}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{SITE_URL}{route}">
<link rel="icon" href="{icon}" type="image/svg+xml">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{SITE_URL}{route}">
<meta property="og:image" content="{SITE_URL}social-preview.png">
<meta name="twitter:card" content="summary_large_image">
<style>{base_css}{asset("navigation.css")}{css}</style>
</head>
<body class="{area or 'home'}">
<a class="skip" href="#content">Skip to content</a>
<div class="wrap">
<header class="mast">
<a class="brand" href="{prefix or './'}">{mark}Anti-Slop Index</a>
<nav aria-label="Main">
{"".join(links)}
<a href="{REPO_URL}">GitHub <svg aria-hidden="true" viewBox="0 0 16 16" width="14" height="14">
<path d="M4 12 12 4M4 4h8v8" stroke="currentColor" stroke-width="1.7" fill="none"/></svg></a>
</nav>
</header>
<main id="content">
"""


def footer():
    return f"""</main>
<footer class="foot">
<span>Anti-Slop Index · <a href="{REPO_URL}/blob/HEAD/LICENSE">CC BY 4.0</a> /
<a href="{REPO_URL}/blob/HEAD/LICENSE-CODE">Apache 2.0</a></span>
<a href="{REPO_URL}/blob/HEAD/scorer/README.md">CLI guide</a>
<a href="{REPO_URL}/tree/HEAD/evals">Evaluations</a>
<a href="{REPO_URL}/tree/HEAD/i18n">Translations</a>
<a href="{REPO_URL}/issues/new/choose">Feedback</a>
</footer></div>"""
