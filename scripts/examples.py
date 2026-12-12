# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The examples shared by the homepage and the offline editor."""
from html import escape

EXAMPLES = {
    "writing": (
        "Writing",
        "In today's fast-paced world, every second counts. It's worth noting that our search "
        "page now loads in 80 ms, down from 420 ms. The result? A seamless experience.",
        "The search page now loads in 80 ms, down from 420 ms.",
        "Keep both timings. They tell readers how much faster search got."),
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
        parts, pos = [], 0
        for start, end, rid in sorted(spans):
            if start < pos or start >= end:
                raise ValueError(f"Check overlapping marks in the {domain} example")
            parts.append(escape(draft[pos:start]))
            parts.append(f'<a href="review/#{rid}" aria-label="{escape(draft[start:end])}, '
                         f'rule {rid}"><del class="cut">{escape(draft[start:end])}</del>&#8288;{loop}</a>')
            pos = end
        parts.append(escape(draft[pos:]))
        links = ' '.join(f'<a href="review/#{row["id"]}">{row["id"]}</a>' for row in report["findings"])
        controls.append(f'<button type="button" aria-pressed="{str(i == 0).lower()}" '
                        f'aria-controls="proof-{domain}">{name}</button>')
        tag = 'code' if domain == 'code' else 'span'
        panels.append(f"""
<article id="proof-{domain}" {"" if i == 0 else "hidden"}>
<div class="sample-text"><{tag}>{"".join(parts)}</{tag}></div>
<div class="source-row"><span>{len(spans)} {"match" if len(spans) == 1 else "matches"}</span>{links}</div>
<details class="revision" open>
<summary>Suggested edit <span>{report["size"]} → {after["size"]} {report["unit"]}</span></summary>
<p><{tag}>{escape(edit)}</{tag}></p>
<p class="small">{escape(note)}</p>
</details>
<a class="try-edit" href="review/#demo-{domain}">Edit this example →</a>
</article>""")
    return f"""
<div class="proof">
<div class="modes" role="group" aria-label="Example type" hidden>{"".join(controls)}</div>
<!-- slop-ignore-start: the marked phrases are test examples -->
{"".join(panels)}
<!-- slop-ignore-end -->
</div>"""
