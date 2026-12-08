# Second sources for skill lines that had one

Read on 2026-12-08. An audit of the skills found nine lines whose row in `SOURCES.md` named one source, and one line with no row, against the rule that every line needs two independent sources. An agent read the candidates through the GitHub API, without cloning or running anything, and checked independence three ways: the repository's credits, its README and notices, and a side-by-side reading where two texts looked alike. Line numbers refer to each default branch as read that day.

## What changed

| Skill and line | Second source found | Where it says so |
|---|---|---|
| Slides 9: bullets only for parallel items | skthewimp/karthik-data-visualization-skill, anthropics/skills (pptx), Gabberflast/academic-pptx-skill | karthik `karthik-powerpoint-style/claude/SKILL.md` line 107; pptx `skills/pptx/SKILL.md` lines 71, 108 and 187; academic-pptx `content_guidelines.md` lines 87 to 94 |
| Slides 8: one exhibit on a chart slide | karthik, eduardo-de-bastiani/slideshow-skill | karthik `karthik-powerpoint-style/claude/SKILL.md` lines 92 to 98; slideshow `references/direction.md` lines 35 to 38, for text readable from the back |
| Slides 17: editable text | LearnPrompt/humanize-ppt, zarazhangrui/frontend-slides | humanize-ppt `references/qa-failure-modes.en.md` lines 191 to 198; frontend-slides `SKILL.md` line 108 |
| Slides 22: change only what was asked | slideshow-skill, tw93/Kami | slideshow `SKILL.md` lines 13 to 15; Kami `plugins/kami/skills/kami/SKILL.md` lines 198 to 200 |
| Chat style 4: do the work you own | alexgreensh/attention-span, NB-Corp/gpt-with-taste | attention-span `output-styles/attention-kind.md` line 67; gpt-with-taste `dist/codex/main.md` lines 3 and 31 |
| Chat style 15: "done" means checked | obra/superpowers, ehmo/slopkit | superpowers `skills/verification-before-completion/SKILL.md` lines 14 to 33; slopgent `SKILL.md` lines 43 and 47 |
| Chat style 16: state and time | attention-span, slopkit | attention-span line 30; slopgent line 48 |
| Chat style 17: one issue at a time | attention-span | `attention-kind.md` lines 22 and 43. The weakest match: it is written about breadth, not about a second issue |
| Chat style 18: one question, asked last | attention-span, gpt-with-taste | attention-span lines 30 and 31; gpt-with-taste line 19 |
| Chat style 19: stop after three failed fixes | obra/superpowers | `skills/systematic-debugging/SKILL.md` lines 191 to 210 |
| Charts 1: reader, takeaway, placement | karthik | `dataviz-critique/claude/SKILL.md` lines 16 to 20 |
| Charts 3: decide whether to draw | SNL-UCSB/data-visualization-skill | `reference/before_you_plot.md` line 83 |
| Writing 8: lead with the answer | etodanik/deslop, attention-span | deslop `SKILL.md` lines 66 and 92 and `references/patterns.md` lines 29 and 30; attention-span line 20 |

The chat style row for 16 to 19 is now four rows, and the slides row for 17 and 22 is two, because each line has its own sources. slideshow-skill came off line 17: the files read do not state it.

## A line that lost its number

Charts line 17 set a budget of about nine nodes and twelve arrows for a diagram. Its one source is cathrynlavery/diagram-design. tw93/Kami gives the same budget, but its `references/diagrams.md` follows diagram-design's `SKILL.md` closely, section by section, so it is an adaptation and not a second source. archify rejects any node count as a target, and drawio-skill's limit of about fifteen hand-placed nodes is a layout rule. No eval draws a diagram.

The number is gone. The advice to split a figure that carries more than one point has three independent sources: diagram-design line 255, karthik `dataviz-selector/claude/SKILL.md` line 18 and z3tt/dataviz-skills `dataviz-principles/SKILL.md` line 41. It joins line 3.

The same finding touches the notes in [extras.md](extras.md), section 3, which count diagram-design (DD) and Kami (K) as two sources. For diagrams they are one.

## The diagram lines, checked again

Counting diagram-design and Kami's diagram file as one source, the agent read drawio-skill, archify, excalidraw-diagram-skill, FigGenie, karthik, Chartability, misviz and anthropics/skills (frontend-design). None credits or shares wording with diagram-design or Kami. excalidraw and drawio are older than diagram-design. FigGenie's rules come from its own rated set of paper figures.

| Line, new number | What changed | Sources and where |
|---|---|---|
| 17: draw what the source shows | "Draw planned parts dashed" is cut. Only Kami's diagram file says it, at line 553 | archify, drawio-skill |
| 18: accent and node sizes | "Two or three widths" and "a width per node adds noise" were Kami's alone. The line now asks for a few sizes set by importance | diagram-design lines 43 and 164; FigGenie `SKILL.md` line 235; excalidraw `SKILL.md` lines 391 to 395 and 124 |
| 19: connectors | Unchanged. Every clause has a source besides diagram-design | drawio `references/xml-authoring.md` lines 105, 129 and 209 to 225; archify `references/authoring-contract.md` lines 156 to 161 and 219 to 222 |
| 20: short nodes | Unchanged. Credited to Kami, where the wording comes from | Kami `references/diagrams.md` line 105; archify `authoring-contract.md` line 13; FigGenie `references/ai/anti-patterns.md` lines 72 to 78 |
| 21: legend | "A strip at the bottom" was diagram-design's alone, and FigGenie disagrees. Now "clear of the drawing" | drawio `xml-authoring.md` lines 163 to 181; archify `authoring-contract.md` line 42 |
| 22: default layout and look | Cyan glow was diagram-design's alone. Now "a dark ground with one glowing accent, or one monospace face for every label" | karthik `dataviz-critique/claude/SKILL.md` line 57; frontend-design `SKILL.md` lines 38 to 45; FigGenie `references/ai/anti-patterns.md` lines 38 to 44 |
| Old 24: nothing behind hover; totals add up | Cut. Each sentence had diagram-design alone. archify treats progressive disclosure as a goal, and holtzy accepts hover in interactive charts. Line 2 checks the data and line 24 checks the export for anything misleading | none found |

The notes in extras.md, section 3, credited archify for the tell of an automatic layout shipped as it came. archify says to start from automatic layout, so that credit is corrected.

## Not used, and why

- slopkit's structure rules match chat style lines 16, 17 and 19 almost word for word, but its credits say they adapt ayghri/i-have-adhd. Its honesty rules, used above, are its own.
- aaddrick/attention-control derives from i-have-adhd, so it does not count twice.
- theclaymethod/unslop also backs writing line 8, but it has no licence file, so it can be credited and not quoted. deslop was enough.
