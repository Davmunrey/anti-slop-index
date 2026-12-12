# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Render every skill from its source file. Only the picker and clipboard need JavaScript."""
from __future__ import annotations

import html
import json
import re

from common import REPO_URL, SKILLS_DIR, load_config
from compare_page import markdown

CSS = """
#skills{min-width:0;scroll-margin-top:1rem}
.sp-grid{--pad:clamp(1.25rem,3vw,2.4rem);padding:0 var(--pad);overflow-wrap:anywhere;container-type:inline-size}
.sp-grid .small{color:var(--label-2)}
.sp-mobile{display:none}
.sp-actions,.sp-foot,.sp-entries a,.sp-head{display:flex;align-items:center}
.sp-actions{flex-wrap:wrap;gap:.45rem .7rem;padding:1rem 0}
#sp-controls{border-bottom:1px solid var(--rule)}
.sp-title{margin-right:auto;min-width:0}
.sp-title code{font-size:.875rem;letter-spacing:0}
#sp-status:not(:empty){margin:.18rem 0}
#sp-fallback{display:block;font-size:.95rem;margin-bottom:1rem}
#sp-fallback textarea{display:block;width:100%;margin-top:.35rem;resize:vertical}
.sp-actions button svg{width:1.12rem;height:1.12rem;fill:none;stroke:currentColor;stroke-width:1.7;
stroke-linecap:round;stroke-linejoin:round;flex:none}
.sp-body{display:grid;grid-template-columns:minmax(14rem,25%) minmax(0,1fr);
gap:var(--pad);padding:1.65rem 0 1.15rem;align-items:start}
.sp-entries{padding-right:var(--pad);border-right:1px solid var(--rule)}
.sp-head,.sp-entries a{gap:.65rem;justify-content:space-between;padding:0 .9rem}
.sp-head{margin:0 0 .55rem;min-height:1.9rem;font-size:.95rem;letter-spacing:-.02em}
.sp-head span{font-weight:450}
.sp-entries a{min-height:2.9rem;text-decoration:none;color:var(--label);padding-block:.55rem;
font-size:.95rem;line-height:1.35;border-radius:1.5rem;font-weight:500}
.sp-entries a:hover{text-decoration:underline}
.sp-entries a[aria-current]{background:var(--fill);font-weight:650}
.sp-entries a[aria-current]::before{content:"";width:.44rem;height:.22rem;flex:none;
border-left:2px solid currentColor;border-bottom:2px solid currentColor;transform:translateY(-.07rem) rotate(-45deg)}
.sp-entries a span{margin-left:auto;color:var(--label-2);font-size:.84rem;font-variant-numeric:tabular-nums}
.sp-entries a[aria-current] span{color:inherit}
@media(min-height:36rem){.sp-entries{position:sticky;top:1rem}}
.sp-pages article{scroll-margin-top:6rem}
.sp-pages article:not([hidden])+article{border-top:1px solid var(--rule);padding-top:2rem}
.sp-read{overflow-wrap:anywhere;line-height:1.6;letter-spacing:-.012em;font-size:1.0625rem;padding:0 .75rem 1rem 0}
.sp-ready .sp-read{height:clamp(25rem,48svh,32rem);overflow:auto;scrollbar-gutter:stable;padding-bottom:2rem}
.sp-ready article.sp-full .sp-read{height:auto;overflow:visible}
.sp-read:focus-visible{outline-offset:3px}
.sp-read h3{margin:0 0 1rem;font:400 clamp(1.8rem,2.9vw,2.6rem)/1.13 var(--serif);
letter-spacing:-.035em;text-wrap:pretty}
.sp-read h4{margin:1.5rem 0 .6rem;font-size:1.12rem;letter-spacing:-.02em;font-weight:650}
.sp-read ol,.sp-read ul{margin:.5rem 0;padding-left:1.85rem}
.sp-read li{padding-left:.2rem;margin-bottom:.75rem}
.sp-read li::marker{font-size:.9rem;color:var(--label-2);font-variant-numeric:tabular-nums}
.sp-read hr{border:0;border-top:1px solid var(--rule);margin:1.25rem 0 .8rem}
.sp-read hr+p{font-size:.875rem;color:var(--label-2)}
.sp-foot{flex-wrap:wrap;gap:0 1.15rem;border-top:1px solid var(--rule);padding-top:.5rem;font-size:.9rem}
.sp-foot span{margin-right:auto}
.sp-foot a{display:inline-flex;align-items:center;min-height:44px;font-weight:550;text-decoration:none}
.sp-foot a:hover{text-decoration:underline}
.sp-guide{border-top:1px solid var(--rule);padding:.55rem 0;font-size:.94rem}
.sp-guide summary{display:flex;align-items:center;justify-content:space-between;gap:1rem;
min-height:44px;cursor:pointer;list-style:none;font-weight:600}
.sp-guide summary::-webkit-details-marker{display:none}
.sp-guide summary::after{content:"";height:.45rem;width:.45rem;flex:none;
border-bottom:2px solid currentColor;border-right:2px solid currentColor;transform:rotate(45deg);margin-right:.5rem}
.sp-guide[open] summary::after{transform:rotate(225deg)}
.sp-guide .sp-help{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(15rem,100%),1fr));
gap:1.25rem var(--pad);padding:.6rem 0 1rem}
.sp-guide p{margin:0;color:var(--label-2)}
.sp-guide strong{display:block;font-weight:620;color:var(--label);margin-bottom:.25rem}
.sp-grid pre{white-space:pre-wrap;overflow-wrap:anywhere;border-radius:.75rem;margin:.5rem 0 0}
@media(prefers-reduced-motion:no-preference){
.sp-entries a{transition:background .22s}
.sp-ready article:not([hidden]){animation:sp-reveal .25s var(--curve)}
}
@keyframes sp-reveal{from{opacity:0;transform:translateY(4px)}}
@media(max-width:56rem){
.sp-actions{gap:.45rem}
.sp-title{flex-basis:100%}
.sp-entries{padding-right:1rem}
.sp-entries a,.sp-head{padding-inline:.6rem}
}
@media(max-width:48rem){
.sp-grid{--pad:min(5vw,1.25rem)}
.sp-body{grid-template-columns:minmax(0,1fr);padding:1.15rem 0 .7rem}
.sp-entries{position:static;border:0;padding:0}
.sp-ready .sp-entries,.sp-ready #sp-current{display:none}
.sp-ready .sp-mobile{display:block;padding-top:1.15rem}
.sp-mobile select{width:100%}
.sp-title{display:contents}
#sp-status:empty{position:absolute}
#sp-status:not(:empty){order:1;flex-basis:100%}
.sp-actions{padding:.75rem 0;justify-content:space-between;gap:.25rem .4rem}
.sp-actions .action{width:100%}
.sp-actions .secondary,.sp-actions .text-action{font-size:.88rem}
.sp-read{padding-right:.3rem}
.sp-ready .sp-read{height:clamp(17rem,39svh,24rem)}
.sp-foot{gap:0 .85rem}
.sp-pages article{scroll-margin-top:13rem}
}
@media(max-width:34rem){
.sp-foot span{flex-basis:100%}
.sp-foot{justify-content:space-between}
.sp-actions .sp-format{display:none}
}
@container(max-width:13rem){
.sp-actions button{width:100%;padding-inline:.4rem;font-size:.875rem}
.sp-actions button svg{display:none}
}
@media screen and (prefers-contrast:no-preference) and (forced-colors:none){
.sp-ready article:not(.sp-full) .sp-read:not(:focus-within){
mask-image:linear-gradient(to bottom,#000 calc(100% - 1.65rem),transparent)}
}
@media(forced-colors:active){
.sp-entries a[aria-current]{outline:1px solid ButtonText}
}
@media print{
.sp-ready .sp-read{height:auto;overflow:visible}
.sp-entries,#sp-controls,.sp-mobile,.sp-guide,.sp-foot button{display:none!important}
.sp-grid,.sp-body{display:block}
}
"""

JS = r"""
(function(){
  const root=document.getElementById('skills');
  const get=id=>document.getElementById('sp-'+id);
  const files=JSON.parse(get('files').textContent);
  const list=root.querySelectorAll('.sp-entries a');
  const manual=get('fallback'), status=get('status');
  let active;
  function show(key){
    if(!Object.prototype.hasOwnProperty.call(files,key)) key=get('pick').options[0].value;
    active=key;
    for(const a of list){
      const on=a.hash==='#'+key;
      const article=document.getElementById(a.hash.slice(1));
      article.hidden=!on;
      if(on){
        a.setAttribute('aria-current','true');
        article.querySelector('.sp-read').scrollTop=0;
      }else a.removeAttribute('aria-current');
    }
    get('pick').value=key;
    get('current').textContent=document.getElementById(key).dataset.name;
    status.textContent='';
    manual.hidden=true;
  }
  function choose(key){
    show(key);
    if(location.hash!=='#'+active){
      try{history.pushState(null,'','#'+active);}catch{location.hash=active;}
    }
  }
  for(const a of list){
    const page=document.getElementById(a.hash.slice(1));
    const expand=page.querySelector('button');
    expand.hidden=false;
    expand.addEventListener('click',()=>{
      const open=page.classList.toggle('sp-full');
      expand.textContent=open?'Collapse':'Expand';
      expand.setAttribute('aria-expanded',String(open));
      const reader=page.querySelector('.sp-read');
      reader.focus({preventScroll:true});
      page.scrollIntoView({block:'start'});
    });
    a.addEventListener('click',event=>{
      if(event.metaKey||event.ctrlKey||event.shiftKey||event.altKey||event.button!==0) return;
      event.preventDefault();
      choose(a.hash.slice(1));
      if(root.getBoundingClientRect().top<0) root.scrollIntoView({block:'start'});
    });
  }
  get('pick').addEventListener('change',event=>choose(event.target.value));
  window.addEventListener('hashchange',()=>{
    if(!location.hash||location.hash.startsWith('#skill-')||location.hash==='#skills') show(location.hash.slice(1));
  });
  async function copy(value,success){
    const key=active;
    manual.hidden=true;
    try{
      await navigator.clipboard.writeText(value);
      if(key===active) status.textContent=success;
    }catch{
      if(key!==active) return;
      manual.hidden=false;
      const input=manual.querySelector('textarea');
      input.value=value;
      input.focus();
      input.select();
      status.textContent='Copy the selected text below.';
    }
  }
  get('copy').addEventListener('click',()=>{
    const source=files[active];
    copy(source.slice(source.indexOf('\n---\n')+5).trimStart(),'Instructions and credit copied.');
  });
  get('share').addEventListener('click',()=>{
    const url=new URL(document.querySelector('link[rel="canonical"]').href);
    url.hash=active;
    copy(url.href,'Link copied.');
  });
  get('download').addEventListener('click',()=>{
    const a=document.createElement('a');
    a.download='SKILL.md';
    a.href=URL.createObjectURL(new Blob([files[active]],{type:'text/markdown;charset=utf-8'}));
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  });
  show(location.hash.slice(1));
  get('grid').classList.add('sp-ready');
  get('controls').hidden=false;
})();
"""


def preview(body: str) -> str:
    """Nest the document title and its subheadings below the page's heading."""
    def heading(match):
        level = min(6, int(match[2]) + 2)
        return f"<{match[1]}h{level}>"

    return re.sub(r"<(/?)h([1-6])>", heading, markdown(body))


def build() -> str:
    labels = {item["id"]: item["title"] for item in load_config()["domains"]}
    paths = {p.parent.name.removeprefix("anti-slop-"): p for p in SKILLS_DIR.glob("*/SKILL.md")}
    links, options, articles, files = [], [], [], {}
    order = {domain: i for i, domain in enumerate(labels)}
    for domain in sorted(paths, key=lambda key: (order.get(key, len(order)), key)):
        path = paths[domain]
        raw = path.read_text(encoding="utf-8")
        _, sep, body = raw.partition("\n---\n")
        if not sep or not raw.startswith("---\n"):
            raise ValueError(f"{path} lacks Markdown front matter")
        key = "skill-" + domain
        files[key] = raw
        title = html.escape(labels.get(domain, domain))
        name = html.escape(path.parent.name)
        repo = f"{REPO_URL}/blob/HEAD/skills/{name}"
        words = len(body.split())
        anchor = html.escape(key)
        links.append(f'<a href="#{anchor}">{title}<span>{words}</span></a>')
        options.append(f'<option value="{anchor}">{title} · {words} words</option>')
        articles.append(f"""<article id="{anchor}" aria-label="{title}" data-name="{name}">
<div class="sp-read" id="read-{anchor}" role="region" aria-label="{title} instructions" tabindex="0">{preview(body)}</div>
<div class="sp-foot"><span class="small">{words} words · CC BY 4.0</span>
<button type="button" class="text-action" aria-controls="read-{anchor}" aria-expanded="false" hidden>Expand</button>
<a href="{repo}/SOURCES.md">Sources</a><a href="{repo}/SKILL.md">GitHub</a></div>
</article>""")
    # JSON inside a script is still HTML. A code example must never end the script element.
    payload = json.dumps(files, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return f"""
<div class="sp-grid paper" id="sp-grid">
<div class="sp-mobile"><select class="field" id="sp-pick" aria-label="Choose a skill">{''.join(options)}</select></div>
<div id="sp-controls" hidden>
<div class="sp-actions" role="group" aria-label="Use the selected skill">
<div class="sp-title"><code id="sp-current"></code><div class="small" role="status" id="sp-status"></div></div>
<button class="action" id="sp-copy" type="button"><svg aria-hidden="true" viewBox="0 0 24 24"><rect x="8" y="8" width="13" height="13" rx="2.5"/><path d="M15 5V3H3V15H5"/></svg>Copy Instructions</button>
<button class="secondary" id="sp-download" type="button" aria-label="Download SKILL.md"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 3V16M7 11L12 16L17 11M4 17V21H20V17"/></svg><span>Download<span class="sp-format"> SKILL.md</span></span></button>
<button class="text-action" id="sp-share" type="button"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M9 15L15 9M6 12L4 14A4 4 0 0 0 10 20L13 17M11 7L14 4A4 4 0 0 1 20 10L18 12"/></svg>Copy Link</button>
</div>
<label id="sp-fallback" hidden>Manual copy<textarea class="field" rows="4" readonly></textarea></label>
</div>
<div class="sp-body">
<nav class="sp-entries" aria-label="Skills">
<h2 class="sp-head">Skill<span class="small">Words</span></h2>
{''.join(links)}
</nav>
<div class="sp-pages">
{''.join(articles)}
</div>
</div>
<details class="sp-guide">
<summary>How to use these skills</summary>
<div class="sp-help">
<p><strong>ChatGPT or Claude</strong>Paste the instructions before your task. Keep the credit line.</p>
<p><strong>Codex</strong>Add the instructions to your project’s <code>AGENTS.md</code>. Check for conflicting rules first.</p>
<div><strong>Install all in Claude Code</strong>
<pre><code>/plugin install anti-slop --marketplace Davmunrey/anti-slop-index</code></pre></div>
</div>
</details>
</div>
<script type="application/json" id="sp-files">{payload}</script>
<script>{JS}</script>
"""
