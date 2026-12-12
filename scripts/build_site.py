#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Build the directory, draft review and blind comparison pages in docs/ for GitHub Pages.

    python3 scripts/build_site.py          # rewrite docs/
    python3 scripts/build_site.py --check  # exit 1 if docs/ is out of date

The page is generated from the same files as the README: index/ for the entries,
skills/ for the picker and scorer/rules/ for the rule counts. The homepage
examples are scored at build time by scorer/slop_score.py. Design decisions are recorded in BRAND.md.
Standard library only.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from common import (REPO_URL, ROOT, RULES_DIR, SKILLS_DIR, entry_name, entry_url, load_config,
                    load_entries)

sys.path.insert(0, str(ROOT / "scorer"))
import slop_score  # noqa: E402

import compare_page  # noqa: E402
import review_page  # noqa: E402
import examples  # noqa: E402
import skill_picker  # noqa: E402

DOCS = ROOT / "docs"
ASSETS = ROOT / "assets"
SITE_URL = "https://davmunrey.github.io/anti-slop-index/"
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
.wrap{max-width:85rem}
.mast{padding:1.3rem 0}
.mast nav a{color:var(--ink);font-weight:500;text-decoration:none}
.mast nav a:hover,.mast nav a:focus-visible{color:var(--blue);text-decoration:underline}
.mast nav{gap:.65rem 1.65rem;align-items:center}
.mast nav a:last-child{border-left:1px solid var(--rule);padding-left:1.6rem}
.top{display:grid;gap:2.4rem clamp(2.2rem,6vw,6rem);padding:clamp(2rem,5vw,5rem) 0 1rem;align-items:center}
.lead{font-size:clamp(3.05rem,6.35vw,5.7rem);line-height:1.035;font-weight:690;
letter-spacing:-.061em;margin:0 0 1.5rem}
.lead span{white-space:nowrap}
.lead .cut{background-size:100% .066em}
.lead .dele{width:.68em;height:.94em;margin-right:-.37em}
.lead .dele path{stroke-width:2.8}
.top .sub{max-width:32em;font-size:clamp(1.05rem,1.35vw,1.24rem);line-height:1.54}
.start{display:flex;align-items:center;gap:1rem 1.6rem;margin:1.75rem 0 .85rem;flex-wrap:wrap;font-weight:600}
.start .cta{display:inline-flex;align-items:center;gap:1.2rem;text-decoration:none;padding:.76rem 1.2rem;
background:var(--ink);color:var(--paper);border-radius:2px}
.start .cta:hover{ text-decoration:underline }
.cta span{font-size:1.25rem;line-height:1}
.proof{margin:0;border-top:2px solid var(--ink);min-width:0}
.modes,.source-row,.revision summary{display:flex;gap:.8rem;align-items:center;flex-wrap:wrap}
.modes{gap:1.65rem;border-bottom:1px solid var(--rule)}
.modes button{padding:.75rem 0;color:var(--grey);font:600 .94rem var(--text);border:0;
background:none;border-bottom:2px solid transparent;cursor:pointer}
.modes button:hover{text-decoration:underline;text-underline-offset:.2rem;color:var(--ink)}
.modes button[aria-pressed=true]{color:var(--ink);border-color:var(--ink)}
.sample-text,.revision p:first-of-type{white-space:pre-wrap;overflow-wrap:anywhere}
.sample-text{font-size:clamp(1.05rem,1.58vw,1.34rem);line-height:1.75;padding:1.2rem 0 .8rem}
.sample-text a{color:inherit;text-decoration:none}
.sample-text a:hover{color:var(--blue)}
.source-row{font-size:.875rem;gap:.45rem 1rem;margin-bottom:1rem}
.source-row span{color:var(--grey)}
.source-row a{font:500 .825rem var(--mono)}
.revision{border-top:1px solid var(--rule);padding:.8rem 0}
.revision summary{font-weight:600;color:var(--blue);cursor:pointer}
.revision summary:hover{text-decoration:underline}
.revision summary::before{content:'+'}
.revision[open] summary::before{content:'−'}
.revision summary span{margin-left:auto;font-size:.875rem;color:var(--grey);font-weight:400}
.revision p:first-of-type{margin-top:.65rem;font-size:1.12rem;font-weight:500}
.revision .small{margin-top:.5rem;font-size:.92rem}
.try-edit{font-size:.925rem;font-weight:550}
#skills,#scorer{border-top:2px solid var(--ink);padding-top:2rem;scroll-margin-top:1.25rem}
#scorer{margin-top:4rem;padding-top:2rem}
#scorer .pair{padding-top:0}
#scorer details{margin-top:1rem}
#scorer summary{cursor:pointer}
h2{font-size:clamp(1.65rem,2.4vw,2.2rem);letter-spacing:-.03em}
@media(min-width:54rem){.top{grid-template-columns:minmax(0, .98fr) minmax(0,1.02fr)}}
@media(max-width:53.99rem){
.mast{gap:.85rem;padding:1rem 0}
.mast nav{gap:.45rem 1rem;font-size:.875rem}
.mast nav a:last-child{padding-left:0;border:0}
.lead{font-size:clamp(2.55rem,10vw,4.6rem);margin-bottom:1rem}
.lead br{display:none}
.start{margin:1.25rem 0 .65rem;gap:.8rem 1.1rem}
.start .cta{gap:.7rem;padding:.65rem .95rem}
}
.cut{color:inherit;text-decoration:none;background:var(--strike) no-repeat 0 61%/100% .13em}
.dele{display:inline-block;width:.9em;height:1.2em;margin:0 0 0 -.1em;vertical-align:.07em;overflow:visible}
.dele path{fill:none;stroke:var(--red);stroke-width:4;stroke-linecap:round;stroke-linejoin:round}
@media (prefers-reduced-motion:no-preference){
.cut{animation:strike .4s cubic-bezier(.23,1,.32,1)}
.dele path{stroke-dasharray:1;animation:loop .6s cubic-bezier(.23,1,.32,1)}
}
@keyframes strike{from{background-size:0 .13em}}
@keyframes loop{from,55%{stroke-dashoffset:1}to{stroke-dashoffset:0}}

.pair{display:grid;gap:3.25rem 4.5rem;padding-top:4rem}
.pair>*{min-width:0;max-width:44rem}
.index{padding-top:4.25rem}
.index>p{max-width:44rem}
.tools{margin-top:1.35rem}
.fields,.actions{display:flex;flex-wrap:wrap;gap:.6rem 1rem;align-items:end}
.fields label{display:grid;grid-template-columns:minmax(0,1fr);gap:.2rem;font-size:.8125rem;
color:var(--grey);min-width:0;flex:1 1 11rem}
.fields .search{flex:2 1 17rem}
.tools input,.tools select,.tools button{font:inherit;font-size:.9375rem;color:var(--ink);
background:var(--paper);border:1px solid var(--grey);border-radius:2px;padding:.4rem .6rem;min-height:2.5rem}
.tools select,.tools input{width:100%;min-width:0}
.tools button,.tools summary{cursor:pointer}
.tools button:hover,.tools summary:hover{border-color:var(--ink);text-decoration:underline}
.tools button[aria-pressed=true]{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.tools summary{width:fit-content;padding:.55rem 0;font-size:.9375rem}
.tools details[open]{margin-bottom:1rem}
.actions{align-items:center;padding-top:.8rem;border-top:1px solid var(--rule);gap:.5rem}
.actions output{margin-right:auto;min-width:9rem;font-variant-numeric:tabular-nums}
.tools .small{margin-top:.65rem}
.tools .empty{margin-top:1.5rem;font-weight:600}
#share-link{display:block;margin-top:.7rem}
#share-link input{margin-top:.25rem}
#message{color:var(--ink)}
.save{flex:none;padding:0;display:grid;place-items:center;cursor:pointer;background:none;
border:0;color:var(--grey);width:1.65rem;min-height:1.65rem}
.save svg{height:1.1rem;width:1.1rem;stroke:currentColor;fill:none;stroke-width:1.7;stroke-linejoin:round}
.save:hover,.save[aria-pressed=true]{color:var(--blue)}
.save[aria-pressed=true] svg{fill:currentColor}
@media (max-width:36rem){
.index{padding-top:2rem}
.fields{gap:.65rem}.fields label{flex:1 1 38%}.fields .search{flex-basis:100%}
.actions output{flex-basis:100%}.actions button{flex:auto}
.tools input,.tools select{font-size:1rem}
}
@media (pointer:coarse){
.save{width:2.75rem;min-height:2.75rem;margin-right:-.5rem}
.tools button,.tools input,.tools select,.tools summary{min-height:2.75rem}
}
.areas{list-style:none;display:flex;flex-wrap:wrap;gap:.15rem 1.3rem;margin:1.3rem 0 0;padding:0;font-size:.9375rem}
.areas span{color:var(--grey);font-variant-numeric:tabular-nums;margin-left:.3em}

.area{padding-top:2.9rem}
.area h3{display:flex;align-items:baseline;padding-top:.55rem;border-top:2px solid var(--ink);
font-size:1.15rem;font-weight:650;letter-spacing:-.005em}
.area h3 .n{font-weight:400;color:var(--grey);font-variant-numeric:tabular-nums}
.area .back{margin-left:1rem;font-size:.8125rem;font-weight:400}
.area .blurb{color:var(--grey);font-size:.9375rem;max-width:46rem;margin-top:.2rem}
.area .blurb+.blurb{margin-top:.15rem}
.entries{list-style:none;margin:1.15rem 0 0;padding:0;display:grid;
grid-template-columns:repeat(auto-fill,minmax(min(100%,19.5rem),1fr));gap:.95rem 3rem;align-items:start}
.head{display:flex;align-items:baseline}.head .save{align-self:flex-start;margin-left:auto}
.head .stars+.save{margin-left:.5rem}.entry{min-width:0;overflow-wrap:anywhere}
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

.pair{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
}
@media print{
.save,.tools,.mast nav,.skip,.back{display:none}
.cut{background:none;text-decoration:line-through;animation:none}
details>*{display:block}
}
"""

JS = r"""
(function(){
'use strict';
const byId=id=>document.getElementById(id);
const modes=document.querySelector('.modes');
modes.hidden=false;
for(const button of modes.children){
  button.onclick=()=>{
    for(const choice of modes.children){
      choice.setAttribute('aria-pressed',String(choice===button));
      byId(choice.getAttribute('aria-controls')).hidden=choice!==button;
    }
  };
}
const tools=byId('tools'), q=byId('q'), all=byId('open-all'), saved=byId('saved');
const fields={q,area:byId('area'),kind:byId('kind'),order:byId('order'),
  evidence:byId('evidence'),license:byId('license-filter'),language:byId('language'),tier:byId('tier')};
const items=Array.from(document.querySelectorAll('.entry'));
const groups=Array.from(document.querySelectorAll('.area'));
const key='anti-slop-index:bookmarks:v1';
const link=item=>item.querySelector('.name');
const id=item=>link(item).getAttribute('href');
const known=new Set(items.map(id));
let bookmarks=new Set(), savedOnly=false, editing=false;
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
  const suffix=params.toString();
  return '#'+target+(suffix?'?'+suffix:'');
}
function filter(resetNotes=true){
  const words=q.value.toLowerCase().split(/\s+/).filter(Boolean);
  const exact=['kind','area','evidence','license','tier'].filter(k=>fields[k].value);
  const lang=fields.language.value;
  const openAll=all.getAttribute('aria-pressed')==='true';
  let shown=0;
  for(const item of items){
    const data=item.dataset;
    const ok=(!savedOnly||bookmarks.has(id(item)))&&
      (!lang||data.languages.split(' ').includes(lang))&&
      exact.every(k=>data[k]===fields[k].value)&&words.every(w=>data.text.includes(w));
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
  byId('empty').textContent=savedOnly&&!bookmarks.size?
    'No bookmarks yet. Turn off Saved and use the bookmark beside an entry.':
    'No entries match. Try fewer words or reset the filters.';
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
    updateButtons();
    return;
  }
  const params=new URLSearchParams(query);
  for(const [name,input] of Object.entries(fields)){
    input.value=(params.get(name)||'').slice(0,256);
    if(input.selectedIndex===-1) input.selectedIndex=0;
  }
  savedOnly=Boolean(history.state&&history.state.savedOnly);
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
  all.textContent=on?'Restore default notes':'Open all notes';
  filter();
});
saved.addEventListener('click',()=>{
  savedOnly=!savedOnly;
  updateButtons();
  change();
});
byId('export').addEventListener('click',exportNotes);
byId('share').addEventListener('click',share);
byId('reset').addEventListener('click',()=>{
  for(const input of Object.values(fields)) input.value='';
  savedOnly=false;
  updateButtons();
  sort();
  change();
  q.focus();
});
window.addEventListener('storage',event=>{
  if(event.key===key||event.key===null){readBookmarks();updateButtons();filter(false);}
});
window.addEventListener('popstate',restore);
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


def entry_item(entry: dict, order: int, area_title: str) -> str:
    url = entry_url(entry)
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"Expected a web link for {entry_name(entry)}")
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
            f'data-tier="{tier}" data-languages="{esc(" ".join(languages))}" '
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
            f'<section class="area" tabindex="-1" id="area-{esc(domain["id"])}">\n'
            f'<h3>{esc(domain["title"])}<span class="dots"></span><span class="n">{len(mine)}</span>'
            f'<a class="back" href="#index" hidden>Filters</a></h3>\n'
            f'<p class="blurb">{esc(domain["blurb"])}</p>{ours}\n'
            f'<ol class="entries">\n{items}\n</ol>\n</section>')
        nav.append(f'<li id="nav-area-{esc(domain["id"])}"><a href="#area-{esc(domain["id"])}">{esc(domain["title"])}</a>'
                   f'<span>{len(mine)}</span></li>')
    kinds = sorted({e["kind"] for e in entries})
    languages = {code for entry in entries for code in entry.get("languages", ["en"])}
    licenses = sorted({entry["license"] for entry in entries}, key=lambda v: (v.casefold(), v))
    facts = {
        "entries": len(entries), "areas": len(used),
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
    sections, facts = index_html()
    rule_files = sorted(RULES_DIR.glob("*.json"))
    rule_count = sum(len(json.loads(p.read_text(encoding="utf-8"))["rules"]) for p in rule_files)
    description = ("Review a draft privately in your browser. Inspect each match, copy a skill for "
                   "your AI assistant or search the annotated directory of anti-slop tools.")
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
<a href="review/">Editor</a>
<a href="#skills">Skills</a>
<a href="#scorer">CLI</a>
<a href="#index">Index</a>
<a href="compare/">Compare</a>
<a href="{REPO_URL}">GitHub</a>
</nav>
</header>
<main>
<div class="top">
<div>
<p class="lead">What can you<br> <span><del class="cut">actually</del>{DELE} cut?</span></p>
<p class="sub">Spot stock phrases in AI drafts, see why they stand out and decide what to keep. Review code, prompts and writing in 32 languages.</p>
<p class="start"><a class="cta" href="review/#blank">Review a draft <span aria-hidden="true">→</span></a>
<a href="#skills">Get a skill</a></p>
<p class="small">Runs in your browser. No sign-in or upload.</p>
</div>
{examples.build(slop_score, DELE)}
</div>

<section id="skills">
{skill_picker.build()}
</section>
<section id="scorer">
<div class="pair">
<div>
<h2>Check a pull request</h2>
<p>Scan the lines a branch adds, then look up a rule by ID. Run these commands from a checkout with Python 3.9 or later.</p>
<pre><code>python3 scorer/slop_score.py docs/ --changed-since main
python3 scorer/slop_score.py --explain W006</code></pre>
<p>Use <code>--sarif</code> for line annotations. The <a href="{REPO_URL}/blob/HEAD/scorer/README.md">scorer guide</a> covers the GitHub Action, pre-commit hook and pip package.</p>
</div>
<div>
<h2>Judge the edits yourself</h2>
<p>A score counts surface patterns. A longer answer can score lower while saying less. It cannot tell who wrote a passage.</p>
<p><a href="compare/">Compare two replies blind</a> before you see which used a skill. The <a href="{REPO_URL}/blob/HEAD/evals/GALLERY.md">gallery</a> includes edits that made an answer worse. You can also <a href="{REPO_URL}/blob/HEAD/evals/README.md#compare-saved-replies-offline">rerun the analysis</a> without calling a model.</p>
<p class="small">Each of the {rule_count} rules includes sources and test cases. Read the <a href="{REPO_URL}/blob/HEAD/i18n/README.md">project guide in {len(list((ROOT / "i18n").glob("README.*.md")))} languages</a>.</p>
</div>
</div>
</section>
<section class="index" id="index">
<h2>Search the index</h2>
<p>{facts["entries"]} entries in {facts["areas"]} areas. Start with the picks in bold. <a href="{REPO_URL}/issues/new/choose">Suggest a correction</a> or save a shortlist. Star counts as of {facts["checked"]}.</p>
<form class="tools" id="tools" hidden autocomplete="off" role="search" aria-label="Index">
<div class="fields">
<label class="search">Search repositories and notes
<input id="q" type="search" maxlength="256" spellcheck="false" aria-keyshortcuts="Alt+/" placeholder="Try a name or topic"></label>
<label>Area <select id="area"><option value="">All areas</option>{facts["area_options"]}</select></label>
<label>Kind <select id="kind"><option value="">All kinds</option>{facts["kind_options"]}</select></label>
<label>Order within areas <select id="order"><option value="">Read first, then stars</option><option value="stars">Stars</option><option value="name">Name</option></select></label>
</div>
<details id="more"><summary>More filters<span id="active"></span></summary>
<div class="fields">
<label>Evidence <select id="evidence"><option value="">Any evidence level</option>{facts["evidence_options"]}</select></label>
<label>License <select id="license-filter"><option value="">All licenses</option>{facts["license_options"]}</select></label>
<label>Language <select id="language"><option value="">All languages</option>{facts["language_options"]}</select></label>
<label>Reading order <select id="tier"><option value="">All entries</option>{facts["tier_options"]}</select></label>
</div>
<p class="small">Evidence shows the strongest check we found. An eval compares output with and without the tool. A benchmark provides a published test set.</p>
</details>
<div class="actions">
<output id="count" for="q area kind evidence license-filter language tier saved" aria-live="polite"></output>
<button type="button" id="reset">Reset filters</button>
<button type="button" id="open-all" aria-pressed="false">Open all notes</button>
<button type="button" id="share">Copy search link</button>
<button type="button" id="saved" aria-pressed="false">Saved (<span id="saved-count">0</span>)</button>
<button type="button" id="export" hidden>Export all saved as Markdown</button>
</div>
<p class="small"><span id="storage-note">Bookmarks stay in this browser.</span> Search links leave them out. <kbd>Alt</kbd> + <kbd>/</kbd> focuses search. <span id="message" role="status"></span></p>
<label id="share-link" hidden>Copy this search link <input readonly></label>
<p id="empty" class="empty" hidden></p>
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
<blockquote><p id="credit">{esc(CREDIT)}</p></blockquote>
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
              DOCS / "review" / "index.html": review_page.build(BASE_CSS, MARK, CREDIT).encode("utf-8"),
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
