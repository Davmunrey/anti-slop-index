# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The examples shared by the homepage and the offline editor."""
from html import escape
import re

EXAMPLES = {
    "writing": (
        "Writing",
        "In today's fast-paced world, every second counts. It's worth noting that search "
        "now takes 80 ms, down from 420 ms. The result? A seamless experience.",
        "Search now takes 80 ms, down from 420 ms.",
        "Keep the two numbers. They show exactly how much faster search got."),
    "code": (
        "Code",
        "# Loop through the rows\nfor row in rows:\n    print(row.name)",
        "for row in rows:\n    print(row.name)",
        "The loop already tells us what it does. A comment could explain why the order matters."),
    "chat-style": (
        "Chat",
        "Great question! I'd be happy to help.\n\nRun git status to see which files changed.\n\nI hope this helps!",
        "Run git status to see which files changed.",
        "The reader needs one command. Keep the command and what to expect."),
}


def build(scorer, loop):
    controls, panels = [], []
    for i, (domain, (name, draft, edit, note)) in enumerate(EXAMPLES.items()):
        rules = scorer.load_rules(domain)
        report = scorer.score_text(draft, domain, rules)
        after = scorer.score_text(edit, domain, rules)
        spans = []
        for rule in rules["rules"]:
            for match in scorer.find_hits(draft, rule, report["unit"]):
                start, end = match.span()
                while start < end and draft[start] in " \n.,!?:;":
                    start += 1
                spans.append((start, end, rule["id"]))
        # Mark the exact surviving words so they can slide into place as the draft is edited.
        keep = draft.lower().find(edit.lower())
        if keep < 0:
            raise ValueError(f"The {domain} edit must use a passage from its draft")

        def words(text):
            return re.sub(r"\d+ ms\.?|\S+", r"<span>\g<0></span>", escape(text))

        def plain(start, end):
            if start <= keep < end:
                if keep + len(edit) > end:
                    raise ValueError(f"A scored phrase in {domain} crosses the edit")
                return (escape(draft[start:keep]) + '<span class="keep">'
                        + words(draft[keep:keep+len(edit)]) + '</span>'
                        + escape(draft[keep+len(edit):end]))
            return escape(draft[start:end])

        parts, pos = [], 0
        for start, end, rid in sorted(spans):
            if start < pos or start >= end:
                raise ValueError(f"Check overlapping marks in the {domain} example")
            parts.append(plain(pos, start))
            parts.append(f'<del class="cut" data-rule="{rid}">{escape(draft[start:end])}</del>&#8288;{loop}')
            pos = end
        parts.append(plain(pos, len(draft)))
        links = ''.join(f'<a href="review/#{row["id"]}" aria-label="Inspect rule {row["id"]}">'
                        f'{row["id"]}</a>' for row in report["findings"])
        controls.append(f'<button type="button" aria-pressed="{str(i == 0).lower()}" '
                        f'aria-controls="proof-{domain}">{name}</button>')
        tag = 'code' if domain == 'code' else 'span'
        panels.append(f"""
<article id="proof-{domain}" {"" if i == 0 else "hidden"}>
<div class="pages">
<div class="version original">
<h2>Draft <span>{report["size"]} {report["unit"]}</span></h2>
<p class="sample-text"><{tag}>{"".join(parts)}</{tag}></p>
</div>
<div class="version revised">
<h2>Suggested edit <span>{report["size"]} → {after["size"]} {after["unit"]}</span></h2>
<p class="result"><{tag}>{words(edit)}</{tag}></p>
<p class="why">{escape(note)}</p>
</div>
</div>
<div class="tools-row">
<div class="rules"><span>Rules</span>{links}</div>
<div class="links"><a class="try-edit" href="review/#demo-{domain}">Edit Example</a>
<a href="skills/#skill-{domain}">Get {name} Skill</a></div>
</div>
</article>""")
    return f"""
<section class="story" aria-label="See an edit">
<div class="proof">
<div class="toolbar" hidden>
<div class="modes" role="group" aria-label="Example type">{"".join(controls)}</div>
<button type="button" class="advance" aria-pressed="false">
<span>Show Edit</span><svg aria-hidden="true" width="28" height="28" viewBox="0 0 28 28" fill="none">
<circle cx="14" cy="14" r="13" stroke="var(--rule)" stroke-width="1.5"/>
<circle class="trace" cx="14" cy="14" r="13" pathLength="1" transform="rotate(-90 14 14)" stroke="currentColor" stroke-width="1.5"/>
<path d="M14 8v12m-5-5 5 5 5-5" stroke="currentColor" stroke-width="1.6"/></svg>
</button>
</div>
<!-- slop-ignore-start: the marked phrases are test examples -->
{"".join(panels)}
<!-- slop-ignore-end -->
</div>
</section>"""
