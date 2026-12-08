# Sources for anti-slop-dataviz

The skill is written in our own words. These are the projects whose ideas it draws on, read on 2026-12-07. Second sources for lines that had one were read on 2026-12-08 and are listed in [research/second-sources.md](../../research/second-sources.md). The full notes are in [research/other-media.md](../../research/other-media.md) (charts, section A) and [research/extras.md](../../research/extras.md) (diagrams, section 3).

| Rules | Idea | Sources |
|---|---|---|
| 1 | Reader, takeaway, placement | z3tt/dataviz-skills, skthewimp/karthik-data-visualization-skill |
| 2 | Check measure, denominator, population, period and units; no invented data | skthewimp/karthik-data-visualization-skill, tw93/Kami |
| 3 | Decide whether to draw at all; one figure per point, split when it carries more | cathrynlavery/diagram-design, SNL-UCSB/data-visualization-skill, skthewimp/karthik-data-visualization-skill, z3tt/dataviz-skills |
| 4, 5 | No library defaults; data darker than scaffolding | holtzy/dataviz-skills, skthewimp/karthik-data-visualization-skill, larashero3-dotcom/lieflat-charts, SNL-UCSB/data-visualization-skill |
| 6 | Colour with meaning, palette by data type | holtzy/dataviz-skills, z3tt/dataviz-skills, skthewimp/karthik-data-visualization-skill |
| 7 | Zero baseline for bars and areas only | holtzy/dataviz-skills, skthewimp/karthik-data-visualization-skill |
| 8 | Direct labels or a legend, never both | holtzy/dataviz-skills, z3tt/dataviz-skills, felipebasurto/unslop-ui |
| 9 | Title branches on whether the data is fixed | holtzy/dataviz-skills, skthewimp/karthik-data-visualization-skill, felipebasurto/unslop-ui |
| 10 to 16 | Unit and source, one encoding, sorting, no second axis, small multiples, rounding, annotations | holtzy/dataviz-skills, z3tt/dataviz-skills, skthewimp/karthik-data-visualization-skill, larashero3-dotcom/lieflat-charts |
| 17 | Draw what the source shows; mark inference; dashed for planned | tt-a1i/archify, Agents365-ai/drawio-skill, tw93/Kami |
| 18 to 21 | Accent budget, width tiers, connector discipline, short nodes, legend strip | cathrynlavery/diagram-design, tw93/Kami, Agents365-ai/drawio-skill |
| 22, 23 | Default skins and hidden content | cathrynlavery/diagram-design, tw93/Kami |
| 24 to 27 | Export, open, validate, report, offer fixes | holtzy/dataviz-skills, skthewimp/karthik-data-visualization-skill, cathrynlavery/diagram-design, tt-a1i/archify |

## Where the sources disagree, and what we chose

| Topic | What the sources say, and what we chose |
|---|---|
| Titles | Six chart sources want the finding as the title. unslop-ui limits that to fixed data, because a finding on live data goes stale, and karthik says never to manufacture a claim. Rule 9 branches. |
| Zero baseline | Often stated as a blanket rule. karthik restricts it to bars and areas, and so do we. |
| Legends | Direct labels win up to about four series. Above that the sources keep the legend. |
| Dual axes and pies | One corporate style pack ships both. holtzy, z3tt and karthik reject dual axes, and rule 13 follows them. |
| Node budgets | diagram-design sets a budget of about nine nodes, and Kami, whose diagram rules adapt diagram-design's, repeats it. archify sets none. With one independent source for a number, the skill gives none: rule 3 says to split a figure that carries more than one point. |
| Diagram look | archify's default of dark ground, cyan and one monospace font is the first tell in diagram-design and Kami. Their own default of light paper with a serif title is what other sources call the current model default. Rule 22 asks for a reason either way. |

## Evidence worth knowing

- tw93/Kami's diagram file adapts cathrynlavery/diagram-design closely, so for diagrams the two count as one source.
- skthewimp/karthik-data-visualization-skill includes a post-mortem of its own rule growth: general wording does not make a rule general, and louder wording starts an arms race. It keeps a fixed eval page and reverts changes that make it worse.
- cathrynlavery/diagram-design and tt-a1i/archify verify geometry by script. Both stop automatic vision repair after a few rounds, because vision review misses some geometry faults and reports others that are not there. Rule 25 follows that.
- No source offers a blind test showing that readers identify these charts or diagrams as generated. The lists come from practitioners.
- holtzy's caveat list is licensed for non-commercial use. We restated ideas and copied no text.
