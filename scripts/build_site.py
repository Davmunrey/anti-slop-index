#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Build the project site in docs/, served by GitHub Pages: the index page, and the blind
comparison page in docs/compare/, whose parts are in compare_page.py.

    python3 scripts/build_site.py          # rewrite docs/
    python3 scripts/build_site.py --check  # exit 1 if docs/ is out of date

The page is generated from the same files as the README: index/ for the entries,
skills/ for the skills table and scorer/rules/ for the rule counts. The marked
paragraph at the top is scored at build time by scorer/slop_score.py, so every
strike on it is a real hit. Design decisions are recorded in BRAND.md.
Standard library only.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

from common import (REPO_URL, ROOT, RULES_DIR, SKILLS_DIR, entry_name, entry_url, load_config,
                    load_entries)

sys.path.insert(0, str(ROOT / "scorer"))
import slop_score  # noqa: E402

import compare_page  # noqa: E402

DOCS = ROOT / "docs"
ASSETS = ROOT / "assets"
SITE_URL = "https://davmunrey.github.io/anti-slop-index/"
COPIED = ["favicon.svg", "social-preview.png"]   # assets the page links to
TIER_ORDER = {"core": 0, "notable": 1, "niche": 2}
LANGUAGES = {"zh": "Chinese", "zh-TW": "Traditional Chinese", "ko": "Korean", "ja": "Japanese",
             "es": "Spanish", "ru": "Russian", "de": "German", "fr": "French", "pt": "Portuguese",
             "pt-BR": "Brazilian Portuguese", "it": "Italian", "id": "Indonesian", "tr": "Turkish"}
CREDIT = ("Based on Anti-Slop Index by Davmunrey and contributors "
          f"({REPO_URL}), licensed CC BY 4.0.")

# The paragraph on the proof. Written to read like stock generated prose. Which parts get
# struck is decided by the scorer when the page is built, never by hand.
SPECIMEN = (
    "In today's fast-paced world, caching is not just a performance trick, it's a mindset. "
    "It's worth noting that a well-tuned cache plays a crucial role in every request, "
    "highlighting the team's commitment to speed. The result? Pages that load in 80 ms. "
    "Fast. Simple. Reliable.\n\n"
    "In conclusion, caching matters."
)
SET_WIDTH = 44   # characters to a line of the proof; a galley is set to a fixed measure

# The loop of the delete mark, drawn after each strike. Same curve as assets/mark.svg.
DELE = ('<svg class="dele" viewBox="0 0 28 38" aria-hidden="true" focusable="false">'
        '<path pathLength="1" d="M0 33C12 33 20 24 20 13C20 3 8 1 7 11C6 20 14 25 24 21"/></svg>')

MARK = ('<svg viewBox="0 0 64 64" aria-hidden="true" focusable="false">'
        '<rect class="mark-ink" x="3" y="36" width="38" height="18" rx="1.5"/>'
        '<path class="mark-cut" d="M1 45H36C48 45 56 36 56 25C56 15 44 13 43 23C42 32 50 37 60 33"/>'
        '</svg>')

# The tokens and the masthead, shared with the comparison page.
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
body{margin:0;background:var(--paper);color:var(--ink);font:1rem/1.55 var(--text)}
.wrap{max-width:92rem;margin:0 auto;padding:0 clamp(1rem,4vw,3.5rem) 4rem}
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
padding:1.1rem 0 .9rem;border-bottom:1px solid var(--rule)}
.brand{display:flex;align-items:center;gap:.55rem;font-size:1.2rem;font-weight:650;letter-spacing:-.01em}
.brand svg{width:2.5rem;height:2.5rem;flex:none;margin-top:-.55rem}
.mark-ink{fill:var(--ink)}
.mark-cut{fill:none;stroke:var(--red);stroke-width:5.5;stroke-linecap:round;stroke-linejoin:round}
.mast nav{display:flex;flex-wrap:wrap;gap:.2rem 1.2rem;font-size:.9375rem}
"""

CSS = BASE_CSS + """
.top{display:grid;gap:2.5rem 4.5rem;padding:3rem 0 0;align-items:start}
.lead{font-size:clamp(1.4rem,1.02rem + 1.55vw,2.05rem);line-height:1.26;font-weight:560;
letter-spacing:-.014em;max-width:21em;text-wrap:balance;margin-bottom:1.2rem}
.top .sub{color:var(--grey);max-width:33em}
.top .sub b{color:var(--ink);font-weight:600;font-variant-numeric:tabular-nums}

.proof{margin:0;border-top:2px solid var(--ink);border-bottom:1px solid var(--rule)}
.proof figcaption{padding:.45rem 0 .5rem;border-bottom:1px solid var(--rule)}
.proof{container-type:inline-size}
.galley{padding:.9rem 0 1rem;font-size:1.0625rem;line-height:2.15}
.galley p+p{margin-top:.2rem}
.note{display:none}
.cut{color:inherit;text-decoration:none;background:var(--strike) no-repeat 0 61%/100% .13em}
.dele{display:inline-block;width:.9em;height:1.2em;margin:0 0 0 -.1em;vertical-align:.07em;overflow:visible}
.dele path{fill:none;stroke:var(--red);stroke-width:4;stroke-linecap:round;stroke-linejoin:round}
.tag{font:500 .75rem/1.25 var(--mono);color:var(--red-text);vertical-align:.3em;margin-right:.35em;
white-space:nowrap}
.legend{list-style:none;margin:0;padding:.55rem 0 .7rem;border-top:1px solid var(--rule);
columns:15rem;column-gap:2rem;font-size:.8125rem;color:var(--grey)}
.legend code{color:var(--red-text);margin-right:.5em}
.legend li{break-inside:avoid;padding:.08rem 0}
.proof .small{padding:.5rem 0 .65rem;border-top:1px solid var(--rule)}
/* Where the proof is wide enough it is set line for line, with the rule IDs in the margin. */
@container (min-width:34rem){
.galley{display:grid;grid-template-columns:max-content 1fr;padding:0}
.galley p,.line{display:contents}
.set{white-space:nowrap;padding-right:1.25rem}
.note{display:block;padding-left:.9rem;border-left:1px solid var(--rule);
font:500 .75rem/2.284rem var(--mono);color:var(--red-text);white-space:nowrap}
.tag{display:none}
.galley p:first-child .line:first-child>*{padding-top:.9rem}
.galley p+p .line:first-child>*{padding-top:.55rem}
.galley p:last-child .line:last-child>*{padding-bottom:1rem}
}
@media (prefers-reduced-motion:no-preference){
.cut{animation:strike .4s cubic-bezier(.23,1,.32,1)}
.dele path{stroke-dasharray:1;animation:loop .6s cubic-bezier(.23,1,.32,1)}
}
@keyframes strike{from{background-size:0 .13em}}
@keyframes loop{from,55%{stroke-dashoffset:1}to{stroke-dashoffset:0}}

.pair{display:grid;gap:3.25rem 4.5rem;padding-top:4rem}
.pair>section{min-width:0;max-width:44rem}
table{border-collapse:collapse;width:100%;margin:.9rem 0 1.2rem;font-size:.9375rem}
th,td{text-align:left;vertical-align:top;padding:.45rem 1rem .45rem 0;border-bottom:1px solid var(--rule)}
th{font-size:.8125rem;font-weight:600;color:var(--grey)}
td.num,th.num{text-align:right;padding-right:0;font-variant-numeric:tabular-nums}
td code{white-space:nowrap}
@media (max-width:35.99rem){
.skills thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.skills tr{display:grid;grid-template-columns:1fr auto;gap:.1rem 1rem;padding:.55rem 0;border-bottom:1px solid var(--rule)}
.skills td{padding:0;border:0}
.skills td:nth-child(2){grid-area:2/1/3/3;color:var(--grey)}
.skills td.num::after{content:" words";color:var(--grey)}
}

.index{padding-top:4.25rem}
.index>p{max-width:44rem}
.tools{display:flex;flex-wrap:wrap;gap:.7rem 1.1rem;align-items:end;margin-top:1.3rem}
.tools label{display:grid;gap:.2rem;font-size:.8125rem;color:var(--grey)}
.tools input,.tools select,.tools button{font:inherit;font-size:.9375rem;color:var(--ink);
background:var(--paper);border:1px solid var(--grey);border-radius:2px;padding:.4rem .6rem;min-height:2.5rem}
.tools input{width:min(19rem,78vw)}
.tools button{cursor:pointer}
.tools button[aria-pressed=true]{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.tools output{font-size:.8125rem;color:var(--grey);padding-bottom:.65rem;font-variant-numeric:tabular-nums}
.areas{list-style:none;display:flex;flex-wrap:wrap;gap:.15rem 1.3rem;margin:1.3rem 0 0;padding:0;font-size:.9375rem}
.areas span{color:var(--grey);font-variant-numeric:tabular-nums;margin-left:.3em}

.area{padding-top:2.9rem}
.area h3{display:flex;align-items:baseline;padding-top:.55rem;border-top:2px solid var(--ink);
font-size:1.15rem;font-weight:650;letter-spacing:-.005em}
.area h3 .n{font-weight:400;color:var(--grey);font-variant-numeric:tabular-nums}
.area .blurb{color:var(--grey);font-size:.9375rem;max-width:46rem;margin-top:.2rem}
.area .blurb+.blurb{margin-top:.15rem}
.entries{list-style:none;margin:1.15rem 0 0;padding:0;display:grid;
grid-template-columns:repeat(auto-fill,minmax(min(100%,19.5rem),1fr));gap:.95rem 3rem;align-items:start}
.head{display:flex;align-items:baseline}
.name{min-width:0;padding-left:1em;text-indent:-1em;overflow-wrap:anywhere}
.core .name{font-weight:650}
.dots{flex:1 1 1.25rem;min-width:1.25rem;margin:0 .45rem;border-bottom:1px dotted var(--grey)}
.stars{white-space:nowrap;font-variant-numeric:tabular-nums}
.entry details{margin-left:1em}
.entry summary{font-size:.8125rem;color:var(--grey);cursor:pointer;padding:.12rem 0}
.entry summary:hover{color:var(--ink)}
.entry details p{font-size:.9375rem;line-height:1.48;margin:.3rem 0 0;max-width:34rem}
.entry .verdict{font-style:italic}

footer{margin-top:4.5rem;padding-top:1rem;border-top:1px solid var(--rule);max-width:46rem}
blockquote{margin:.8rem 0;padding:0 0 0 1.1rem;border-left:1px solid var(--grey)}
@media (min-width:66rem){
.top{grid-template-columns:minmax(0,5fr) minmax(0,6fr)}
.pair{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
}
@media print{
.tools,.mast nav,.skip{display:none}
.cut{background:none;text-decoration:line-through;animation:none}
details>*{display:block}
}
"""

JS = """
(function(){
var tools=document.getElementById('tools');if(!tools)return;tools.hidden=false;
var q=document.getElementById('q'),kind=document.getElementById('kind'),area=document.getElementById('area'),
order=document.getElementById('order'),all=document.getElementById('open-all'),count=document.getElementById('count');
var items=[].slice.call(document.querySelectorAll('.entry')),total=items.length;
function apply(){
var words=q.value.toLowerCase().split(/\\s+/).filter(Boolean),k=kind.value,a=area.value,shown=0;
var openAll=all.getAttribute('aria-pressed')==='true';
items.forEach(function(li){
var ok=(!k||li.dataset.kind===k)&&(!a||li.dataset.area===a)&&
words.every(function(w){return li.dataset.text.indexOf(w)>-1;});
li.hidden=!ok;if(ok)shown++;
li.querySelector('details').open=openAll||li.classList.contains('core')||(ok&&words.length>0);
});
[].forEach.call(document.querySelectorAll('.area'),function(s){
s.hidden=!s.querySelector('.entry:not([hidden])');});
count.textContent=shown===total?total+' entries':shown+' of '+total+' entries';
}
function sort(){
var byStars=order.value==='stars';
[].forEach.call(document.querySelectorAll('.entries'),function(list){
[].slice.call(list.children).sort(function(x,y){
return (byStars&&(y.dataset.stars-x.dataset.stars))||(x.dataset.i-y.dataset.i);
}).forEach(function(li){list.appendChild(li);});});
}
q.addEventListener('input',apply);kind.addEventListener('change',apply);area.addEventListener('change',apply);
order.addEventListener('change',sort);
all.addEventListener('click',function(){
var on=all.getAttribute('aria-pressed')!=='true';
all.setAttribute('aria-pressed',on);all.textContent=on?'Close the notes':'Open all notes';apply();});
apply();
})();
"""


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def stars_text(entry: dict) -> str:
    stars = (entry.get("stats") or {}).get("stars")
    if stars is None:
        return ""
    return f"{stars / 1000:.1f}k" if stars >= 1000 else str(stars)


def specimen() -> tuple[str, str, dict]:
    """The marked paragraph, its legend and the scorer's result for it."""
    rules = slop_score.load_rules("writing")
    spans = []
    for rule in rules["rules"]:
        for match in slop_score.find_hits(SPECIMEN, rule, "words"):
            start, end = match.span()
            while start < end and SPECIMEN[start] in " \n.,!?:;":
                start += 1
            while end > start and SPECIMEN[end - 1] in " \n":
                end -= 1
            if start < end:
                spans.append((start, end, rule["id"]))
    spans.sort()
    merged: list[list] = []
    for start, end, rid in spans:
        if merged and start < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
            if rid not in merged[-1][2]:
                merged[-1][2].append(rid)
        else:
            merged.append([start, end, [rid]])

    def set_line(a: int, b: int) -> str:
        out, at, notes = [], a, []
        for start, end, ids in merged:
            if end <= a or start >= b:
                continue
            lo = max(start, a)
            out.append(esc(SPECIMEN[at:lo]))
            if end <= b:   # the strike ends on this line: draw the loop and name the rule
                label = esc(" ".join(sorted(ids)))
                # U+2060 keeps the loop on the same line as the last struck word.
                out.append(f'<del class="cut">{esc(SPECIMEN[lo:end])}</del>&#8288;{DELE}'
                           f'<span class="tag">{label}</span>')
                notes.append(label)
                at = end
            else:          # it runs on to the next line, and takes the space between with it
                out.append(f'<del class="cut">{esc(SPECIMEN[lo:b])}</del>')
                at = b
        out.append(esc(SPECIMEN[at:b]))
        return (f'<span class="line"><span class="set">{"".join(out)}</span>'
                f'<span class="note">{" ".join(notes)}</span></span>')

    # Break each paragraph into lines of SET_WIDTH characters. A line keeps its trailing
    # space, so the same markup reads as running text where the proof is narrow.
    paragraphs, base = [], 0
    for para in SPECIMEN.split("\n\n"):
        lines, start = [], None
        for word in re.finditer(r"\S+", para):
            if start is not None and word.end() - start > SET_WIDTH:
                lines.append(set_line(base + start, base + word.start()))
                start = None
            if start is None:
                start = word.start()
        lines.append(set_line(base + start, base + len(para)))
        paragraphs.append("<p>" + "".join(lines) + "</p>")
        base += len(para) + 2
    used = sorted({rid for _, _, ids in merged for rid in ids})
    titles = {rule["id"]: rule["title"] for rule in rules["rules"]}
    legend = "\n".join(f"<li><code>{esc(rid)}</code>{esc(titles[rid])}</li>" for rid in used)
    result = slop_score.score_text(SPECIMEN, "writing", rules)
    return "\n".join(paragraphs), legend, result


def skills_rows() -> str:
    rows = []
    for skill in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        front, body = skill.read_text(encoding="utf-8").split("\n---\n", 1)
        description = next((line.split(":", 1)[1].strip().strip("\"'") for line in front.splitlines()
                            if line.startswith("description:")), "")
        first = description.split(". ")[0].rstrip(".")
        for opening in ("use when ", "use for "):
            if first.lower().startswith(opening):
                first = first[len(opening):]
        name = skill.parent.name
        rows.append(f'<tr><td><a href="{REPO_URL}/blob/HEAD/skills/{esc(name)}/SKILL.md">'
                    f'<code>{esc(name)}</code></a></td><td>{esc(first)}</td>'
                    f'<td class="num">{len(body.split())}</td></tr>')
    return "\n".join(rows)


def entry_item(entry: dict, order: int, area_title: str) -> str:
    stats = entry.get("stats") or {}
    languages = entry.get("languages", ["en"])
    meta = [entry["kind"]]
    if entry["evidence"] != "none":
        meta.append(entry["evidence"])
    meta.append("no license" if entry["license"] == "none" else entry["license"])
    if "en" not in languages:
        meta.append("for " + " and ".join(LANGUAGES.get(code, code) for code in languages))
    if stats.get("archived"):
        meta.append("archived")
    name = entry_name(entry)
    mine = entry.get("make_it_yours", "")
    text = " ".join([name, entry["summary"], entry["verdict"], mine, entry["license"], area_title] + meta).lower()
    stars = stars_text(entry)
    count = (f'<span class="dots"></span><span class="stars" title="{stats["stars"]:,} stars on GitHub">'
             f'{stars}</span>') if stars else ""
    tier = "core" if entry["tier"] == "core" else entry["tier"]
    return (f'<li class="entry {tier}" data-kind="{esc(entry["kind"])}" data-area="{esc(entry["domain"])}" '
            f'data-stars="{stats.get("stars") or 0}" data-i="{order}" data-text="{esc(text)}">'
            f'<div class="head"><a class="name" href="{esc(entry_url(entry))}">{esc(name)}</a>{count}</div>'
            f'<details{" open" if entry["tier"] == "core" else ""}><summary>{esc(", ".join(meta))}</summary>'
            f'<p>{esc(entry["summary"])}</p><p class="verdict">{esc(entry["verdict"])}</p>'
            + (f'<p class="mine"><b>To make it yours:</b> {esc(mine)}</p>' if mine else "")
            + '</details></li>')


def index_html() -> tuple[str, dict]:
    config = load_config()
    entries = [entry for _, entry in load_entries()]
    used = [d for d in config["domains"] if any(e["domain"] == d["id"] for e in entries)]
    sections, nav = [], []
    for domain in used:
        mine = sorted((e for e in entries if e["domain"] == domain["id"]),
                      key=lambda e: ("en" not in e.get("languages", ["en"]), TIER_ORDER[e["tier"]],
                                     -((e.get("stats") or {}).get("stars") or 0), entry_name(e).lower()))
        links = []
        if (SKILLS_DIR / f"anti-slop-{domain['id']}" / "SKILL.md").exists():
            links.append(f'distilled skill <a href="{REPO_URL}/blob/HEAD/skills/anti-slop-{domain["id"]}/SKILL.md">'
                         f'<code>anti-slop-{domain["id"]}</code></a>')
        if (RULES_DIR / f"{domain['id']}.json").exists():
            links.append(f'scorer rules <a href="{REPO_URL}/blob/HEAD/scorer/rules/{domain["id"]}.json">'
                         f'<code>{domain["id"]}.json</code></a>')
        ours = f'<p class="blurb">Ours: {" and ".join(links)}.</p>' if links else ""
        items = "\n".join(entry_item(e, i, domain["title"]) for i, e in enumerate(mine))
        sections.append(
            f'<section class="area" id="area-{esc(domain["id"])}">\n'
            f'<h3>{esc(domain["title"])}<span class="dots"></span><span class="n">{len(mine)}</span></h3>\n'
            f'<p class="blurb">{esc(domain["blurb"])}</p>{ours}\n'
            f'<ol class="entries">\n{items}\n</ol>\n</section>')
        nav.append(f'<li><a href="#area-{esc(domain["id"])}">{esc(domain["title"])}</a>'
                   f'<span>{len(mine)}</span></li>')
    kinds = sorted({e["kind"] for e in entries})
    facts = {
        "entries": len(entries), "areas": len(used),
        "checked": max(((e.get("stats") or {}).get("checked", "") for e in entries), default=""),
        "area_options": "".join(f'<option value="{esc(d["id"])}">{esc(d["title"])}</option>' for d in used),
        "kind_options": "".join(f'<option value="{esc(k)}">{esc(k)}</option>' for k in kinds),
        "nav": "\n".join(nav),
    }
    return "\n".join(sections), facts


def report_html(result: dict) -> str:
    """The scorer's own report for the specimen, with the hit counts in proof red."""
    text = esc(slop_score.format_report("draft.md", result, 12))
    return re.sub(r"(?m)^(\s+\w+\s+)(x\d+)", r"\1<b>\2</b>", text)


def build() -> str:
    marked, legend, result = specimen()
    sections, facts = index_html()
    rule_files = sorted(RULES_DIR.glob("*.json"))
    rule_count = sum(len(json.loads(p.read_text(encoding="utf-8"))["rules"]) for p in rule_files)
    skill_count = len(list(SKILLS_DIR.glob("*/SKILL.md")))
    hits = sum(f["hits"] for f in result["findings"])
    description = ("A curated index of the repositories that help you avoid generic AI output, "
                   "short skills distilled from them, and a scorer that tells you whether any of it works.")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Anti-Slop Index</title>
<meta name="description" content="{esc(description)}">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{SITE_URL}">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<meta property="og:type" content="website">
<meta property="og:title" content="Anti-Slop Index">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{SITE_URL}">
<meta property="og:image" content="{SITE_URL}social-preview.png">
<meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style>
</head>
<body>
<a class="skip" href="#index">Skip to the index</a>
<div class="wrap">
<header class="mast">
<h1 class="brand">{MARK}Anti-Slop Index</h1>
<nav aria-label="Sections">
<a href="#skills">Skills</a>
<a href="#scorer">Scorer</a>
<a href="#index">Index</a>
<a href="#left-out">Left out</a>
<a href="#license">License</a>
<a href="{REPO_URL}">GitHub</a>
</nav>
</header>
<main>
<div class="top">
<div>
<p class="lead">The repositories that help you avoid generic AI output, short skills distilled from them, and a scorer that tells you whether any of it works.</p>
<p class="sub">It covers writing, documentation, code, interface design, the UI kits agents build with, shipping an app, charts, slides, images, video, agent reply style, and tools that measure slop or defend against it.</p>
<p class="sub">The README is also in <a href="{REPO_URL}/blob/HEAD/i18n/README.md">{len(list((ROOT / "i18n").glob("README.*.md")))} languages</a>.</p>
<p class="sub">The index holds <b>{facts["entries"]}</b> entries in <b>{facts["areas"]}</b> areas, each read before it was listed. The scorer has <b>{rule_count}</b> rules, and every rule carries its own tests and sources.</p>
</div>
<figure class="proof">
<figcaption class="small">A paragraph of stock generated prose, marked by the scorer. Each strike is a rule that matched, and the code beside it is the rule.</figcaption>
<!-- slop-ignore-start: the specimen is slop on purpose -->
<div class="galley">
{marked}
</div>
<!-- slop-ignore-end -->
<ul class="legend">
{legend}
</ul>
<p class="small">{hits} hits in {result["size"]} words. A text this short is scored as if it had 200 words, which gives {result["score"]} weighted hits per 1,000.</p>
</figure>
</div>

<div class="pair">
<section id="skills">
<h2>Use the skills</h2>
<p>Each skill is a single Markdown file under 800 words. The sources behind every rule are credited in the <code>SOURCES.md</code> next to it.</p>
<table class="skills">
<thead><tr><th>Skill</th><th>Use it for</th><th class="num">Words</th></tr></thead>
<tbody>
{skills_rows()}
</tbody>
</table>
<p>In Claude Code, install all of them as a plugin:</p>
<pre><code>/plugin install anti-slop --marketplace Davmunrey/anti-slop-index</code></pre>
<p>In any other agent, paste the body of a <code>SKILL.md</code> into the rules file your agent reads, and keep the credit line at the end.</p>
</section>
<section id="scorer">
<h2>Score your work</h2>
<p>The scorer needs Python 3.9 or newer and nothing else. It reads prose, chat replies, code, markup, chart scripts and slide decks, and checks code for the shipping gaps one file can show.</p>
<pre><code>python3 scorer/slop_score.py draft.md
python3 scorer/slop_score.py docs/ --max-score 8</code></pre>
<p>The second form exits with an error when any file scores above 8, so it can gate a CI job. This is its report for the marked paragraph above:</p>
<!-- slop-ignore-start: scorer output quotes the specimen -->
<pre><code>{report_html(result)}</code></pre>
<!-- slop-ignore-end -->
<p>The score is weighted hits per 1,000 words for prose and per 100 lines for everything else. It sees surface patterns only. A low score does not mean the work is good, and it says nothing about who wrote a text.</p>
<p>It also runs as a GitHub Action, a pre-commit hook or a command installed with pip. The <a href="{REPO_URL}/blob/HEAD/scorer/README.md">scorer's page</a> has the setup for each.</p>
<p>Does it work? The <a href="{REPO_URL}/blob/HEAD/evals/README.md">evals</a> give the same model the same prompts with and without each skill. A lower score shows that the model followed the skill, not that readers prefer the result, and no blind comparison by people has been run. <a href="compare/">The comparison page</a> asks people which of two replies they would rather receive, without saying which had the skill. The <a href="{REPO_URL}/blob/HEAD/evals/GALLERY.md">gallery</a> sets twelve pairs of replies side by side.</p>
</section>
</div>

<section class="index" id="index">
<h2>The index</h2>
<p>The verdicts are ours and can be blunt. If one is wrong, <a href="{REPO_URL}/issues/new/choose">open an issue</a>. Bold entries are the ones to read first, and their notes start open. Star counts were last refreshed on {facts["checked"]}.</p>
<form class="tools" id="tools" hidden onsubmit="return false">
<label>Search <input id="q" type="search" autocomplete="off" spellcheck="false"></label>
<label>Area <select id="area"><option value="">All areas</option>{facts["area_options"]}</select></label>
<label>Kind <select id="kind"><option value="">All kinds</option>{facts["kind_options"]}</select></label>
<label>Order <select id="order"><option value="">Read first, then stars</option><option value="stars">Stars</option></select></label>
<button type="button" id="open-all" aria-pressed="false">Open all notes</button>
<output id="count" for="q area kind" aria-live="polite"></output>
</form>
<ul class="areas">
{facts["nav"]}
</ul>
<!-- slop-ignore-start: verdicts name the tells they describe -->
{sections}
<!-- slop-ignore-end -->
</section>

<div class="pair">
<section id="left-out">
<h2>What is left out</h2>
<p>Tools built to get past AI detectors, plagiarism checkers or watermarks are not listed. Writing well and hiding authorship are different goals.</p>
<p>Copies and re-uploads are not listed while the original exists. The reading notes in <a href="{REPO_URL}/tree/HEAD/research">research/</a> name the ones we found and say why each was dropped.</p>
<p>General-purpose linters are not listed either, although they catch a large share of code slop. Before reaching for anything here, turn on the linter and type checker your language already has.</p>
</section>
<section id="license">
<h2>License and credit</h2>
<p>Content (the index, skills, rule sets, prompts and notes) is licensed under <a href="{REPO_URL}/blob/HEAD/LICENSE">CC BY 4.0</a>. Code is licensed under <a href="{REPO_URL}/blob/HEAD/LICENSE-CODE">Apache 2.0</a>. Both require credit. If you copy, republish, translate, bundle or adapt anything here, show this where your readers will see it:</p>
<blockquote><p>{esc(CREDIT)}</p></blockquote>
<p>You owe no credit for text, code or designs you produce while using the skills or the scorer. The repositories in the index belong to their authors and keep their own licenses.</p>
</section>
</div>
</main>
<footer class="small">
<p>This page is generated by <a href="{REPO_URL}/blob/HEAD/scripts/build_site.py"><code>scripts/build_site.py</code></a> from the files in <code>index/</code>, <code>skills/</code> and <code>scorer/rules/</code>. It makes no font, script or tracking requests. To add a repository or dispute a verdict, read <a href="{REPO_URL}/blob/HEAD/CONTRIBUTING.md">CONTRIBUTING.md</a>.</p>
</footer>
</div>
<script>{JS}</script>
</body>
</html>
"""


def stale_files() -> dict:
    """Files in docs/ that differ from what the builder would write, with the wanted bytes."""
    wanted = {DOCS / "index.html": build().encode("utf-8"), DOCS / ".nojekyll": b"",
              DOCS / "compare" / "index.html": compare_page.build(BASE_CSS, MARK, CREDIT).encode("utf-8")}
    for name in COPIED:
        if (ASSETS / name).exists():
            wanted[DOCS / name] = (ASSETS / name).read_bytes()
    return {path: data for path, data in wanted.items()
            if not path.exists() or path.read_bytes() != data}


def main() -> int:
    stale = stale_files()
    if "--check" in sys.argv:
        for path in stale:
            print(f"{path.relative_to(ROOT)} is out of date: run python3 scripts/build_site.py",
                  file=sys.stderr)
        return 1 if stale else 0
    DOCS.mkdir(exist_ok=True)
    for path, data in stale.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"docs/ rebuilt ({len(stale)} file(s) changed)" if stale else "docs/ already up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
