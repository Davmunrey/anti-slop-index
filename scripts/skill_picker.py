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
#skills{margin-top:2rem;scroll-margin-top:1.75rem;min-width:0}
#skills .sp-lead{max-width:65ch}
#skills .sp-grid{margin-top:1.5rem;display:grid;align-items:start;gap:1.6rem 3.2%;
grid-template-columns:21% minmax(0,1fr) 22%}
#skills .sp-grid>*{min-width:0;border-top:2px solid var(--ink)}
#skills .sp-head{display:flex;align-items:baseline;gap:1rem;justify-content:space-between;
padding:.6rem 0;border-bottom:1px solid var(--rule);font-size:.875rem;line-height:1.5}
#skills .sp-entries a{display:flex;gap:.45rem;align-items:baseline;min-height:2.85rem;
text-decoration:none;padding:.68rem 0;border-bottom:1px solid var(--rule);font-size:.94rem}
#skills .sp-entries a:hover{text-decoration:underline}
#skills .sp-entries span{margin-left:auto;color:var(--grey);font-size:.84rem;font-variant-numeric:tabular-nums}
#skills .sp-entries a[aria-current]{color:var(--ink);font-weight:650}
#skills .sp-entries a[aria-current] span{color:inherit}
@media(min-width:64.01rem) and (min-height:36rem){
#skills .sp-entries,#skills .sp-tools{position:sticky;top:.9rem}
}
#skills .sp-entries a[aria-current]::before{content:"";width:.44rem;height:.22rem;
border-left:2px solid var(--blue);border-bottom:2px solid var(--blue);transform:translateY(-.22rem) rotate(-45deg)}
#skills .sp-mobile{display:none}
#skills article{scroll-margin-top:10rem}
#skills .sp-head code{font-size:.8rem;overflow-wrap:anywhere}
#skills .sp-read{max-width:70ch;overflow-wrap:anywhere;line-height:1.6;padding:1.1rem .75rem 1rem 0}
#skills .sp-ready .sp-read{height:clamp(20rem,49vh,27rem);overflow:auto;scrollbar-gutter:stable}
#skills .sp-ready article.sp-full .sp-read{height:auto;overflow:visible}
#skills .sp-read h3{margin:0 0 .65rem;font-size:clamp(1.25rem,1rem + .55vw,1.52rem);
line-height:1.2;font-weight:650;letter-spacing:-.02em}
#skills .sp-read h4{margin:1.3rem 0 .5rem;font-size:1rem}
#skills .sp-read ol,#skills .sp-read ul{margin:.5rem 0;padding-left:1.85rem}
#skills .sp-read li{padding-left:.2rem;margin-bottom:.75rem}
#skills .sp-read li::marker{font-size:.86rem;color:var(--grey);font-variant-numeric:tabular-nums}
#skills .sp-read hr{border:0;border-top:1px solid var(--rule);margin:1.25rem 0 .8rem}
#skills .sp-read hr+p{font-size:.875rem;color:var(--grey)}
#skills .sp-foot{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.4rem .8rem;
border-top:1px solid var(--rule);padding:.6rem 0;font-size:.875rem}
#skills .sp-tools{overflow-wrap:anywhere;font-size:.94rem}
#skills button{font:inherit;cursor:pointer;background:var(--paper);color:var(--blue);
text-align:left;border:none;padding:.55rem 0;display:flex;align-items:center;gap:.55rem;min-height:2.65rem}
#skills .sp-foot{align-items:center}
#skills .sp-foot button{min-height:1.75rem;padding:0;text-decoration:underline;text-underline-offset:.18em}
#skills button:hover{text-decoration:underline;text-underline-offset:.18em}
#skills button svg{width:1.15rem;height:1.15rem;fill:none;stroke:currentColor;stroke-width:1.65;
stroke-linecap:round;stroke-linejoin:round;flex:none}
#skills #sp-copy{justify-content:center;text-align:center;padding:.65rem .6rem;width:100%;
background:var(--ink);color:var(--paper);font-weight:600;border-radius:2px;margin:1.1rem 0 .3rem}
#skills .sp-guide{border-top:1px solid var(--rule);margin:.55rem 0 0;padding-top:.85rem;font-size:.88rem}
#skills .sp-guide strong{display:block;font-weight:620}
#skills #sp-status:not(:empty){margin:.35rem 0 .65rem}
#skills #sp-fallback textarea{display:block;width:100%;margin-top:.35rem;resize:vertical;
padding:.4rem;border:1px solid var(--grey);font-size:1rem;color:var(--ink);background:var(--paper)}
#skills details{border-top:1px solid var(--rule);margin-top:.95rem;padding-top:.65rem}
#skills summary{cursor:pointer;font-size:.9rem}
#skills pre{white-space:pre-wrap;overflow-wrap:anywhere}
@media (max-width:64rem){
#skills .sp-grid{grid-template-columns:28% minmax(0,1fr)}
#skills .sp-tools{grid-column:1/-1}
#skills .sp-actions,#skills .sp-guide{display:flex;gap:.6rem 1.4rem;align-items:baseline;flex-wrap:wrap}
#skills #sp-copy{width:auto;padding-inline:1.1rem;margin:.75rem 0 .1rem}
#skills .sp-guide p{margin:0;flex:1 1 11rem}
}
@media (max-width:42rem){
#skills .sp-grid{grid-template-columns:minmax(0,1fr);margin-top:1rem;gap:.9rem}
#skills .sp-ready .sp-entries{display:none}
#skills .sp-ready .sp-mobile{display:block;border:none}
#skills select{width:100%;min-height:2.75rem;padding:.45rem;font:inherit;color:var(--ink);
background:var(--paper);border:1px solid var(--grey);border-radius:2px}
#skills .sp-read{font-size:1rem;padding-right:.3rem}
#skills .sp-ready .sp-read{height:clamp(14rem,37vh,21rem)}
#skills .sp-ready .sp-tools{border:none}
#skills .sp-ready .sp-tools h3{display:none}
#skills .sp-actions{gap:0 1.25rem}
#skills #sp-copy{margin:0;width:100%}
#skills .sp-guide{display:block}
#skills .sp-guide p+p{margin-top:.7rem}
#skills article{scroll-margin-top:13rem}
}
@media print{
#skills .sp-ready .sp-read{height:auto;overflow:visible}
#skills .sp-entries,#skills .sp-tools,#skills .sp-mobile{display:none!important}
#skills .sp-grid{display:block}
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
    });
  }
  get('pick').addEventListener('change',event=>choose(event.target.value));
  window.addEventListener('hashchange',()=>{
    if(location.hash.startsWith('#skill-')||location.hash==='#skills') show(location.hash.slice(1));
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
        articles.append(f"""<article id="{anchor}" aria-label="{title}">
<div class="sp-head"><code>{name}</code><a href="{repo}/SOURCES.md">Sources</a></div>
<div class="sp-read" id="read-{anchor}" role="region" aria-label="{title} instructions" tabindex="0">{preview(body)}</div>
<div class="sp-foot"><span class="small">{words} words · CC BY 4.0</span>
<button type="button" aria-controls="read-{anchor}" aria-expanded="false" hidden>Expand</button>
<a href="{repo}/SKILL.md">GitHub</a></div>
</article>""")
    # JSON inside a script is still HTML. A code example must never end the script element.
    payload = json.dumps(files, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return f"""
<style>{CSS}</style>
<h1>Choose a skill</h1>
<p class="sp-lead">Read the instructions, then copy them into a chat or save the file for your project.</p>
<div class="sp-grid" id="sp-grid">
<nav class="sp-entries" aria-label="Skills">
<div class="sp-head"><strong>Task</strong><span class="small">Words</span></div>
{''.join(links)}
</nav>
<div class="sp-mobile"><select id="sp-pick" aria-label="Choose a skill">{''.join(options)}</select></div>
<div class="sp-pages">
{''.join(articles)}
</div>
<aside class="sp-tools" aria-label="Use the selected skill">
<h3 class="sp-head">Use this skill</h3>
<div id="sp-controls" hidden>
<div class="sp-actions">
<button id="sp-copy" type="button"><svg aria-hidden="true" viewBox="0 0 24 24"><rect x="8" y="8" width="13" height="13" rx="1"/><path d="M15 5V3H3V15H5"/></svg>Copy instructions</button>
<button id="sp-download" type="button"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 3V16M7 11L12 16L17 11M4 17V21H20V17"/></svg>Download SKILL.md</button>
<button id="sp-share" type="button"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M9 15L15 9M6 12L4 14A4 4 0 0 0 10 20L13 17M11 7L14 4A4 4 0 0 1 20 10L18 12"/></svg>Copy skill link</button>
</div>
<div class="small" role="status" id="sp-status"></div>
<label id="sp-fallback" hidden>Manual copy<textarea rows="4" readonly></textarea></label>
</div>
<div class="sp-guide">
<p><strong>ChatGPT or Claude</strong>Paste the instructions before your task. Keep the credit line.</p>
<p><strong>Codex</strong>Add the instructions to your project’s <code>AGENTS.md</code>. Check for conflicting rules first.</p>
</div>
<details><summary>Install all in Claude Code</summary>
<pre><code>/plugin install anti-slop --marketplace Davmunrey/anti-slop-index</code></pre>
</details>
</aside>
</div>
<script type="application/json" id="sp-files">{payload}</script>
<script>{JS}</script>
"""
