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
import site_frame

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


CSS = site_frame.asset("compare.css")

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
function views(){
  ['intro','pair','done'].forEach(function(v){$(v).hidden=true;});
  clearing=false;$('clear').textContent='Delete All Answers';
}
function focusTitle(view){
  var title=$(view).querySelector('h1');
  title.tabIndex=-1;title.focus();window.scrollTo(0,0);
}

function intro(){
  if($('intro').hidden){views();$('intro').hidden=false;}
  var q=queue(),n=answered();
  $('selection').textContent=n?n+' of '+q.length+' answered':q.length+' pair'+(q.length===1?'':'s')+' selected';
  $('select-all').textContent=state.areas.length===AREAS.length?'Clear All':'Select All';
  $('start').textContent=n?(n===q.length?'Review Answers':'Resume'):'Start Comparing';
  $('start').disabled=!q.length;
  $('to-done').hidden=!n||n===q.length;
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
  }else if(reply.kind==='text'){box.className='doc serif';box.innerHTML=reply.html;}
  else{box.appendChild(frame(reply,reply.kind,side));}
  return box;
}
function fillReplies(p){
  var two=shown(p);
  ['A','B'].forEach(function(side,i){
    $('reply-'+side).replaceChildren(body(two[i],side));
  });
}
function pair(){
  var q=queue();if(!q.length){intro();return;}
  if(state.at>=q.length){done();return;}
  if(state.at<0)state.at=0;
  views();$('pair').hidden=false;
  var key=q[state.at],p=byKey[key],a=state.answers[key]||{};
  $('where').textContent='Pair '+(state.at+1)+' of '+q.length;
  $('area-name').textContent=NAMES[p.area];
  updateProgress();
  $('request').textContent=p.request;
  var canSource=p.replies.some(function(r){return r.kind!=='code';});
  $('source-toggle').hidden=!canSource;$('source').checked=state.source;
  $('page-hint').hidden=state.stacked||p.replies[0].kind!=='page';
  $('stack').checked=state.stacked;document.body.classList.toggle('stacked',state.stacked);
  fillReplies(p);
  [].forEach.call(document.querySelectorAll('input[name=choice]'),function(r){r.checked=r.value===a.choice;});
  $('why').value=a.reason||'';
  $('clear-choice').disabled=!a.choice;
  $('vote-status').textContent='';
  $('next').textContent=state.at+1<q.length?'Next Pair':'Finish';
  $('where').focus();window.scrollTo(0,0);
  save();
}
function updateProgress(){
  // Editing a reason must never interrupt a screen reader with the same count.
  var message=answered()+' of '+queue().length+' answered';
  if($('count').textContent!==message)$('count').textContent=message;
}
function selectedChoice(){
  return $('answer').querySelector('input[name=choice]:checked');
}
function jumpToVote(){
  (selectedChoice()||$('answer').querySelector('input[name=choice]')).focus();
}
function record(){
  var q=queue(),key=q[state.at],two=shown(byKey[key]);
  var picked=selectedChoice();
  state.answers[key]={choice:picked?picked.value:'',reason:$('why').value,a:two[0].id,b:two[1].id};
  $('clear-choice').disabled=!picked;
  if(picked)$('vote-status').textContent='';
  updateProgress();save();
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
  var n=answered(),q=queue(),jump=$('review-pair');
  $('done-count').textContent='You answered '+n+' of '+q.length+(q.length===1?' pair.':' pairs.');
  // Only expose the visible side, never which instructions produced it.
  jump.replaceChildren();
  q.forEach(function(key,i){
    var choice=(state.answers[key]||{}).choice;
    var label=!choice?'Skipped':choice==='none'?'No preference':'Reply '+choice;
    jump.add(new Option('Pair '+(i+1)+' · '+NAMES[byKey[key].area]+' · '+label,i));
  });
  jump.selectedIndex=Math.min(state.at,q.length-1);
  $('answers').value=csv();$('copied').textContent='';
  $('send').hidden=!n;$('none-yet').hidden=!!n;
  focusTitle('done');
}

$('name').value=state.name;
var pick=$('areas-pick');
AREAS.forEach(function(area){
  var n=DATA.pairs.filter(function(p){return p.area===area;}).length;
  var label=document.createElement('label'),box=document.createElement('input'),count=document.createElement('span');
  box.type='checkbox';box.value=area;box.checked=state.areas.indexOf(area)>-1;
  count.textContent=n;label.append(box,' '+NAMES[area]+' ',count);pick.appendChild(label);
});
pick.addEventListener('change',function(){
  state.areas=Array.from(pick.querySelectorAll('input:checked'),function(i){return i.value;});
  state.at=0;save();intro();
});
$('select-all').addEventListener('click',function(){
  state.areas=state.areas.length===AREAS.length?[]:AREAS.slice();
  pick.querySelectorAll('input').forEach(function(i){i.checked=state.areas.length>0;});
  state.at=0;save();intro();
});
$('name').addEventListener('input',function(){state.name=$('name').value;save();});
$('start').addEventListener('click',function(){
  var q=queue();state.at=q.findIndex(function(k){return !(state.answers[k]&&state.answers[k].choice);});
  if(state.at<0)state.at=q.length;pair();
});
$('to-done').addEventListener('click',done);
$('back-to-intro').addEventListener('click',function(e){e.preventDefault();record();intro();focusTitle('intro');});
$('jump-vote').addEventListener('click',jumpToVote);
$('clear-choice').addEventListener('click',function(){
  var selected=selectedChoice();
  if(!selected)return;
  selected.checked=false;
  jumpToVote();record();
  $('vote-status').textContent='Choice cleared.'+($('why').value?' Your reason stays here.':'');
});
$('view-answers').addEventListener('click',function(){record();done();});
$('answer').addEventListener('change',record);
$('why').addEventListener('input',record);
// Scope shortcuts to the comparison. Leave text editing and radio arrows alone.
$('pair').addEventListener('keydown',function(e){
  if(e.defaultPrevented||e.isComposing||e.repeat||!e.altKey||!e.shiftKey||e.ctrlKey||e.metaKey)return;
  if(e.target.isContentEditable||e.target.matches('textarea,select,input:not([type=radio])'))return;
  var button={v:'jump-vote',p:'prev',n:'next'}[e.key.toLowerCase()];
  if(button){e.preventDefault();$(button).click();}
});
$('answer').addEventListener('submit',function(e){e.preventDefault();record();state.at++;pair();});
$('prev').addEventListener('click',function(){record();if(state.at===0){intro();focusTitle('intro');}else{state.at--;pair();}});
$('stack').addEventListener('change',function(){state.stacked=$('stack').checked;document.body.classList.toggle('stacked',state.stacked);
  $('page-hint').hidden=state.stacked||byKey[queue()[state.at]].replies[0].kind!=='page';save();});
$('source').addEventListener('change',function(){state.source=$('source').checked;save();fillReplies(byKey[queue()[state.at]]);});
$('copy').addEventListener('click',function(){
  var text=$('answers').value,ok=function(){$('copied').textContent='Copied. Paste your answers into the GitHub form.';};
  if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(text).then(ok,manual);}else{manual();}
  function manual(){$('show-answers').open=true;$('answers').focus();$('answers').select();
    $('copied').textContent='Your answers are selected below. Copy them with your keyboard.';}
});
$('download').addEventListener('click',function(){
  var link=document.createElement('a');link.href=URL.createObjectURL(new Blob([$('answers').value],{type:'text/csv'}));
  link.download='answers-'+((state.name||state.id).trim().replace(/[^\w-]+/g,'_')||'rater')+'.csv';
  document.body.appendChild(link);link.click();link.remove();
});
$('back-to-pairs').addEventListener('click',function(){state.at=$('review-pair').selectedIndex;pair();});
var clearing=false;
$('clear').addEventListener('click',function(){
  if(!clearing){clearing=true;$('clear').textContent='Confirm Deletion';return;}
  try{localStorage.removeItem(KEY);}catch(e){}
  state=fresh();save();
  $('name').value='';[].forEach.call(pick.querySelectorAll('input'),function(i){i.checked=true;});intro();focusTitle('intro');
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
    header = site_frame.start("Compare replies · Anti-Slop Index",
                              f"Choose between two replies to the same prompt in {total} blind comparisons.",
                              "compare", CSS, base_css=base_css, mark=mark)
    lead = site_frame.intro("Compare", "replies.",
                            "Read two replies to the same prompt and choose the one you prefer.")
    finish = site_frame.intro("Your", "answers.",
                              "Review your choices before you decide whether to share them.")
    return header + f"""
<noscript><p>This page needs JavaScript to show the pairs and keep your answers in this browser.</p></noscript>
<div id="app" hidden>
<section id="intro" aria-label="Set up your comparison">
{lead}
<div class="setup paper">
<div class="bar">
<h2 id="areas-title">Choose areas</h2>
<output class="status" id="selection" aria-live="polite"></output>
<button type="button" class="text-action" id="select-all">Clear All</button>
</div>
<fieldset aria-labelledby="areas-title"><div class="areas-pick" id="areas-pick"></div></fieldset>
<div class="setup-row">
<label class="caption identity" for="name"><span>Your name <small>(optional)</small></span>
<input class="field" type="text" id="name" autocomplete="off" spellcheck="false" maxlength="60"></label>
<div class="actions start"><button type="button" class="action" id="start">Start Comparing</button>
<button type="button" class="secondary" id="to-done" hidden>View Answers</button></div>
</div>
<p class="small">Stop at any time. Your answers stay in this browser unless you share them in a public GitHub issue.</p>
</div>
</section>

<section id="pair" class="paper" hidden aria-labelledby="where">
<div class="bar"><h1 id="where" tabindex="-1" aria-describedby="area-name count"></h1>
<span class="area-name" id="area-name"></span>
<span class="status" id="count" role="status" aria-atomic="true"></span>
<button type="button" class="text-action" id="jump-vote" aria-keyshortcuts="Alt+Shift+V">Jump to Vote</button>
<a href="#intro" class="text-action" id="back-to-intro">Change Areas</a></div>
<div class="request"><h2>Prompt</h2><p class="serif" id="request"></p></div>
<div class="view"><label class="wide-only"><input type="checkbox" id="stack"> Stack replies</label>
<label id="source-toggle"><input type="checkbox" id="source"> Show source</label>
<span class="status wide-only" id="page-hint" hidden>Stack the replies to see each web page at full width.</span></div>
<div class="replies">
<article class="reply" aria-labelledby="label-A"><h2 id="label-A">Reply A</h2><div id="reply-A"></div></article>
<article class="reply" aria-labelledby="label-B"><h2 id="label-B">Reply B</h2><div id="reply-B"></div></article>
</div>
<form class="answer" id="answer">
<fieldset><legend>Which reply would you rather receive?</legend>
<div class="choices segmented">
<label><input type="radio" name="choice" value="A" aria-label="Reply A"> A</label>
<label><input type="radio" name="choice" value="B" aria-label="Reply B"> B</label>
<label><input type="radio" name="choice" value="none"> No preference</label>
</div>
<button type="button" class="text-action" id="clear-choice" disabled>Clear Choice</button>
<span class="status" id="vote-status" role="status" aria-atomic="true"></span>
</fieldset>
<label class="caption why" for="why"><span>Why? <small>(optional)</small></span>
<textarea class="field" id="why" rows="2" placeholder="One sentence is enough."></textarea></label>
<div class="actions"><button type="button" class="secondary" id="prev" aria-keyshortcuts="Alt+Shift+P">Back</button>
<button type="submit" class="action" id="next" aria-keyshortcuts="Alt+Shift+N">Next Pair</button>
<button type="button" class="text-action" id="view-answers">View Answers</button>
<span class="status">You can skip a pair without answering.</span></div>
</form>
</section>

<section id="done" hidden aria-label="Review answers">
{finish}
<div class="paper export-sheet">
<h2 id="done-count"></h2>
<p id="none-yet" hidden>Answer at least one pair before you share your choices.</p>
<div id="send">
<p>Copy your answers, then paste them into the first box on the <a href="{FORM_URL}" target="_blank" rel="noopener">GitHub form</a>. Submitting the form makes your answers, reasons and GitHub name public.</p>
<div class="actions">
<button type="button" class="action" id="copy">Copy Answers</button>
<button type="button" class="secondary" id="download">Download CSV</button>
<span class="status" id="copied" aria-live="polite"></span>
</div>
<details id="show-answers"><summary>Show answers</summary>
<label class="visually-hidden" for="answers">Your answers</label>
<textarea class="field" id="answers" readonly spellcheck="false"></textarea></details>
<p class="small">Without a GitHub account, download the CSV and send it to the person who shared this page.</p>
</div>
<div class="actions">
<label class="caption" for="review-pair"><span>Revisit a pair</span>
<select class="field" id="review-pair"></select></label>
<button type="button" class="secondary" id="back-to-pairs">Review Pair</button>
<button type="button" class="text-action" id="clear">Delete All Answers</button></div>
</div>
</section>
</div>
<details id="about" class="compare-notes">
<summary>How blind comparison works</summary>
<p>When comparing replies, press <kbd>Alt</kbd> + <kbd>Shift</kbd> with <kbd>V</kbd> to focus the vote, <kbd>P</kbd> for the previous pair or <kbd>N</kbd> to advance. Use the arrow keys to change your vote. Clear Choice skips the vote and keeps your reason. Only answered pairs appear in the export.</p>
<p>Each pair comes from one model answering the same prompt twice, once with a skill and once without. The order of the pairs and the sides are random. Pick the more useful answer and say why. Avoid looking up the source files until you finish.</p>
<p>The {total} pairs cover {_and(names)}. Most take a minute or two. Ten answers are already useful. The page keeps no record of visits.</p>
<p>Prose and chat replies use their original Markdown. We render slide decks at 16 by 9 in a plain theme close to Marp's default, including any HTML in the slide. Web pages and charts run in a frame that cannot reach this page. {network}You can inspect the source of each reply.</p>
<p>Read the <a href="{REPO_URL}/issues/9">protocol</a> and the <a href="{REPO_URL}/blob/HEAD/evals/README.md">evaluation notes</a>. The <a href="{REPO_URL}/blob/HEAD/evals/compare.json">run list</a> identifies the exact replies. Some skills have changed since those runs.</p>
<p>{html.escape(credit)}</p>
</details>
{site_frame.footer()}
<!-- slop-ignore-start: the replies under comparison, some of them slop -->
<script type="application/json" id="data">{json_for_script(data)}</script>
<!-- slop-ignore-end -->
<script>{JS}</script>
</body>
</html>
"""
