# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The examples shared by the homepage and the offline editor."""
import re
from html import escape

from common import REPO_URL, ROOT

SHIPPING = "examples/pr-review/checkout/shipping.ts"


def _shipping_check(manifest, source):
    """Prove the checkout example and its one-character regression without running project code."""
    from scorer import business

    rule = b"totalCents >= thresholdCents"
    inputs = [[4999, 5000], [5000, 5000], [5001, 5000]]
    cases = [(n, c) for n, c in business.parse(manifest).get(SHIPPING, [])
             if c["function"] == "shipsFree" and c["args"] in inputs]
    cases.sort(key=lambda pair: pair[1]["args"])
    if len(cases) != len(inputs) or source.count(rule) != 1:
        raise ValueError("Check the shipping threshold and its three examples.")
    current = {"status": "passed", "findings": []}
    proposed = {"status": "passed", "findings": []}
    business.apply(current, source, cases)
    business.apply(proposed, source.replace(rule, rule.replace(b">=", b">")), cases)
    if (current["status"] != "passed" or proposed.get("examples_checked") != len(cases)
            or [(item["case"], item["rule"]) for item in proposed["findings"]] != [(cases[1][0], "LOGIC001")]):
        raise ValueError("The shipping example must fail only at the threshold after the edit.")
    return cases, proposed["findings"][0]


def checkout():
    """Render a keyboard and touch comparison that also works with JavaScript off."""
    from scorer import business

    cases, issue = _shipping_check((ROOT / business.MANIFEST).read_bytes(), (ROOT / SHIPPING).read_bytes())
    controls, results = [], []
    threshold = cases[1][1]["args"][1] // 100
    for index, (number, case) in enumerate(cases):
        position = ("below", "at", "above")[index]
        total = case["args"][0]
        failed = number == issue["case"]
        current = case["expected"]
        proposed = not current if failed else current
        note = (f'<code>{issue["rule"]}</code> Keep <code>&gt;=</code> so a €{threshold} order ships free.'
                if failed else f'Both rules agree one cent {position} the threshold.')
        controls.append(f'<input type="radio" name="total" id="{position}" value="{total}"'
                        f'{" checked" if failed else ""}><label for="{position}">€{total / 100:.2f}</label>')
        results.append(f"""
<div class="outcome {position}">
<div>Current <code>&gt;=</code><strong>{"Free" if current else "Fee applies"}</strong></div>
<div>Proposed <code>&gt;</code><strong>{"Free" if proposed else "Fee applies"}</strong></div>
<p>{note}</p>
</div>""")
    return f"""
<section class="checkout paper" aria-labelledby="shipping-title">
<div class="example-source">Worked example <a href="{REPO_URL}/blob/main/{SHIPPING}#L{issue["line"]}">shipping.ts:{issue["line"]}</a></div>
<h2 id="shipping-title">Free shipping from €{threshold}</h2>
<p>This shop charges €3.99 below €{threshold}. Removing the equals sign also charges customers at exactly €{threshold}.</p>
<fieldset>
<legend>Choose an order total</legend>
<div class="totals">{"".join(controls)}
<div role="status" aria-atomic="true">{"".join(results)}</div>
</div>
</fieldset>
<a class="reproduce" href="{REPO_URL}/tree/main/examples/pr-review/#check-free-shipping">Run this check</a> · <a class="reproduce" href="console/#shipping">Review in the console</a>
</section>"""


# A rule finds a trigger, not a deletion range. Each demo explicitly marks the
# whole sentence or comment an editor would remove, including its whitespace.
# None marks the passage we keep, verbatim, in both versions.
EDITS = {
    "writing": (
        "Writing",
        (
            ("W007", "In today's fast-paced world, every second counts. "),
            (None, "Search now takes 80 ms, down from 420 ms."),
            ("W006", " It's worth noting that faster searches save users time."),
        ),
        "The two timings show exactly how much faster search is."),
    "code": (
        "Code",
        (
            ("C001", "# Loop through the rows\n"),
            (None, "for row in rows:\n    print(row.name)"),
        ),
        "The loop already says what it does. Keep a comment if it explains why the order matters."),
    "chat-style": (
        "Chat",
        (
            ("R001", "Great question! "),
            ("R002", "I'd be happy to help.\n\n"),
            (None, "Run git status to see which files have changed."),
            ("R002", "\n\nI hope this helps!"),
        ),
        "The command and its purpose answer the question."),
}

EXAMPLES = {
    domain: (name, "".join(text for _, text in fragments),
             "".join(text for rule, text in fragments if rule is None), note)
    for domain, (name, fragments, note) in EDITS.items()
}


def marked_draft(domain, matches, loop):
    """Check that the editorial cuts and the actual scorer hits stay aligned."""
    parts, offset = [], 0
    hits = iter(sorted(matches))
    for rule, text in EDITS[domain][1]:
        end = offset + len(text)
        if rule is None:
            parts.append(f'<span class="keep">{words(text)}</span>')
        else:
            start_hit, end_hit, found = next(hits, (-1, -1, None))
            if found != rule or not offset <= start_hit < end_hit <= end:
                raise ValueError(f"{domain} edit no longer contains its {rule} match")
            # Strike the full sentence, keep its punctuation with it, and
            # include spaces inside <del> so removing it gives an exact edit.
            lead, body, tail = re.fullmatch(r"(\s*)(.+?)(\s*)", text, re.S).groups()
            # Keep the loop on the same line as the last word, even on a narrow phone.
            prefix, space, last = body.rpartition(" ")
            parts.append(f'<del class="cut" data-rule="{rule}">{lead}'
                         f'<span class="stroke">{escape(prefix + space)}</span>'
                         f'<span class="cut-end"><span class="stroke">{escape(last)}</span>'
                         f'{loop}</span>{tail}</del>')
        offset = end
    if next(hits, None) is not None:
        raise ValueError(f"Unaccounted match in {domain} example")
    return "".join(parts)


def words(text):
    return re.sub(r"\d+ ms[.,]?|\S+", r"<span>\g<0></span>", escape(text))


def build(scorer, loop):
    controls, panels = [], []
    for i, (domain, (name, draft, edit, note)) in enumerate(EXAMPLES.items()):
        rules = scorer.load_rules(domain)
        report = scorer.score_text(draft, domain, rules)
        after = scorer.score_text(edit, domain, rules)
        matches = [(match.start(), match.end(), rule["id"]) for rule in rules["rules"]
                   for match in scorer.find_hits(draft, rule, report["unit"])]
        marked = marked_draft(domain, matches, loop)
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
<p class="sample-text"><{tag}>{marked}</{tag}></p>
</div>
<div class="version revised">
<h2>Suggested edit <span>{report["size"]} → {after["size"]} {after["unit"]}</span></h2>
<p class="result"><{tag}>{words(edit)}</{tag}></p>
<p class="why">{escape(note)}</p>
</div>
</div>
<div class="tools-row">
<div class="rules"><span>Matched rules</span>{links}</div>
<div class="links"><a class="try-edit" href="review/#demo-{domain}">Edit Example</a>
<a href="skills/#skill-{domain}">Get {name} Skill</a></div>
</div>
</article>""")
    return f"""
<section class="story" aria-label="See an edit">
<div class="proof paper">
<div class="toolbar" hidden>
<div class="modes segmented" role="group" aria-label="Example type">{"".join(controls)}</div>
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
