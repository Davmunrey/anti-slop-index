#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Build docs/compare/index.html, the page where people compare replies blind.

scripts/build_site.py calls build(); this file only holds the parts. The replies are the
ones evals/compare.json names, paired by evals/blind_sheet.py. The page carries no word
about which reply had the skill: each reply is known by a hash of its file, the replies of
a pair are listed in the order of those hashes, and the browser shuffles the pairs and the
two sides for every rater. Prose and chat replies are drawn from their Markdown with all
HTML escaped. Slide decks are drawn at 16 by 9 in a plain theme close to Marp's default,
inside a frame that runs no script. Web pages run in a frame that cannot reach the page.
Standard library only.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path

from common import REPO_URL, ROOT

sys.path.insert(0, str(ROOT / "evals"))
import blind_sheet  # noqa: E402

FORM_URL = f"{REPO_URL}/issues/new?template=compare-answers.yml"
AREA_NAMES = {"writing": "Writing", "chat-style": "Chat replies", "code": "Code",
              "design": "Web pages", "dataviz": "Charts", "slides": "Slide decks"}
SLIDE_GAP = 2.0          # space between slides, in % of the frame's width
SLIDE_HEIGHT = 56.25     # a 16:9 slide, in % of the frame's width

# --- Markdown -------------------------------------------------------------------------

LIST_ITEM = re.compile(r"^( {0,12})([-*+]|\d{1,9}[.)])(?: +|$)(.*)$")
FENCE = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")
HEADING = re.compile(r"^ {0,3}(#{1,6})(?: +(.*?))?(?: +#+)? *$")
RULE = re.compile(r"^ {0,3}(?:(?:\* *){3,}|(?:- *){3,}|(?:_ *){3,})$")
TABLE_SEP = re.compile(r"^ *\|? *:?-+:? *(?:\| *:?-+:? *)*\|? *$")
HTML_LINE = re.compile(r"^ {0,3}</?[A-Za-z][A-Za-z0-9-]*(?:[\s/>]|$)")
CODE_SPAN = re.compile(r"(`+)(.+?)(?<!`)\1(?!`)", re.S)
LINK = re.compile(r"\[([^\]\n]+)\]\((https?://[^)\s\"<>]+)\)")
RELATIVE_LINK = re.compile(r"\[([^\]\n]+)\]\([^)\s]+\)")
HELD = re.compile("\x00(\\d+)\x00")


def _emphasis(text: str) -> str:
    """Inline marks in text that holds no code span. The text is escaped first."""
    text = html.escape(text, quote=False)
    # The text is escaped already, and the URL holds no quote, so it can go in as it is.
    text = LINK.sub(r'<a href="\2" rel="noopener noreferrer" target="_blank">\1</a>', text)
    # A link into the reply's own project leads nowhere from here: keep its look, not the link.
    text = RELATIVE_LINK.sub(r'<span class="link">\1</span>', text)
    text = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w_])__(?=\S)(.+?)(?<=\S)__(?![\w_])", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?![\w*])", r"<em>\1</em>", text)
    text = re.sub(r"(?<![\w_])_(?=[^\s_])(.+?)(?<=[^\s_])_(?![\w_])", r"<em>\1</em>", text)
    return re.sub(r"~~(?=\S)(.+?)(?<=\S)~~", r"<del>\1</del>", text)


def inline(text: str) -> str:
    """One paragraph's text as HTML. A single line break stays a line break.

    Code spans are set aside first, so that bold or a link around one still matches and
    nothing inside one is read as a mark."""
    held = []

    def hold(match: re.Match) -> str:
        body = match.group(2)
        if body.startswith(" ") and body.endswith(" ") and body.strip():
            body = body[1:-1]
        held.append(f"<code>{html.escape(body, quote=False)}</code>")
        return f"\x00{len(held) - 1}\x00"

    text = _emphasis(CODE_SPAN.sub(hold, text.replace("\x00", "")))
    text = HELD.sub(lambda m: held[int(m.group(1))], text)
    return "<br>\n".join(text.split("\n"))


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _cells(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", line)]


def _starts_block(lines: list[str], i: int, raw_html: bool) -> bool:
    line = lines[i]
    return bool(FENCE.match(line) or HEADING.match(line) or RULE.match(line)
                or line.lstrip().startswith(">") or LIST_ITEM.match(line) and _indent(line) < 4
                or i + 1 < len(lines) and "|" in line and TABLE_SEP.match(lines[i + 1])
                or raw_html and HTML_LINE.match(line))


def _table(lines: list[str]) -> str:
    head, aligns = _cells(lines[0]), []
    for spec in _cells(lines[1]):
        left, right = spec.startswith(":"), spec.endswith(":")
        aligns.append("center" if left and right else "right" if right else "left" if left else "")

    def row(cells: list[str], tag: str) -> str:
        parts = []
        for n, cell in enumerate(cells):
            align = aligns[n] if n < len(aligns) and aligns[n] else ""
            style = f' style="text-align:{align}"' if align else ""
            parts.append(f"<{tag}{style}>{inline(cell)}</{tag}>")
        return "<tr>" + "".join(parts) + "</tr>"

    body = "".join(row(_cells(line), "td") for line in lines[2:])
    return (f'<div class="table"><table><thead>{row(head, "th")}</thead>'
            f"<tbody>{body}</tbody></table></div>")


def _list(lines: list[str], i: int, raw_html: bool) -> tuple[str, int]:
    first = LIST_ITEM.match(lines[i])
    base, ordered = _indent(lines[i]), first.group(2)[0].isdigit()
    items, loose = [], False
    while i < len(lines):
        match = LIST_ITEM.match(lines[i])
        if not match or _indent(lines[i]) != base or match.group(2)[0].isdigit() != ordered:
            break
        content_at = match.start(3) if match.group(3) else match.end(2) + 1
        item, i = [match.group(3)], i + 1
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                ahead = i + 1
                while ahead < len(lines) and not lines[ahead].strip():
                    ahead += 1
                after = lines[ahead] if ahead < len(lines) else ""
                if after and _indent(after) > base:
                    item.extend([""] * (ahead - i))
                    loose = loose or not LIST_ITEM.match(after)
                    i = ahead
                    continue
                sibling = LIST_ITEM.match(after)
                if sibling and _indent(after) == base and sibling.group(2)[0].isdigit() == ordered:
                    loose, i = True, ahead    # items apart from each other: a loose list
                break
            if _indent(line) > base:
                item.append(line[min(_indent(line), content_at):])
                i += 1
            elif item[-1].strip() and not _starts_block(lines, i, raw_html):
                item.append(line.strip())   # a lazy continuation of the item's paragraph
                i += 1
            else:
                break
        items.append(blocks(item, raw_html))
    rendered = []
    for body in items:
        if not loose:
            body = re.sub(r"^<p>(.*?)</p>", r"\1", body, count=1, flags=re.S)
        rendered.append(f"<li>{body}</li>")
    tag, start = ("ol", int(first.group(2)[:-1])) if ordered else ("ul", 1)
    attr = f' start="{start}"' if ordered and start != 1 else ""
    return f"<{tag}{attr}>" + "".join(rendered) + f"</{tag}>", i


def blocks(lines: list[str], raw_html: bool = False) -> str:
    """Markdown blocks as HTML. With raw_html, lines of HTML pass through as written, as in
    a slide deck; without it every tag is escaped and shows as text."""
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        fence = FENCE.match(line)
        if fence:
            indent, mark, code, i = len(fence.group(1)), fence.group(2), [], i + 1
            while i < len(lines) and not re.match(rf"^ {{0,3}}{re.escape(mark[0])}{{{len(mark)},}} *$", lines[i]):
                code.append(lines[i][min(indent, _indent(lines[i])):])
                i += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(code), quote=False)}</code></pre>")
            i += 1
            continue
        heading = HEADING.match(line)
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline(heading.group(2) or '')}</h{level}>")
            i += 1
            continue
        if RULE.match(line):
            out.append("<hr>")
            i += 1
            continue
        if line.lstrip().startswith(">"):
            quoted = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                quoted.append(re.sub(r"^ *> ?", "", lines[i]))
                i += 1
            out.append(f"<blockquote>{blocks(quoted, raw_html)}</blockquote>")
            continue
        if i + 1 < len(lines) and "|" in line and TABLE_SEP.match(lines[i + 1]):
            rows = [line, lines[i + 1]]
            i += 2
            while i < len(lines) and lines[i].strip() and "|" in lines[i]:
                rows.append(lines[i])
                i += 1
            out.append(_table(rows))
            continue
        if LIST_ITEM.match(line) and _indent(line) < 4:
            rendered, i = _list(lines, i, raw_html)
            out.append(rendered)
            continue
        if raw_html and HTML_LINE.match(line):
            raw = []
            while i < len(lines) and lines[i].strip():
                raw.append(lines[i])
                i += 1
            out.append("\n".join(raw))
            continue
        para = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not _starts_block(lines, i, raw_html):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(chr(10).join(para))}</p>")
    return "\n".join(out)


def markdown(text: str) -> str:
    return blocks(text.replace("\r\n", "\n").split("\n"))


def slides(text: str) -> list[str]:
    """A Marp deck's slides as HTML. Front matter, directives and speaker notes are dropped."""
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[0].strip() == "---":
        end = next((n for n in range(1, len(lines)) if lines[n].strip() == "---"), None)
        if end is not None:
            lines = lines[end + 1:]
    deck, current, fenced = [], [], None
    for line in lines:
        fence = FENCE.match(line)
        if fence and (fenced is None or fence.group(2)[0] == fenced):
            fenced = None if fenced else fence.group(2)[0]
        if fenced is None and line.strip() == "---" and not fence:
            deck.append(current)
            current = []
        else:
            current.append(line)
    deck.append(current)
    rendered = []
    for slide in deck:
        body = re.sub(r"<!--.*?-->", "", "\n".join(slide), flags=re.S)
        if body.strip():
            rendered.append(blocks(body.split("\n"), raw_html=True))
    return rendered


SLIDE_CSS = f"""
html,body{{margin:0;background:#d9dbdf;overflow:hidden}}
section{{box-sizing:border-box;width:100vw;height:{SLIDE_HEIGHT}vw;margin:0 0 {SLIDE_GAP}vw;
padding:{78.5 / 12.8:.4f}vw;overflow:hidden;background:#fff;color:#24292f;
font:{29 / 12.8:.4f}vw/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;
display:flex;flex-direction:column;justify-content:center}}
section:last-child{{margin-bottom:0}}
section>*:first-child{{margin-top:0}}section>*:last-child{{margin-bottom:0}}
h1,h2,h3,h4,h5,h6{{margin:.5em 0 .35em;line-height:1.2;font-weight:600;color:#1f2328}}
h1{{font-size:1.8em}}h2{{font-size:1.5em}}h3{{font-size:1.25em}}h4,h5,h6{{font-size:1em}}
p,ul,ol,blockquote,pre,.table{{margin:.45em 0}}
ul,ol{{padding-left:1.3em}}li>ul,li>ol{{margin:.1em 0}}
code{{font:.85em ui-monospace,"SF Mono",Menlo,Consolas,monospace;background:#eff1f3;padding:.1em .3em;border-radius:3px}}
pre{{background:#f6f8fa;padding:.7em 1em;border-radius:3px;overflow:hidden;line-height:1.35}}
pre code{{background:none;padding:0;font-size:.8em}}
table{{border-collapse:collapse;font-size:.85em}}th,td{{border:1px solid #d0d7de;padding:.3em .7em}}
th{{background:#f6f8fa}}
blockquote{{padding:0 1em;color:#59636e;border-left:.25em solid #d0d7de}}
hr{{border:0;border-top:1px solid #d0d7de}}
a,.link{{color:#0969da}}.link{{text-decoration:underline}}
"""


def deck_document(text: str) -> tuple[str, int]:
    parts = slides(text)
    body = "\n".join(f"<section>{part}</section>" for part in parts)
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f"<style>{SLIDE_CSS}</style></head><body>{body}</body></html>"), len(parts)


# --- The page -------------------------------------------------------------------------

def reply_data(path: Path, domain: str, reply: str) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    entry = {"id": reply, "source": text}
    if path.suffix in (".html", ".htm"):
        entry.update(kind="page", doc=text)
    elif domain == "slides" and path.suffix == ".md":
        doc, count = deck_document(text)
        entry.update(kind="deck", doc=doc, slides=count)
    elif path.suffix in (".md", ".txt"):
        entry.update(kind="text", html=markdown(text))
    else:
        entry.update(kind="code")
    return entry


def page_data(config_path: Path = blind_sheet.COMPARE_CONFIG) -> dict:
    texts = blind_sheet.prompt_texts()
    pairs = []
    for pair in blind_sheet.compare_pairs(config_path):
        replies = sorted((reply_data(pair["files"][arm], pair["domain"], pair["ids"][arm])
                          for arm in pair["files"]), key=lambda r: r["id"])
        pairs.append({"pair": f"{pair['domain']}/{pair['prompt']}", "area": pair["domain"],
                      "request": texts.get((pair["domain"], pair["prompt"]), ""), "replies": replies})
    body = json.dumps(pairs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {"version": hashlib.sha256(body.encode("utf-8")).hexdigest()[:8], "pairs": pairs,
            "areas": [{"id": k, "name": v} for k, v in AREA_NAMES.items()
                      if any(p["area"] == k for p in pairs)]}


def outside_hosts(data: dict) -> list[str]:
    """Hosts that the web pages among the replies load files from, named on the page."""
    hosts = set()
    for pair in data["pairs"]:
        for reply in pair["replies"]:
            if reply["kind"] == "page":
                hosts.update(re.findall(r"""(?:src|href)\s*=\s*["']https?://([^/"']+)""", reply["doc"]))
                hosts.update(re.findall(r"""@import\s+(?:url\()?["']?https?://([^/"')]+)""", reply["doc"]))
    return sorted(hosts)


def json_for_script(value: dict) -> str:
    """JSON that can sit inside a script element: no "<" survives to end it early."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).replace("<", "\\u003c")


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


CSS = """
.wrap{max-width:110rem}
.mast .brand{color:inherit;text-decoration:none}
main{padding-top:2.6rem}
h1{font-size:clamp(1.6rem,1.1rem + 1.6vw,2.3rem);line-height:1.15;font-weight:650;letter-spacing:-.016em;
margin:0 0 1.1rem;max-width:22em;text-wrap:balance}
.intro>p,.done>p,.done ol{max-width:40rem}
.intro .start{margin-top:1.6rem}
fieldset{border:0;margin:1.6rem 0 0;padding:0;min-width:0}
legend{padding:0;font-weight:600;margin-bottom:.45rem}
.areas-pick{display:flex;flex-wrap:wrap;gap:.5rem 1.6rem}
.areas-pick label{display:flex;gap:.45rem;align-items:center}
.areas-pick span{color:var(--grey);font-variant-numeric:tabular-nums}
.field{display:grid;gap:.3rem;margin-top:1.4rem;max-width:40rem}
.field span{font-weight:600}
input[type=text],textarea{font:inherit;color:var(--ink);background:var(--paper);border:1px solid var(--grey);
border-radius:2px;padding:.45rem .6rem;width:100%}
input[type=checkbox],input[type=radio]{accent-color:var(--ink);width:1.05rem;height:1.05rem;margin:0}
button,.button{font:inherit;font-size:.9375rem;color:var(--ink);background:var(--paper);border:1px solid var(--ink);
border-radius:2px;padding:.5rem .95rem;min-height:2.6rem;cursor:pointer;text-decoration:none;display:inline-flex;
align-items:center}
button.primary,.button.primary{background:var(--ink);color:var(--paper)}
button:disabled{opacity:.45;cursor:default}
.actions{display:flex;flex-wrap:wrap;gap:.7rem;align-items:center;margin-top:1.2rem}
.status{font-size:.8125rem;color:var(--grey)}
.bar{display:flex;flex-wrap:wrap;gap:.3rem 1.4rem;align-items:baseline;padding-bottom:.6rem;
border-bottom:1px solid var(--rule);font-variant-numeric:tabular-nums}
.bar h2{font-size:1rem;margin:0;font-weight:650}
.bar .area-name,.bar .count{color:var(--grey);font-size:.9375rem}
.bar .back-to-intro{margin-left:auto;font-size:.9375rem}
.request{margin:1.3rem 0 0;max-width:52rem}
.request h3,.reply h3{font-size:.8125rem;font-weight:600;color:var(--grey);margin:0 0 .3rem}
.request p{white-space:pre-wrap;font-size:1.0625rem;overflow-wrap:anywhere}
.view{display:flex;flex-wrap:wrap;gap:.4rem 1.6rem;margin:1.4rem 0 0;font-size:.9375rem}
.view label{display:flex;gap:.45rem;align-items:center}
.replies{display:grid;gap:2rem 3rem;margin-top:1rem}
@media (min-width:64rem){.replies{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
.stacked .replies{grid-template-columns:minmax(0,1fr)}}
/* On a narrow screen the replies are one above the other anyway. */
@media (max-width:63.99rem){.view .wide-only{display:none!important}}
.reply{min-width:0;border-top:2px solid var(--ink);padding-top:.5rem}
.reply h3{font-size:1.15rem;color:var(--ink);font-weight:650}
.doc{max-width:46rem;overflow-wrap:anywhere}
.doc h1,.doc h2,.doc h3,.doc h4{margin:1.1rem 0 .4rem;line-height:1.25;font-weight:650;letter-spacing:0}
.doc h1{font-size:1.45rem}.doc h2{font-size:1.25rem}.doc h3{font-size:1.1rem}.doc h4{font-size:1rem}
.doc>:first-child{margin-top:0}
.doc p{margin:.7rem 0}.doc p+p{margin-top:.7rem}
.doc ul,.doc ol{margin:.7rem 0;padding-left:1.5rem}.doc li+li{margin-top:.2rem}
.doc blockquote{margin:.8rem 0}
.doc hr{border:0;border-top:1px solid var(--rule);margin:1.2rem 0}
.doc .table{overflow-x:auto}
.doc pre{white-space:pre-wrap;overflow-wrap:anywhere}
.doc table{margin:.8rem 0}
pre.source{white-space:pre-wrap;overflow-wrap:anywhere;margin:0}
.doc .link{color:var(--blue);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:.18em}
.frame{display:block;width:100%;border:1px solid var(--rule);background:#fff}
.frame.page{height:80vh;min-height:30rem}
.answer{margin-top:2rem;padding-top:1.2rem;border-top:1px solid var(--rule);max-width:46rem}
.choices{display:flex;flex-wrap:wrap;gap:.6rem}
.choices label{display:flex;gap:.5rem;align-items:center;border:1px solid var(--grey);border-radius:2px;
padding:.5rem .9rem;min-height:2.6rem;cursor:pointer}
.choices label:has(input:checked){border-color:var(--ink);background:var(--tint);font-weight:600}
.visually-hidden{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.why{margin-top:1rem}
textarea{min-height:4.2rem;resize:vertical}
.done textarea{min-height:10rem;font:.8125rem/1.5 var(--mono)}
.done ol{padding-left:1.3rem}.done li+li{margin-top:.9rem}
details{margin-top:1rem}
summary{cursor:pointer}
footer{max-width:46rem;margin-top:4.5rem;padding-top:1rem;border-top:1px solid var(--rule)}
footer h2{font-size:1rem;margin:0 0 .4rem;color:var(--ink)}
@media print{.actions,.view{display:none}}
"""

JS = r"""
(function(){
var DATA=JSON.parse(document.getElementById('data').textContent);
var KEY='asi-compare-'+DATA.version, state=null, NAMES={};
var AREAS=DATA.areas.map(function(a){NAMES[a.id]=a.name;return a.id;});
var $=function(id){return document.getElementById(id);};
function load(){try{return JSON.parse(localStorage.getItem(KEY)||'null');}catch(e){return null;}}
function save(){try{localStorage.setItem(KEY,JSON.stringify(state));}catch(e){}}
function shuffle(list){for(var i=list.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1)),t=list[i];list[i]=list[j];list[j]=t;}return list;}
function fresh(){
  var bytes=new Uint8Array(4);(window.crypto||window.msCrypto).getRandomValues(bytes);
  var sides={};DATA.pairs.forEach(function(p){sides[p.pair]=Math.random()<.5?0:1;});
  return {id:'r-'+Array.prototype.map.call(bytes,function(b){return ('0'+b.toString(16)).slice(-2);}).join(''),
    name:'',order:shuffle(DATA.pairs.map(function(p){return p.pair;})),sides:sides,
    areas:AREAS.slice(),answers:{},at:0,stacked:false,source:false};
}
state=load()||fresh();
var byKey={};DATA.pairs.forEach(function(p){byKey[p.pair]=p;});
state.order=state.order.filter(function(k){return byKey[k];});
function queue(){return state.order.filter(function(k){return state.areas.indexOf(byKey[k].area)>-1;});}
function answered(){return queue().filter(function(k){return state.answers[k]&&state.answers[k].choice;}).length;}
function shown(p){var r=p.replies,s=state.sides[p.pair]?1:0;return [r[s],r[1-s]];}
function views(){['intro','pair','done'].forEach(function(v){$(v).hidden=true;});}

function intro(){
  views();$('intro').hidden=false;
  var q=queue(),n=answered();
  $('start').textContent=n?'Carry on ('+n+' of '+q.length+' answered)':'Start';
  $('start').disabled=!q.length;
  $('to-done').hidden=!n;
}
function frame(reply,cls,side){
  var f=document.createElement('iframe');f.className='frame '+cls;f.title='Reply '+side;
  f.setAttribute('sandbox',cls==='page'?'allow-scripts':'');
  f.srcdoc=reply.doc;
  if(cls==='deck'){var n=reply.slides;f.style.aspectRatio='100 / '+(n*%(height)s+(n-1)*%(gap)s);}
  return f;
}
function body(reply,side){
  var box=document.createElement('div');
  if(state.source||reply.kind==='code'){
    var pre=document.createElement('pre'),code=document.createElement('code');
    pre.className='source';code.textContent=reply.source;pre.appendChild(code);box.appendChild(pre);
  }else if(reply.kind==='text'){box.className='doc';box.innerHTML=reply.html;}
  else{box.appendChild(frame(reply,reply.kind,side));}
  return box;
}
function pair(){
  var q=queue();if(!q.length){intro();return;}
  if(state.at>=q.length){done();return;}
  if(state.at<0)state.at=0;
  views();$('pair').hidden=false;
  var key=q[state.at],p=byKey[key],two=shown(p),a=state.answers[key]||{};
  $('where').textContent='Pair '+(state.at+1)+' of '+q.length;
  $('area-name').textContent=NAMES[p.area];
  $('count').textContent=answered()+' answered';
  $('request').textContent=p.request;
  var canSource=p.replies.some(function(r){return r.kind!=='code';});
  $('source-toggle').hidden=!canSource;$('source').checked=state.source;
  $('page-hint').hidden=state.stacked||p.replies[0].kind!=='page';
  $('stack').checked=state.stacked;document.body.classList.toggle('stacked',state.stacked);
  ['A','B'].forEach(function(side,i){
    $('reply-'+side).replaceChildren(body(two[i],side));
  });
  [].forEach.call(document.querySelectorAll('input[name=choice]'),function(r){r.checked=r.value===a.choice;});
  $('why').value=a.reason||'';
  $('next').textContent=state.at+1<q.length?'Next pair':'Finish';
  $('where').focus();window.scrollTo(0,0);
  save();
}
function record(){
  var q=queue(),key=q[state.at],two=shown(byKey[key]);
  var picked=document.querySelector('input[name=choice]:checked');
  state.answers[key]={choice:picked?picked.value:'',reason:$('why').value,a:two[0].id,b:two[1].id};
  $('count').textContent=answered()+' answered';save();
}
function csv(){
  var cell=function(v){return '"'+String(v).replace(/"/g,'""')+'"';};
  var rater=(state.name||'').trim().replace(/\s+/g,' ')||state.id,rows=[['rater','page','pair','a','b','choice','reason']];
  queue().forEach(function(k){var a=state.answers[k];if(a&&a.choice)
    rows.push([rater,DATA.version,k,a.a,a.b,a.choice,(a.reason||'').replace(/\s+/g,' ').trim()]);});
  return rows.map(function(r){return r.map(cell).join(',');}).join('\n')+'\n';
}
function done(){
  views();$('done').hidden=false;
  var n=answered(),q=queue().length;
  $('done-count').textContent='You answered '+n+' of '+q+' pairs.';
  $('answers').value=csv();$('copied').textContent='';
  $('send').hidden=!n;$('none-yet').hidden=!!n;
  $('done-title').focus();window.scrollTo(0,0);
}

$('name').value=state.name;
var pick=$('areas-pick');
AREAS.forEach(function(area){
  var n=DATA.pairs.filter(function(p){return p.area===area;}).length;
  var label=document.createElement('label'),box=document.createElement('input'),count=document.createElement('span');
  box.type='checkbox';box.value=area;box.checked=state.areas.indexOf(area)>-1;
  count.textContent=n;label.append(box,' '+NAMES[area]+' ',count);pick.appendChild(label);
  box.addEventListener('change',function(){
    state.areas=[].filter.call(pick.querySelectorAll('input:checked'),function(){return true;}).map(function(i){return i.value;});
    state.at=0;save();intro();
  });
});
$('name').addEventListener('input',function(){state.name=$('name').value;save();});
$('start').addEventListener('click',function(){
  var q=queue();state.at=q.findIndex(function(k){return !(state.answers[k]&&state.answers[k].choice);});
  if(state.at<0)state.at=q.length;pair();
});
$('to-done').addEventListener('click',done);
$('back-to-intro').addEventListener('click',function(e){e.preventDefault();record();intro();$('intro-title').focus();});
$('answer').addEventListener('change',record);
$('why').addEventListener('input',record);
$('answer').addEventListener('submit',function(e){e.preventDefault();record();state.at++;pair();});
$('prev').addEventListener('click',function(){record();if(state.at===0){intro();$('intro-title').focus();}else{state.at--;pair();}});
$('stack').addEventListener('change',function(){state.stacked=$('stack').checked;document.body.classList.toggle('stacked',state.stacked);
  $('page-hint').hidden=state.stacked||byKey[queue()[state.at]].replies[0].kind!=='page';save();});
$('source').addEventListener('change',function(){state.source=$('source').checked;record();var y=window.scrollY;pair();window.scrollTo(0,y);});
$('copy').addEventListener('click',function(){
  var text=$('answers').value,ok=function(){$('copied').textContent='Copied. Now open the form and paste them in.';};
  if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(text).then(ok,manual);}else{manual();}
  function manual(){$('show-answers').open=true;$('answers').focus();$('answers').select();
    $('copied').textContent='Your browser did not allow the copy. The answers are selected below: copy them with your keyboard.';}
});
$('download').addEventListener('click',function(){
  var link=document.createElement('a');link.href=URL.createObjectURL(new Blob([$('answers').value],{type:'text/csv'}));
  link.download='answers-'+((state.name||state.id).trim().replace(/[^\w-]+/g,'_')||'rater')+'.csv';
  document.body.appendChild(link);link.click();link.remove();
});
$('back-to-pairs').addEventListener('click',function(){var q=queue();state.at=Math.max(0,Math.min(state.at,q.length-1));pair();});
var clearing=false;
$('clear').addEventListener('click',function(){
  if(!clearing){clearing=true;$('clear').textContent='Click again to delete every answer';return;}
  try{localStorage.removeItem(KEY);}catch(e){}
  state=fresh();save();clearing=false;$('clear').textContent='Delete my answers and start again';
  $('name').value='';[].forEach.call(pick.querySelectorAll('input'),function(i){i.checked=true;});intro();$('intro-title').focus();
});
$('app').hidden=false;intro();
})();
""" % {"height": SLIDE_HEIGHT, "gap": SLIDE_GAP}


def build(base_css: str, mark: str, credit: str) -> str:
    data = page_data()
    hosts = outside_hosts(data)
    total = len(data["pairs"])
    names = [area["name"].lower() for area in data["areas"]]
    network = (f"Some of the web pages load a library from {_and(hosts)}, as they were written to. "
               if hosts else "")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Which reply would you rather receive? · Anti-Slop Index</title>
<meta name="description" content="A blind comparison: pick the reply you would rather receive, in {total} pairs.">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="noindex">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<style>{base_css}{CSS}</style>
</head>
<body>
<div class="wrap">
<header class="mast">
<a class="brand" href="../">{mark}Anti-Slop Index</a>
<nav aria-label="Sections"><a href="#about">About this page</a><a href="{REPO_URL}/issues/9">The protocol</a></nav>
</header>
<main>
<noscript><p>This page needs JavaScript to show the pairs and keep your answers in this browser.</p></noscript>
<div id="app" hidden>
<section class="intro" id="intro" aria-labelledby="intro-title">
<h1 id="intro-title" tabindex="-1">Which reply would you rather receive?</h1>
<p>Each pair is one request and two replies to it from the same model. One reply was written with extra instructions and the other without. Nothing on this page says which is which, and the pairs and the two sides come in a random order for each person.</p>
<p>Pick the reply you would rather receive, and say why in a line. Don't try to guess how it was made.</p>
<p>There are {total} pairs: {_and(names)}. Most take a minute or two, and you can stop whenever you like. Ten answers are already useful. Leave out any area you would rather not judge.</p>
<fieldset><legend>Areas</legend><div class="areas-pick" id="areas-pick"></div></fieldset>
<label class="field" for="name"><span>A name for your answers, if you like</span>
<input type="text" id="name" autocomplete="off" spellcheck="false" maxlength="60"></label>
<div class="actions start"><button type="button" class="primary" id="start">Start</button>
<button type="button" id="to-done" hidden>Send my answers</button></div>
<p class="small" style="margin-top:1.4rem">Your answers stay in this browser until you send them. At the end you paste them into a GitHub issue, which is public. Nothing is sent before that, and the page keeps no record of visits.</p>
</section>

<section id="pair" hidden aria-labelledby="where">
<div class="bar"><h2 id="where" tabindex="-1"></h2><span class="area-name" id="area-name"></span>
<span class="count" id="count" aria-live="polite"></span>
<a href="#intro" class="back-to-intro" id="back-to-intro">Back to the start</a></div>
<div class="request"><h3>The request</h3><p id="request"></p></div>
<div class="view"><label class="wide-only"><input type="checkbox" id="stack"> One reply above the other</label>
<label id="source-toggle"><input type="checkbox" id="source"> Show the source</label>
<span class="status wide-only" id="page-hint" hidden>These are web pages. To see each one wider, show one reply above the other.</span></div>
<div class="replies">
<article class="reply" aria-labelledby="label-A"><h3 id="label-A">A</h3><div id="reply-A"></div></article>
<article class="reply" aria-labelledby="label-B"><h3 id="label-B">B</h3><div id="reply-B"></div></article>
</div>
<form class="answer" id="answer">
<fieldset><legend>Which would you rather receive?</legend>
<div class="choices">
<label><input type="radio" name="choice" value="A"> A</label>
<label><input type="radio" name="choice" value="B"> B</label>
<label><input type="radio" name="choice" value="none"> No preference</label>
</div></fieldset>
<label class="field why" for="why"><span>Why, in a line</span><textarea id="why" rows="2"></textarea></label>
<div class="actions"><button type="button" id="prev">Back</button>
<button type="submit" class="primary" id="next">Next pair</button>
<span class="status">You can move on without answering.</span></div>
</form>
</section>

<section class="done" id="done" hidden aria-labelledby="done-title">
<h1 id="done-title" tabindex="-1">Send your answers</h1>
<p id="done-count"></p>
<p id="none-yet" hidden>Answer at least one pair, then come back here.</p>
<div id="send">
<ol>
<li>Copy your answers.
<div class="actions"><button type="button" class="primary" id="copy">Copy my answers</button>
<span class="status" id="copied" aria-live="polite"></span></div></li>
<li>Open <a href="{FORM_URL}" target="_blank" rel="noopener">the form on GitHub</a>, paste them into the first box, and submit it. The issue is public and shows your GitHub name.</li>
</ol>
<details id="show-answers"><summary>Show the answers</summary>
<label class="visually-hidden" for="answers">Your answers</label>
<textarea id="answers" readonly spellcheck="false"></textarea></details>
<p style="margin-top:1rem">No GitHub account? <button type="button" id="download">Download them as a file</button> and pass the file to whoever sent you this page.</p>
</div>
<div class="actions"><button type="button" id="back-to-pairs">Back to the pairs</button>
<button type="button" id="clear">Delete my answers and start again</button></div>
</section>
</div>
</main>
<footer class="small" id="about">
<h2>About this page</h2>
<p>The replies come from the project's <a href="{REPO_URL}/blob/HEAD/evals/README.md">evals</a>: the same model, request and instruction, with and without one of its skills. <a href="{REPO_URL}/blob/HEAD/evals/compare.json"><code>evals/compare.json</code></a> names the runs. Some skills have been edited since those runs.</p>
<p>Prose and chat replies are drawn from their Markdown. Slide decks are drawn at 16 by 9 in a plain theme close to Marp's default, with any HTML in a slide drawn as written. Web pages and charts run in a frame that cannot reach this page. {network}The source of every reply is one click away.</p>
<p>The replies are public in the repository, so the comparison relies on you not looking them up. Every answer is published with its reason, as <a href="{REPO_URL}/issues/9">the protocol</a> asks, whichever way it points.</p>
<p>{html.escape(credit)}</p>
</footer>
</div>
<!-- slop-ignore-start: the replies under comparison, some of them slop -->
<script type="application/json" id="data">{json_for_script(data)}</script>
<!-- slop-ignore-end -->
<script>{JS}</script>
</body>
</html>
"""
