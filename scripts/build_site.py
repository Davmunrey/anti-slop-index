#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Build the homepage, setup page, skill picker, directory, editor and comparison pages in docs/ for GitHub Pages.

    python3 scripts/build_site.py          # rewrite docs/
    python3 scripts/build_site.py --check  # exit 1 if docs/ is out of date

The page is generated from the same files as the README: index/ for the entries,
skills/ for the picker and scorer/rules/ for the editor. The homepage
examples are checked at build time by scorer/business.py and scorer/slop_score.py.
Design decisions are recorded in BRAND.md.
Standard library only.
"""
from __future__ import annotations

import html
import json
import sys
from datetime import datetime, timezone
from email.utils import format_datetime
from urllib.parse import urlsplit
from uuid import NAMESPACE_URL, uuid5
from xml.etree import ElementTree as ET

from common import (REPO_URL, ROOT, RULES_DIR, SKILLS_DIR, entry_identity, entry_name, entry_url,
                    load_config, load_entries)
from project_listing import MIN_PROJECT_STARS, listed_project, web_reference

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scorer"))
import slop_score  # noqa: E402
from verify_markup import parse_xml  # noqa: E402

from site_frame import BASE_CSS, MARK, SITE_URL, asset, footer, intro, start  # noqa: E402
import booking  # noqa: E402
import bench_page  # noqa: E402
import compare_page  # noqa: E402
import review_page  # noqa: E402
import examples  # noqa: E402
import setup_page  # noqa: E402
import skill_picker  # noqa: E402
import trends_page  # noqa: E402

CONSOLE_ROOT = ROOT
DOCS = ROOT / "docs"
ASSETS = ROOT / "assets"
FEED_TITLE = "Anti-Slop Index · New entries"
FEED_LIMIT = 50
COPIED = ["favicon.svg", "social-preview.png"]   # assets the page links to
TIER_ORDER = {"core": 0, "notable": 1, "niche": 2}
LANGUAGES = {"en": "English", "cs": "Czech", "zh": "Chinese", "zh-TW": "Traditional Chinese",
             "ko": "Korean", "ja": "Japanese", "es": "Spanish", "ru": "Russian", "de": "German",
             "fr": "French", "pt": "Portuguese",
             "pt-BR": "Brazilian Portuguese", "it": "Italian", "id": "Indonesian", "tr": "Turkish"}
CREDIT = ("Based on Anti-Slop Index by Davmunrey and contributors "
          f"({REPO_URL}), licensed CC BY 4.0.")

# The loop of the delete mark, drawn after each strike. Same curve as assets/mark.svg.
DELE = ('<svg class="dele" viewBox="0 0 28 38" aria-hidden="true" focusable="false">'
        '<path pathLength="1" d="M0 33C12 33 20 24 20 13C20 3 8 1 7 11C6 20 14 25 24 21"/></svg>')

SEARCH_JS = r"""
// Normalize the index once. Keep the original text for links, bookmarks and exports.
function searchText(text){
  return text.toLowerCase().normalize('NFD').replace(/(\p{Script=Latin})\p{M}+/gu,'$1')
    .replace(/[^\p{L}\p{N}\p{M}+#]+/gu,' ').replace(/\blibraries\b/g,'library').trim();
}
const filler=new Set('a an the and for in with to find show me +'.split(' '));
function keywords(query){
  const words=searchText(query).split(' ').filter(Boolean);
  const terms=words.filter(word=>!filler.has(word));
  // A single short name such as "me" should still be searchable.
  return (terms.length?terms:words).map(word=>
    word.replace(/^(skill|tool|linter|scanner|prompt|framework|kit|icon|system|action|pack)s$/,'$1'));
}
function matches(text,words){
  return words.every(word=>text.includes(word));
}
function recovery(queryHits,filterHits,emptySaved){
  if(queryHits){
    return {keep:'query',title:emptySaved?'No bookmarks yet':'No matches with these filters',
      hint:'Keep your search and look across all entries.',
      label:queryHits===1?'Show 1 match':'Show '+queryHits+' matches'};
  }
  if(emptySaved){
    return {keep:'',title:'No bookmarks yet',hint:'Use the bookmark beside an entry to save it here.',
      label:'Browse all entries'};
  }
  if(filterHits){
    return {keep:'filters',title:'No matches for this search',
      hint:'Try fewer words or check the spelling.',label:'Clear search'};
  }
  return {keep:'',title:'No entries match',hint:'Try one filter at a time.',label:'Browse all entries'};
}
"""

JS = r"""
(function(){
'use strict';
""" + SEARCH_JS + r"""
const byId=id=>document.getElementById(id);
const tools=byId('tools'), q=byId('q'), all=byId('open-all'), saved=byId('saved');
const recent=byId('recent'), latest=recent.dataset.date;
const fields={q,area:byId('area'),kind:byId('kind'),order:byId('order'),
  evidence:byId('evidence'),license:byId('license-filter'),language:byId('language'),tier:byId('tier')};
const items=Array.from(document.querySelectorAll('.entry'));
const groups=Array.from(document.querySelectorAll('.area'));
const key='anti-slop-index:bookmarks:v1';
const link=item=>item.querySelector('.name');
const id=item=>link(item).getAttribute('href');
const known=new Set(items.map(id));
const index=new Map(items.map(item=>{
  const data=item.dataset;
  const english=data.languages==='en'?' English':'';
  return [item,searchText(data.text+' '+data.area+english)];
}));
let bookmarks=new Set(), savedOnly=false, added='', editing=false;
function noStorage(){
  byId('storage-note').textContent='Storage unavailable. Export bookmarks before leaving this page.';
}
function readBookmarks(){
  try{
    const list=JSON.parse(localStorage.getItem(key)||'[]');
    bookmarks=new Set(Array.isArray(list)?list.filter(url=>known.has(url)):[]);
  }catch{noStorage();}
}
function updateButtons(){
  for(const item of items){
    const button=item.querySelector('.save'), on=bookmarks.has(id(item));
    button.setAttribute('aria-pressed',String(on));
    button.title=on?'Remove bookmark':'Save to shortlist';
  }
  byId('saved-count').textContent=bookmarks.size;
  byId('export').hidden=!bookmarks.size;
  saved.setAttribute('aria-pressed',String(savedOnly));
  recent.setAttribute('aria-pressed',String(!!added));
  byId('everything').setAttribute('aria-pressed',String(!savedOnly&&!added));
  recent.title='Added '+(added||latest);
  recent.textContent=added&&added!==latest?added:'Latest ('+recent.dataset.count+')';
}
function toggle(item){
  const url=id(item);
  if(bookmarks.has(url)) bookmarks.delete(url);
  else bookmarks.add(url);
  try{localStorage.setItem(key,JSON.stringify([...bookmarks]));}catch{noStorage();}
  updateButtons();
  byId('message').textContent=(bookmarks.has(url)?'Saved ':'Removed ')+link(item).textContent+'.';
  if(savedOnly){
    const visible=Array.from(document.querySelectorAll('.entry:not([hidden]) .save'));
    const i=visible.indexOf(item.querySelector('.save'));
    filter(false);
    (visible[i+1]||visible[i-1]||saved).focus();
  }
}
function exportNotes(){
  // Keep the entry text from adding inline Markdown links or HTML.
  const md=text=>text.trim().replace(/\s+/g,' ').replace(/[\\`*_{}\[\]<>#|~&]/g,'\\$&')
    .replace(/^([+\-])(?=\s)/,'\\$1').replace(/^(\d+)([.)])(?=\s)/,'$1\\$2');
  const doc=['# Anti-Slop Index shortlist',byId('credit').textContent];
  for(const item of items.filter(item=>bookmarks.has(id(item)))){
    const url=link(item).href.replace(/>/g,'%3E');
    doc.push('## ['+md(link(item).textContent)+'](<'+url+'>)',md(item.querySelector('summary').textContent));
    item.querySelectorAll('p').forEach(p=>doc.push(md(p.textContent)));
  }
  const download=document.createElement('a');
  download.href=URL.createObjectURL(new Blob([doc.join('\n\n')+'\n'],{type:'text/markdown;charset=utf-8'}));
  download.download='anti-slop-shortlist.md';
  document.body.append(download);
  download.click();
  download.remove();
  setTimeout(()=>URL.revokeObjectURL(download.href),30000);
}
function sort(){
  const order=fields.order.value;
  for(const list of document.querySelectorAll('.entries')){
    const sorted=Array.from(list.children).sort((a,b)=>{
      if(order==='name') return link(a).textContent.localeCompare(link(b).textContent,'en');
      return (order==='stars' && b.dataset.stars-a.dataset.stars)||a.dataset.i-b.dataset.i;
    });
    list.append(...sorted);
  }
}
// Fragment filters stay out of server logs and referrers. Bookmarks never go in the link.
function fragment(target='index'){
  const params=new URLSearchParams();
  for(const [name,input] of Object.entries(fields)){
    if(input.value) params.set(name,input.value);
  }
  if(added) params.set('added',added);
  const suffix=params.toString();
  return '#'+target+(suffix?'?'+suffix:'');
}
function filter(resetNotes=true){
  const words=keywords(q.value);
  const exact=['kind','area','evidence','license','tier'].filter(k=>fields[k].value);
  const lang=fields.language.value;
  const openAll=all.getAttribute('aria-pressed')==='true';
  let shown=0, queryHits=0, filterHits=0;
  for(const item of items){
    const data=item.dataset;
    const inFilters=(!savedOnly||bookmarks.has(id(item)))&&(!added||data.added===added)&&
      (!lang||data.languages.split(' ').includes(lang))&&
      exact.every(k=>data[k]===fields[k].value);
    const inQuery=matches(index.get(item),words);
    if(inQuery&&words.length) queryHits++;
    if(inFilters) filterHits++;
    const ok=inFilters&&inQuery;
    item.hidden=!ok;
    if(ok) shown++;
    if(resetNotes) item.querySelector('details').open=openAll||data.tier==='core'||(ok&&words.length>0);
  }
  for(const group of groups){
    const n=group.querySelectorAll('.entry:not([hidden])').length;
    const nav=byId('nav-'+group.id);
    nav.hidden=group.hidden=n===0;
    nav.querySelector('span').textContent=group.querySelector('.n').textContent=n;
    nav.querySelector('a').href=fragment(group.id);
    group.querySelector('.back').href=fragment();
  }
  byId('count').textContent=(shown===items.length?'':shown+' of ')+items.length+' entries';
  byId('empty').hidden=shown>0;
  byId('results').hidden=shown===0;
  byId('reset').hidden=!savedOnly&&!added&&!Object.values(fields).some(field=>field.value);
  if(!shown){
    const option=recovery(queryHits,filterHits,savedOnly&&!bookmarks.size);
    byId('empty-title').textContent=option.title;
    byId('empty-hint').textContent=option.hint;
    byId('recover').textContent=option.label;
    byId('recover').dataset.keep=option.keep;
  }
  const extra=byId('more').querySelectorAll('select');
  const active=Array.from(extra).filter(el=>el.value).length;
  byId('active').textContent=active?' ('+active+' active)':'';
  byId('share-link').hidden=true;
}
function change(typing=false){
  byId('message').textContent='';
  const action=typing&&editing?'replaceState':'pushState';
  // Restricted contexts can still filter a local copy with history disabled.
  try{history[action]({savedOnly},'',fragment());}catch{}
  editing=typing;
  filter();
}
function restore(){
  editing=false;
  const [target,query]=location.hash.slice(1).split('?');
  if(target&&target!=='index'&&!target.startsWith('area-')){
    if(target==='license'||target==='left-out') byId(target).open=true;
    updateButtons();
    return;
  }
  const params=new URLSearchParams(query);
  for(const [name,input] of Object.entries(fields)){
    input.value=(params.get(name)||'').slice(0,256);
    if(input.selectedIndex===-1) input.selectedIndex=0;
  }
  savedOnly=Boolean(history.state&&history.state.savedOnly);
  added=!savedOnly&&items.some(item=>item.dataset.added===params.get('added'))?params.get('added'):'';
  byId('message').textContent='';
  updateButtons();
  sort();
  filter();
  if(byId('active').textContent) byId('more').open=true;
  const dest=byId(target);
  if(query&&dest&&!dest.hidden) dest.scrollIntoView();
}
async function share(){
  const url=new URL(document.querySelector('link[rel="canonical"]').href);
  url.hash=fragment();
  try{
    await navigator.clipboard.writeText(url.href);
    byId('message').textContent='Search link copied.';
  }catch{
    byId('share-link').hidden=false;
    const input=byId('share-link').querySelector('input');
    input.value=url.href;
    input.focus();
    input.select();
  }
}
readBookmarks();
for(const item of items){
  const button=document.createElement('button');
  button.type='button';
  button.className='save';
  button.setAttribute('aria-label','Bookmark '+link(item).textContent);
  button.innerHTML='<svg viewBox="0 0 18 22" aria-hidden="true"><path d="M2 2H16V20L9 15L2 20Z"/></svg>';
  button.addEventListener('click',()=>toggle(item));
  item.querySelector('.head').append(button);
}
// Jump without dropping the private Saved view. Modified clicks still open clean links.
for(const anchor of document.querySelectorAll('.areas a,.back')){
  anchor.hidden=false;
  anchor.addEventListener('click',event=>{
    if(event.ctrlKey||event.metaKey||event.altKey||event.shiftKey||event.button!==0) return;
    const dest=byId(anchor.hash.slice(1).split('?')[0]);
    try{history.pushState({savedOnly},'',anchor.hash);}catch{return;}
    event.preventDefault();
    (dest.id==='index'?q:dest).focus({preventScroll:true});
    dest.scrollIntoView();
  });
}
tools.addEventListener('submit',event=>event.preventDefault());
tools.addEventListener('change',event=>{
  if(event.target.tagName!=='SELECT') return;
  if(event.target===fields.order) sort();
  change();
});
q.addEventListener('input',()=>change(true));
q.addEventListener('blur',()=>{editing=false;});
document.addEventListener('keydown',event=>{
  if(event.altKey&&event.code==='Slash'&&!event.ctrlKey&&!event.metaKey){
    event.preventDefault();
    q.focus();
    q.select();
  }
});
all.addEventListener('click',()=>{
  const on=all.getAttribute('aria-pressed')!=='true';
  all.setAttribute('aria-pressed',String(on));
  all.textContent=on?'Restore Default Notes':'Open All Notes';
  filter();
});
function selectCollection(bookmarked, date){
  savedOnly=bookmarked;
  added=date;
  updateButtons();
  change();
}
saved.addEventListener('click',()=>selectCollection(!savedOnly,''));
recent.addEventListener('click',()=>selectCollection(false,added?'':latest));
byId('everything').addEventListener('click',()=>selectCollection(false,''));
byId('export').addEventListener('click',exportNotes);
byId('share').addEventListener('click',share);
function clearFilters(keep){
  if(keep!=='query') q.value='';
  if(keep!=='filters'){
    for(const input of tools.querySelectorAll('select')) if(input!==fields.order) input.value='';
    savedOnly=false;
    added='';
    updateButtons();
  }
  if(keep==='reset'){
    fields.order.value='';
    sort();
  }
  change();
  q.focus();
}
byId('reset').addEventListener('click',()=>clearFilters('reset'));
byId('recover').addEventListener('click',event=>clearFilters(event.currentTarget.dataset.keep));
window.addEventListener('storage',event=>{
  if(event.key===key||event.key===null){readBookmarks();updateButtons();filter(false);}
});
window.addEventListener('popstate',restore);
if ('IntersectionObserver' in window) {
  const active=new Map();
  const observer=new IntersectionObserver(changes=>{
    for(const entry of changes) active.set(entry.target,entry.isIntersecting);
    const current=groups.find(group=>active.get(group));
    for(const group of groups){
      const anchor=byId('nav-'+group.id).querySelector('a');
      if(group===current) anchor.setAttribute('aria-current','location');
      else anchor.removeAttribute('aria-current');
    }
  },{rootMargin:'-10% 0px -30% 0px'});
  for(const group of groups) observer.observe(group);
}
tools.hidden=false;
restore();
})();
"""


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def stars_text(entry: dict) -> str:
    stars = (entry.get("stats") or {}).get("stars")
    if stars is None:
        return ""
    return f"{stars / 1000:.1f}k" if stars >= 1000 else str(stars)


def source_url(entry: dict) -> str:
    url = entry_url(entry)
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"Expected a web link for {entry_name(entry)}")
    return url


def feed(entries) -> bytes:
    """RSS 2.0 in catalog addition order. Changes to rankings must not resurface old items."""
    rss = ET.Element("rss", {"version": "2.0", "xmlns:atom": "http://www.w3.org/2005/Atom"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = FEED_TITLE
    ET.SubElement(channel, "link").text = SITE_URL + "directory/"
    ET.SubElement(channel, "description").text = "New tools, skills and guides in the Anti-Slop Index."
    ET.SubElement(channel, "language").text = "en"
    ET.SubElement(channel, "copyright").text = CREDIT
    ET.SubElement(channel, "atom:link", href=SITE_URL + "feed.xml", rel="self", type="application/rss+xml")

    def published(entry):
        # The catalog records a day, so use midnight UTC in every build environment.
        return datetime.fromisoformat(entry["added"]).replace(tzinfo=timezone.utc)

    projects = (e for e in entries if listed_project(e))
    recent = sorted(projects, key=lambda e: (-published(e).toordinal(), entry_identity(e)))[:FEED_LIMIT]
    if recent:
        ET.SubElement(channel, "pubDate").text = format_datetime(published(recent[0]), usegmt=True)
    for entry in recent:
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = entry_name(entry)
        ET.SubElement(item, "link").text = source_url(entry)
        # RSS readers render descriptions as HTML after the XML parser decodes the text.
        ET.SubElement(item, "description").text = html.escape(entry["summary"], quote=False)
        ET.SubElement(item, "category").text = entry["domain"]
        ET.SubElement(item, "pubDate").text = format_datetime(published(entry), usegmt=True)
        guid = uuid5(NAMESPACE_URL, SITE_URL + entry_identity(entry)).urn
        ET.SubElement(item, "guid", isPermaLink="false").text = guid
    ET.indent(rss)
    output = ET.tostring(rss, encoding="utf-8", xml_declaration=True) + b"\n"
    try:
        parse_xml(output.decode("utf-8"))  # Reject controls that XML 1.0 cannot represent.
    except ValueError as exc:
        raise ET.ParseError(str(exc)) from exc
    return output


def entry_item(entry: dict, order: int, area_title: str) -> str:
    url = source_url(entry)
    stats = entry.get("stats") or {}
    languages = entry.get("languages", ["en"])
    meta = [entry["kind"]]
    if entry["evidence"] != "none":
        meta.append(entry["evidence"])
    meta.append("no license" if entry["license"] == "none" else entry["license"])
    if languages != ["en"]:
        meta.append("for " + ", ".join(LANGUAGES.get(code, code) for code in languages))
    if stats.get("archived"):
        meta.append("archived")
    name = entry_name(entry)
    mine = entry.get("make_it_yours", "")
    text = " ".join([name, entry["summary"], entry["verdict"], mine, entry["license"], area_title] + meta).lower()
    stars = stars_text(entry)
    count = (f'<span class="dots"></span><span class="stars" title="{stats["stars"]:,} stars on GitHub">'
             f'{stars}</span>') if stars else ""
    tier = esc(entry["tier"])
    return (f'<li class="entry {tier}" data-kind="{esc(entry["kind"])}" data-area="{esc(entry["domain"])}" '
            f'data-added="{esc(entry["added"])}" data-tier="{tier}" data-languages="{esc(" ".join(languages))}" '
            f'data-license="{esc(entry["license"])}" data-evidence="{esc(entry["evidence"])}" '
            f'data-stars="{stats.get("stars") or 0}" data-i="{order}" data-text="{esc(text)}">'
            f'<div class="head"><a class="name" href="{esc(url)}">{esc(name)}</a>{count}</div>'
            f'<details{" open" if entry["tier"] == "core" else ""}><summary>{esc(", ".join(meta))}</summary>'
            f'<p>{esc(entry["summary"])}</p><p class="verdict">{esc(entry["verdict"])}</p>'
            + (f'<p class="mine"><b>To make it yours:</b> {esc(mine)}</p>' if mine else "")
            + '</details></li>')


def options(values, names: dict) -> str:
    """Use the exact metadata as the filter value, even when its label is shorter."""
    return "".join(f'<option value="{esc(value)}">{esc(names.get(value, value))}</option>'
                   for value in values)


def index_html() -> tuple[str, dict]:
    config = load_config()
    catalog = load_entries()
    entries = [entry for _, entry in catalog if listed_project(entry)]
    references = [f'<a href="{esc(source_url(e))}">{esc(entry_name(e))}</a> ({esc(e["license"])})'
                  for _, e in catalog if web_reference(e)]
    used = [d for d in config["domains"] if any(e["domain"] == d["id"] for e in entries)]
    sections, nav = [], []
    for domain in used:
        mine = sorted((e for e in entries if e["domain"] == domain["id"]),
                      key=lambda e: ("en" not in e.get("languages", ["en"]), TIER_ORDER[e["tier"]],
                                     -((e.get("stats") or {}).get("stars") or 0), entry_name(e).lower()))
        links = []
        if (SKILLS_DIR / f"anti-slop-{domain['id']}" / "SKILL.md").exists():
            links.append(f'<a href="../skills/#skill-{domain["id"]}">Read the skill</a>')
        if (RULES_DIR / f"{domain['id']}.json").exists():
            links.append(f'<a href="{REPO_URL}/blob/HEAD/scorer/rules/{domain["id"]}.json">View rules</a>')
        ours = f'<p class="related">{"".join(links)}</p>' if links else ""
        items = "\n".join(entry_item(e, i, domain["title"]) for i, e in enumerate(mine))
        sections.append(
            f'<section class="area" tabindex="-1" id="area-{esc(domain["id"])}">\n'
            f'<h2 class="serif">{esc(domain["title"])}<span class="n">{len(mine)}</span>'
            f'<a class="back" href="#index" hidden>Filters</a></h2>\n'
            f'<p class="blurb">{esc(domain["blurb"])}</p>{ours}\n'
            f'<ol class="entries">\n{items}\n</ol>\n</section>')
        nav.append(f'<li id="nav-area-{esc(domain["id"])}"><a href="#area-{esc(domain["id"])}">{esc(domain["title"])}</a>'
                   f'<span>{len(mine)}</span></li>')
    kinds = sorted({e["kind"] for e in entries})
    languages = {code for entry in entries for code in entry.get("languages", ["en"])}
    licenses = sorted({entry["license"] for entry in entries}, key=lambda v: (v.casefold(), v))
    latest = max((e["added"] for e in entries), default="")
    facts = {
        "latest": latest, "latest_count": sum(e["added"] == latest for e in entries),
        "entries": len(entries), "areas": len(used),
        "references": '<p class="small directory-note">Web references · ' + " · ".join(references) + "</p>"
                      if references else "",
        "checked": max(((e.get("stats") or {}).get("checked", "") for e in entries), default=""),
        "area_options": "".join(f'<option value="{esc(d["id"])}">{esc(d["title"])}</option>' for d in used),
        "kind_options": options(kinds, {}),
        "language_options": options(sorted(languages, key=lambda k: (LANGUAGES.get(k, k), k)), LANGUAGES),
        "license_options": options(licenses, {"none": "No license"}),
        "evidence_options": options(config["evidence"], {"none": "None found"}),
        "tier_options": options(config["tiers"], {"core": "Read first", "notable": "Notable", "niche": "Niche"}),
        "nav": "\n".join(nav),
    }
    return "\n".join(sections), facts


def build() -> str:
    count = len(list(SKILLS_DIR.glob("*/SKILL.md")))
    page = start("Anti-Slop Index · Review AI-generated code",
                 "Free, open-source review for AI-generated code. Check pull requests against your own examples, "
                 "trace imports and generate tests with no API key. See what it catches and what it misses.",
                 css=asset("playground.css") + asset("landing.css"))
    review = f"{REPO_URL}/tree/main/examples/pr-review"
    guide = f"{REPO_URL}/blob/main/examples/pr-review"
    scanner = "be58d2d6fdbcf390052eba702005bf8dc0f9ecc0"
    reviewed = f"{REPO_URL}/blob/95fa77c18ed6c816b8f74a28c691b2c2f5eeeabc"
    workflow = f"{REPO_URL}/blob/30e5c16ef5ec2db79f38bb4f72e60a9bcbbb072b/.github/workflows/review.yml"
    results = f"{REPO_URL}/tree/main/evals/results/2026-12-13-projects"
    arrow = ('<svg aria-hidden="true" width="17" height="17" viewBox="0 0 16 16" fill="none" '
             'stroke="currentColor" stroke-width="1.6"><path d="M4 12 12 4M4 4h8v8"/></svg>')
    guides = (
        (f"{guide}/python-invoices.md", "Follow a shipping change",
         "Find the €3.99 overcharge in a Python invoice that nobody edited."),
        (f"{guide}/repository-graph.md", "Map dependencies across repositories",
         "Link two local checkouts and trace imports back to a tax rule."),
        (f"{guide}/generate-tests.md", "Generate unit tests",
         "Turn your examples into Python or Node tests for the actual function."),
        (f"{review}/repair/", "Review a suggested fix",
         "Preview a patch that lets a free account export its 100th contact."),
        (f"{guide}/integer-guards.md", "Check integer ranges",
         "Find a condition that accepts every row count, even zero."),
    )
    links = "".join(f'<li><a href="{url}">{label}{arrow}</a><p>{note}</p></li>' for url, label, note in guides)
    # The headline score comes from the same files as the reviewer scores page, never from typed numbers.
    sets = bench_page.rows()
    top = bench_page.headline(sets)["report"]
    new = bench_page.introduced(sets)["report"]
    low, high = (round(n * 100) for n in top["recall_ci"])
    new_low, new_high = (round(n * 100) for n in new["recall_ci"])
    proof = (f'On a frozen holdout of {top["defects"]} real bug fixes it never saw, the free model review named '
             f'the right cause for {top["detected"]} ({round(top["recall"] * 100)}%, interval {low}% to {high}%) '
             f'on a free GitHub runner. {round(top["precision"] * 100)}% of its findings were correct. '
             f'On {new["defects"]} commits that brought a bug in, a task that looks harder, it named the right cause for '
             f'{new["detected"]} ({round(new["recall"] * 100)}%, interval {new_low}% to {new_high}%), and '
             f'{round(new["precision"] * 100)}% of its findings were correct. '
             'Every output, label and miss is public.')
    return page + f"""
<header class="pitch">
<div>
<h1>Would you merge <span class="inked">this?<svg aria-hidden="true" viewBox="0 0 230 46" fill="none" preserveAspectRatio="none">
<path pathLength="1" d="M5 38 Q85 28 174 31 C204 32 218 22 215 10 C212 -1 197 1 199 13 C201 24 215 23 226 18"/>
</svg></span></h1>
<p>Free, open-source review for AI-generated code. An open-weight model reviews each pull request on your GitHub runner, and you can check a change against your own examples. No API key required.</p>
</div>
<div class="paths">
<button id="try-review" type="button" class="primary action" hidden>
<svg aria-hidden="true" width="15" height="16" viewBox="0 0 15 16" fill="currentColor"><path d="M2 1v14l12-7Z"/></svg>
30-second demo</button>
<a class="text-action" href="setup/">Set up PR reviews {arrow}</a>
</div>
</header>
<noscript><p>JavaScript powers the booking demo. Try <a href="#shipping-title">the shipping example</a> or <a href="{REPO_URL}/tree/main/examples/booking/">run the booking check locally</a>.</p></noscript>
{asset("playground.html")}
<section class="save" aria-labelledby="save-title">
<div aria-live="polite" aria-atomic="true">
<h2 id="save-title"><span class="before-fix" id="proposal-risk"></span><span class="after-fix">All four checks pass.</span></h2>
<p><span class="before-fix">Choose <strong>Apply fix</strong> to block reservations for both sold and held seats.</span><span class="after-fix">Only free seats can be booked. <a href="setup/">Set up PR reviews {arrow}</a></span></p>
</div>
<a class="action star" href="{REPO_URL}">
<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="m12 2 3.1 6.6 7.1.9-5.2 5.1 1.3 7.1-6.3-3.4-6.3 3.4L7 14.6 1.8 9.5l7.1-.9Z"/></svg>
Star on GitHub</a>
</section>
<section class="scores" aria-labelledby="scores-title">
<h2 id="scores-title">Measured on bugs it never saw</h2>
<p>{esc(proof)}</p>
<div class="paths">
<a class="action" href="bench/">See reviewer scores {arrow}</a>
<a class="text-action" href="setup/">Add the free review</a>
</div>
</section>
<div class="opening">
<section class="intro" id="your-repo" aria-labelledby="review-title">
<h2 id="review-title">Review your latest commit</h2>
<p>See which files import the code you changed. If your commit restores an earlier file, look for a test that changed with it.</p>
<div class="local-review">
<div class="review-bar"><strong>Run at the repo root</strong>
<button class="text-action" id="copy-compare" type="button" aria-label="Copy comparison command" hidden>Copy command
<svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
<rect x="8" y="8" width="13" height="13" rx="2.5"/><path d="M15 5V3H3V15H5"/></svg></button></div>
<pre><code id="compare-command">npx --ignore-scripts github:Davmunrey/anti-slop-index#{scanner} code compare --base HEAD~1 --head HEAD --impact --history</code></pre>
<output id="compare-state" aria-live="polite"></output>
</div>
<p class="requirements">Use Node 18+, Python 3.9+ and a trusted clone with both commits. Git must support <code>--no-lazy-fetch</code>. Put Ruff (Python) and Oxlint (JS/TS) on your <code>PATH</code> outside the repo as needed.</p>
<div class="paths">
<a class="action" href="{guide}/first-review.md">Set up GitHub Actions {arrow}</a>
<a class="text-action" href="{workflow}">View review.yml</a>
</div>
<div class="review-proof">
<a class="text-action" href="{REPO_URL}/pull/213#issuecomment-7677581753">Read the bot’s review on PR #213 {arrow}</a>
<p>The bot traced <a href="{reviewed}/examples/pr-review/checkout/cart.ts#L3"><code>cart.ts:3</code></a> → <code>shipping.ts</code>. All three shipping examples matched.</p>
<p>It scanned 512 of 529 unchanged files, skipped 17 and left 6 import references unresolved.</p>
</div>
</section>
<div class="shipping-guide">
{examples.checkout()}
<p class="report-note">Give Anti-Slop an input and the result you expect. Compare two proposals against the same examples and inspect the line that changed the answer.</p>
<nav class="report-links" aria-label="Review tools">
<a href="{review}/#compare-by-pr-number-in-github-actions">Compare two PRs</a>
<a href="reports/">Open a PR report</a>
<a href="reports/#screenshots">Compare screenshots</a>
</nav>
</div>
</div>
<section class="guides" aria-labelledby="guides-title">
<div>
<h2 id="guides-title">Replay the booking bug</h2>
<p>Download the open-source project and unpack it. From the project root, replay the booking case with Node 18+ and Python 3.9+.</p>
<div class="local-tools">
<a class="text-action" href="{REPO_URL}/archive/refs/heads/main.zip">Download ZIP <span aria-hidden="true">↓</span></a>
<button class="text-action" id="copy-replay" type="button" hidden>Copy command
<svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
<rect x="8" y="8" width="13" height="13" rx="2.5"/><path d="M15 5V3H3V15H5"/></svg></button>
</div>
<pre class="replay"><code>node bin/anti-slop.cjs code cases <span>--replay</span> examples/booking/pair.json</code></pre>
<output id="replay-state" aria-live="polite"></output>
<p class="expected">Look for <code>LOGIC001</code> on line 4 of the original. The corrected example passes.</p>
</div>
<div>
<h3>More worked examples</h3>
<ul>{links}</ul>
</div>
</section>
<section class="standing" aria-labelledby="standing-title">
<div>
<h2 id="standing-title">Where the reviewer stands</h2>
<p>We publish the misses. The booking bug is caught because an example says what a held seat must return. Without examples like that, the scanner finds few defects in real projects today.</p>
<a class="text-action" href="{results}#repeat-the-comparison">Repeat the comparison {arrow}</a>
</div>
<div>
<ul>
<li><a href="{results}">48 historical fixes</a> from Angular, ESLint, Node.js, VS Code, Vite and Vue: a matching suggestion on 2 and no blocking finding. It missed 46.</li>
<li><a href="{results}#dayjs-after-tuning">11 Day.js fixes</a>: a matching suggestion on 1, from a rule written after reading that case.</li>
<li><a href="{results}#can-the-tool-retrieve-a-test-for-a-reversal">48 restored files</a>: it found the test that guarded the fix in 46 and flagged none of 48 controls.</li>
</ul>
<p class="report-note"><a href="{REPO_URL}#where-we-stand">Published results</a> for commercial reviewers are higher, and each comes from its own data, so they cannot be compared with ours. To compare the reviewer you use now, <a href="{guide}/models.md#score-a-reviewer-on-known-defects"><code>slop-code bench</code></a> scores its JSON or SARIF output on the same known defects.</p>
</div>
</section>
<nav class="more" aria-label="Project resources">
<a href="{REPO_URL}/tree/main/evals/results/2026-12-13-mixed-review/">Nine-language example</a>
<a href="console/">Team console</a><a href="{REPO_URL}/tree/main/examples/console/">Self-host</a>
<a href="{guide}/models.md">Use your own model</a><a href="{REPO_URL}/tree/main/examples/maintenance/#replay-a-business-rule">Contribute a case</a><a href="trends/">Repo trends</a>
</nav>
<section class="editing" aria-labelledby="edit-title">
<h2 id="edit-title">Try an edit</h2>
<p>Check a draft or give your agent a <a href="{REPO_URL}/tree/main/examples/project-guides">website brief</a> and <a href="skills/">{count} editing skills</a>.</p>
<div class="install">
<a class="secondary" href="review/#blank"><span id="start">Check a Draft</span></a>
<button type="button" class="command" aria-label="Copy install command" disabled>
<code>npx skills add Davmunrey/anti-slop-index</code>
<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
<rect x="8" y="8" width="13" height="13" rx="2.5"/><path d="M15 5V3H3V15H5"/></svg>
</button>
</div>
<output id="install-state" aria-live="polite"></output>
</section>
{examples.build(slop_score, DELE)}
<dialog id="preview" aria-label="Draft editor">
<div class="closebar"><span>Anti-Slop Index</span><button type="button">Close Editor ×</button></div>
<iframe title="Check a draft" allow="clipboard-write"></iframe>
</dialog>
{footer()}
<script type="application/json" id="booking-data">{json.dumps(booking.payload(), separators=(",", ":"))}</script>
<script>{asset("playground.js")}
{asset("landing.js")}</script>
</body></html>
"""


def skills():
    page = start("Skills · Anti-Slop Index", "Read, copy or download the editing skills.", "skills", skill_picker.CSS)
    return page + f"""{intro("Choose a", "skill.", "Read the instructions, copy them into a chat, or download the file for your project.")}
<section id="skills">
{skill_picker.build()}
</section>
{footer()}
</body></html>
"""


def directory():
    sections, facts = index_html()
    page = start("Directory · Anti-Slop Index", "Search reviewed tools, bookmark your picks and "
                 "export a reading list.", "directory", asset("directory.css"))
    alternate = f'<link rel="alternate" type="application/rss+xml" title="{esc(FEED_TITLE)}" href="../feed.xml">'
    page = page.replace("</head>", alternate + "\n</head>", 1)
    lead = intro("Explore the", "index.", f'Search {facts["entries"]} entries across {facts["areas"]} areas. '
                 f'Each repository had at least {MIN_PROJECT_STARS} GitHub stars at its last check.')
    follow = '<a class="text-action" href="../feed.xml">Follow new entries via RSS</a> · <a class="text-action" href="../trends/">Repository trends</a>'
    return page + lead.replace("</header>", follow + "</header>") + f"""
<section class="index paper" id="index" aria-label="Repository directory">
<form class="tools" id="tools" hidden autocomplete="off" role="search" aria-label="Index">
<div class="toolbar">
<div role="group" aria-label="Collection" class="segmented">
<button type="button" id="everything" aria-pressed="true">All</button>
<button type="button" id="recent" data-date="{facts["latest"]}" data-count="{facts["latest_count"]}"
title="Added {facts["latest"]}" aria-pressed="false">Latest ({facts["latest_count"]})</button>
<button type="button" id="saved" aria-pressed="false">Saved (<span id="saved-count">0</span>)</button>
</div>
<div class="commands">
<button class="secondary" type="button" id="export" hidden>Export Saved</button>
<button class="action" type="button" id="share">Copy Search Link</button>
</div>
</div>
<label id="share-link" hidden>Copy this search link <input class="field" readonly></label>
<div class="fields">
<label class="search">Search
<input class="field" id="q" type="search" maxlength="256" spellcheck="false" aria-keyshortcuts="Alt+/" placeholder="Try UI libraries with tests"></label>
<label>Area <select class="field" id="area"><option value="">All areas</option>{facts["area_options"]}</select></label>
<label>Kind <select class="field" id="kind"><option value="">All kinds</option>{facts["kind_options"]}</select></label>
<label>Sort by <select class="field" id="order"><option value="">Recommended</option><option value="stars">Stars</option><option value="name">Name</option></select></label>
</div>
<details id="more"><summary class="text-action">More filters<span id="active"></span></summary>
<div class="fields">
<label>Evidence <select class="field" id="evidence"><option value="">Any level</option>{facts["evidence_options"]}</select></label>
<label>License <select class="field" id="license-filter"><option value="">All licenses</option>{facts["license_options"]}</select></label>
<label>Language <select class="field" id="language"><option value="">All languages</option>{facts["language_options"]}</select></label>
<label>Reading order <select class="field" id="tier"><option value="">All entries</option>{facts["tier_options"]}</select></label>
</div>
<p class="small">Evidence shows the strongest check we found. An eval compares output with and without the tool. A benchmark provides a published test set.</p>
</details>
<div class="actions">
<button type="button" class="text-action" id="reset">Reset Filters</button>
<button type="button" class="text-action" id="open-all" aria-pressed="false">Open All Notes</button>
<output id="count" for="q area kind evidence license-filter language tier saved recent" aria-live="polite"></output>
</div>
<p class="small"><span id="storage-note">Bookmarks stay in this browser.</span> Search links exclude bookmarks. <kbd>Alt</kbd> + <kbd>/</kbd> focuses search. <span id="message" role="status"></span></p>
<div id="empty" class="empty" aria-live="polite" hidden>
<h2 id="empty-title"></h2>
<p id="empty-hint" class="small"></p>
<button type="button" class="secondary" id="recover" aria-describedby="empty-title empty-hint"></button>
</div>
</form>
<div class="catalogue" id="results">
<ul class="areas">
{facts["nav"]}
</ul>
<!-- slop-ignore-start: verdicts name the tells they describe -->
<div class="catalogue-body">{sections}</div>
<!-- slop-ignore-end -->
</div>
<p class="small directory-note">Bold names mark our first picks. Latest star count check on {facts["checked"]}.
<a href="{REPO_URL}/issues/new/choose">Suggest a correction</a></p>
{facts["references"]}
</section>

<div class="pair">
<details id="left-out">
<summary>What we leave out</summary>
<p>Tools built to get past AI detectors, plagiarism checkers or watermarks are not listed. Writing well and hiding authorship are different goals.</p>
<p>Copies and re-uploads are not listed while the original exists. The reading notes in <a href="{REPO_URL}/tree/HEAD/research">research/</a> name the ones we found and say why each was dropped.</p>
<p>General-purpose linters are not listed either, although they catch a large share of code slop. Before reaching for anything here, turn on the linter and type checker your language already has.</p>
</details>
<details id="license">
<summary>License and credit</summary>
<p>Content (the index, skills, rule sets, prompts and notes) is licensed under <a href="{REPO_URL}/blob/HEAD/LICENSE">CC BY 4.0</a>. Code is licensed under <a href="{REPO_URL}/blob/HEAD/LICENSE-CODE">Apache 2.0</a>. Both require credit. If you copy, republish, translate, bundle or adapt anything here, show this where your readers will see it:</p>
<blockquote><p id="credit">{esc(CREDIT)}</p></blockquote>
<p>You owe no credit for text, code or designs you produce while using the skills or the scorer. The repositories in the index belong to their authors and keep their own licenses.</p>
</details>
</div>
{footer()}
<script>{JS}</script>
</body>
</html>
"""


def console_demo():
    """Package the console UI and a verified local pair as a standalone, offline demo."""
    from scorer import case_replay, console_reports

    folder = CONSOLE_ROOT / "scorer" / "console"
    pair = json.loads((CONSOLE_ROOT / "examples/console/shipping.json").read_text(encoding="utf-8"))
    data = json.dumps(console_reports.summarize(pair)).replace("<", "\\u003c")
    # Only this public fixture goes into the demo. Pin its ID for reproducible builds.
    fee, check = case_replay.replay(CONSOLE_ROOT / "examples/maintenance/fee.json")
    example = case_replay.public_summary(check)
    example["replay_id"] = "51e2d9a516e74dfeac64b0cfb092eb01"
    preview = json.dumps(dict(pair=fee, report=console_reports.summarize(example))).replace("<", "\\u003c")
    page = (folder / "index.html").read_text(encoding="utf-8")
    page = page.replace('<link rel="icon" href="mark.svg">', '<link rel="icon" href="data:,">')
    page = page.replace('<img src="mark.svg" alt="" width="34" height="34">', MARK)
    css = (folder / "console.css").read_text(encoding="utf-8")
    page = page.replace('<link rel="stylesheet" href="console.css">', '<style>' + css + '</style>')
    page = page.replace('<script defer src="console.js"></script>',
                        '''<meta http-equiv="Content-Security-Policy" content="connect-src 'none'; form-action 'none'">''')
    before, after = page.split("<!-- private login -->")
    banner = f'''<div class="demo"><strong>Interactive demo</strong> · Sample history. Changes reset on reload.
<a href="{REPO_URL}/tree/main/examples/console/">Host your own console</a></div>'''
    page = before + banner + after.split("<!-- end login -->")[1]
    js = (folder / "console.js").read_text(encoding="utf-8")
    return page.replace('</body>', f'<script type="application/json" id="sample">{data}</script>\n'
                        f'<script type="application/json" id="shipping-replay">{preview}</script>\n'
                        f'<script>{js}</script>\n</body>')


def stale_files() -> dict:
    """Files in docs/ that differ from what the builder would write, with the wanted bytes."""
    wanted = {DOCS / "index.html": build().encode("utf-8"), DOCS / ".nojekyll": b"",
              DOCS / "feed.xml": feed(entry for _, entry in load_entries()),
              DOCS / "trends" / "index.html": trends_page.build().encode("utf-8"),
              DOCS / "console" / "index.html": console_demo().encode("utf-8"),
              DOCS / "directory" / "index.html": directory().encode("utf-8"),
              DOCS / "skills" / "index.html": skills().encode("utf-8"),
              DOCS / "review" / "index.html": review_page.build(BASE_CSS, MARK, CREDIT).encode("utf-8"),
              DOCS / "compare" / "index.html": compare_page.build(BASE_CSS, MARK, CREDIT).encode("utf-8"),
              DOCS / "bench" / "index.html": bench_page.build(BASE_CSS, MARK, CREDIT).encode("utf-8"),
              DOCS / "setup" / "index.html": setup_page.build(BASE_CSS, MARK, CREDIT).encode("utf-8")}
    for name in ("index.html", "app.css", "app.js"):
        wanted[DOCS / "reports" / name] = (CONSOLE_ROOT / "examples/amplify/app" / name).read_bytes()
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
