# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Bundle the editor, worker and rule data into one page that also works from disk."""
import html
import json
from string import Template

from common import REPO_URL, ROOT
from examples import EXAMPLES
import site_frame
import web_rules
from web_rules import slop_score

SOURCE = ROOT / "scripts" / "review"


def read(name):
    return (SOURCE / name).read_text(encoding="utf-8")


def data_block(value):
    # JSON inside a script element is still parsed as HTML by the browser.
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).replace(
        "<", r"\u003c")


def example_data():
    """Only the hand-edited examples have a revision. Score both versions at build time."""
    samples = {}
    for domain, (_, draft, revision, note) in EXAMPLES.items():
        before = slop_score.score_text(draft, domain)
        after = slop_score.score_text(revision, domain)
        samples[domain] = {
            "draft": draft, "revision": revision, "note": note,
            "comparison": (f'{before["size"]} → {after["size"]} {after["unit"]} · '
                           f'Score {before["score"]:.1f} → {after["score"]:.1f}'),
        }
    return samples


def build(base_css, mark, credit):
    rules = web_rules.bundle()
    languages = sum(area == "writing" or (area.startswith("writing-") and area != "writing-any")
                    for area in rules)
    return Template(read("page.html")).substitute(
        start=site_frame.start("Review a draft · Anti-Slop Index",
                               f"Check writing in {languages} languages, code, interface markup and prompts "
                               "in your browser. Inspect each rule and compare edits offline.",
                               "review", read("page.css"), base_css=base_css, mark=mark),
        intro=site_frame.intro("Review a", "draft.",
                               "Choose an underlined phrase to see the rule. Read the full sentence before making a cut."),
        footer=site_frame.footer(), repo=REPO_URL,
        credit=html.escape(credit), rules=data_block(rules),
        worker=data_block(read("score.js") + "\n" + read("worker.js")),
        app="\n".join([read("labels.js"), "// slop-ignore-start: interactive examples",
                       "const samples = " + data_block(example_data()) + ";", "// slop-ignore-end",
                       read("share.js"), read("editor.js")]))
