# Anti-slop sources outside prose, UI and code

Research date: 2026-12-07. Stars and licences were read from the GitHub API on that day. Every repo was read through the API only (trees and raw files); nothing was cloned, installed or run. Word counts are approximate (`wc -w` on the raw file). "n/N" after a rule means n of the N sources read in that area contain it. Sources in Chinese, Japanese or Korean were read in the original and paraphrased.

Areas: A charts, B slides, C images, D video and motion, E ecosystem defences, F agent chat style.

Two findings cut across all areas and should shape the whole index:

1. The sources with the best evidence all warn against long ban lists. `karthik-data-visualization-skill` documents six weeks of patching a rule per failing chart (skills grew from about 21,500 to 39,300 words, 16% of commits were reverts) before rolling back. `motionmaxxing` reports that a list of bans produced clean, hollow films and that a house style made eight brands look like one reel. `genjutsu` refuses to name replacements because a replacement becomes the next default. `awesome-claude-output-styles` keeps its list of tells out of its prompts because models reproduce tokens that a ban mentions.
2. Licences block several of the most rigorous sources: `jinba-consulting-pptx-skill` and `lieflat-charts` are PolyForm Noncommercial, `guizang-ppt-skill`, `peakoss/anti-slop` and `attention-span` are AGPL-3.0, and the best chart caveat list (`holtzy`) is CC BY-NC inside an MIT repo. Rules distilled from them must be restated in our own words, not copied.

---

## A. Charts and data visualization

### A1. Repos

| Repo | Stars | Licence | Format | Core rules size | Evidence it works | Verdict | Index? |
|---|---|---|---|---|---|---|---|
| holtzy/dataviz-skills | 214 | MIT; `roast-my-chart/references/caveats.md` is CC BY-NC 4.0 | Skill pack (d3, ggplot2, matplotlib, project setup, chart review, inspiration) | matplotlib skill ~2,500 w; review skill ~725 w + caveats ~9,460 w (61 caveats) | Partial: CI test workflow, but it covers the inspiration script, not chart output | Best chart source. Each caveat has "look for / why / fix / fine when". Written by known dataviz authors. Newsletter link is a mild funnel | Yes |
| skthewimp/karthik-data-visualization-skill | 54 | MIT | Pack of 18 skills for Codex and Claude + optional 2-tool MCP server | main ~2,290 w; critique ~1,170; selector ~1,650; colour ~1,700; annotations ~2,220; slide style ~1,030 | Yes: MCP tests, an eval skill, a fixed eval page with "worse means revert", and a public post-mortem (`docs/what-not-to-do.md`) | Strong rules plus the most honest account of overcorrection found in any area | Yes |
| z3tt/dataviz-skills | 19 | MIT | Skill pack (principles, chart review, typography, web dataviz, ggplot2) | principles ~1,340 w; review ~930 w + caveats ~5,700 w | Partial: lint workflow and a structure checker only | Compact principles by a respected practitioner. Caveat list is a credited condensation of holtzy. Ships the author's own palette and fonts | Yes |
| felipebasurto/unslop-ui (chart rules U4, U11–U16, U23) | 1,115 | MIT | Skill with numbered tells | ~3,430 w | Yes: `evals/expect.json`, fixtures, runner, CI, before/after Chart.js example | The only source that targets AI-specific chart tells (chart-type titles, reading-instruction subtitles, saying it twice). Primary owner is the UI area | Yes (chart part) |
| SNL-UCSB/data-visualization-skill | 5 | MIT | Skill for research-paper figures | ~7,080 w + presentation gate ~3,700 w | Partial: the gate lists runnable audit commands (render PDF, check fonts, greps) | Thorough for LaTeX papers, heavy elsewhere. Source of the "no title inside the figure" rule | Yes, as academic niche |
| larashero3-dotcom/lieflat-charts | 7,088 | PolyForm Noncommercial 1.0.0 (API shows NOASSERTION) | Skill + HTML template galleries + validator | SKILL 39.5 KB, Chinese | Partial: `validate.mjs` checks repo integrity, bans `Math.random`, flags off-palette colours | Good taste rules, but it is a funnel: the public set is a subset of a paid collection and the skill tells the agent to mention the commercial licence | No (reference only; non-commercial) |
| atlassian-labs/data-visualization-skill | 8 | Apache-2.0 | Skill with Plotly preamble | ~1,750 w + patterns file 23 KB | Yes: pytest runs every pattern | A corporate house style with good tests, not an anti-slop source. Includes dual-axis and pie patterns others ban | No |
| gongnyang/gongnangi-chart-skill | 77 | MIT | Skill (Korean) for consulting-style HTML charts and card news | ~1,750 w | No tests; describes a render-and-inspect loop | House style. Its top rule (fill the canvas, no more than 20% empty) pushes toward clutter | No |

Search hits not read (too small or off-topic): indi256s/dataviz-skill (4), young-lillo/data-visualization-skills (11), jiannanya/snow-d3 (15), Starry-cz/academic-data-visualization (4).

### A2. Tells and rules (N = 8)

| # | Tell or rule | Sources | Check |
|---|---|---|---|
| 1 | Colour without meaning: one colour per bar in a single series, rainbow maps, more than about 6 categorical hues | holtzy, z3tt, karthik, lieflat, atlassian, SNL-UCSB, gongnangi (7/8) | CHECKABLE. Count distinct hues among series colours; flag `jet`, `rainbow`, `hsv`, `turbo` colormaps; flag a per-bar colour list on one series |
| 2 | Title names the chart type or only the topic ("Line chart of…", "Sales over time") | holtzy, z3tt, karthik, lieflat, gongnangi, unslop-ui (6/8); atlassian and SNL-UCSB dissent, see A4 | Partly CHECKABLE. Regex on title for `chart`, `graph`, `plot`, `over time`, `X vs Y`. Whether a title is a real finding is JUDGEMENT |
| 3 | Scaffolding louder than data: frame box, four spines, dark or thick gridlines, minor ticks, plot background | holtzy, karthik, unslop-ui, lieflat, gongnangi, SNL-UCSB (6/8) | CHECKABLE. matplotlib: top/right spines visible, `grid` linewidth above 1 or colour darker than about `#bbb`. Plotly: `showline` + `mirror`, non-white `plot_bgcolor`. Chart.js: grid `lineWidth` above 1, `borderWidth` on chart area |
| 4 | No highlight: every series equally saturated instead of grey context plus one or two accents | holtzy, z3tt, karthik, lieflat, atlassian, gongnangi (6/8) | Partly CHECKABLE. Count saturated colours (HSL saturation above about 40%); more than 2–3 is a warning |
| 5 | Missing source, unit or time frame | holtzy, z3tt, karthik, lieflat, gongnangi, atlassian (6/8) | CHECKABLE. No footer text containing "Source"; axis or title without unit; no period in title or subtitle |
| 6 | Library defaults shipped untouched | holtzy, karthik, lieflat, atlassian, SNL-UCSB (5/8) | CHECKABLE. matplotlib default cycle (`#1f77b4`, `tab:` names) with no `rcParams` or style call; bare `sns.set_theme()`; Plotly default colorway (`#636EFA`); Chart.js with no colours set |
| 7 | 3D, shadows, glow, gradient fills, glass effects | holtzy, z3tt, lieflat, unslop-ui, karthik (5/8) | CHECKABLE. `projection='3d'`, `Bar3d`, `shadowBlur`, CSS `box-shadow`, `drop-shadow`, gradient fills on marks |
| 8 | Colour-blind-unsafe or low-contrast encoding; hue as the only carrier | holtzy, z3tt, karthik, atlassian, SNL-UCSB (5/8) | CHECKABLE. Contrast ratio of marks against background (3:1) and text (4.5:1); simulate deuteranopia and measure distance between series colours; convert to greyscale |
| 9 | Text too small at final size, rotated tick labels | holtzy, lieflat, SNL-UCSB, gongnangi, karthik (5/8) | CHECKABLE. Font size at export width below a floor; `rotation=45/90` on tick labels; OCR on the rendered file |
| 10 | Chart never rendered and inspected before delivery | holtzy, karthik, gongnangi, SNL-UCSB, lieflat (5/8) | CHECKABLE as process: a rendered file exists and was opened |
| 11 | Legend where direct labels would work | holtzy, z3tt, karthik, unslop-ui (4/8) | CHECKABLE. Legend enabled with 4 or fewer series and no text annotations at line ends |
| 12 | Truncated or broken axis on bars and areas | holtzy, z3tt, karthik, lieflat (4/8) | CHECKABLE. Bar or area chart with `set_ylim(bottom>0)`, Plotly `range[0] > 0`, Chart.js `beginAtZero: false` |
| 13 | Saying it twice: legend plus labels plus axis title, data labels on every point, KPI with arrow, percent, word and sentence | unslop-ui, karthik, holtzy, z3tt (4/8) | CHECKABLE. Data-label plugin on all points; legend and direct labels both present; axis title "Year" on a year axis |
| 14 | Wrong palette type for the data (qualitative for magnitude, no neutral midpoint on diverging) | holtzy, z3tt, karthik, lieflat (4/8) | Partly CHECKABLE from the colormap name and the data type |
| 15 | Spaghetti: too many lines in one panel | holtzy, z3tt, atlassian, karthik (4/8) | CHECKABLE. More than about 6 line series on one axes with no highlight |
| 16 | Dual y-axis | holtzy, z3tt, karthik (3/8); atlassian ships it as a pattern | CHECKABLE. `twinx()`, `secondary_y=True`, `yaxis2`, two y scales in Chart.js |
| 17 | Pie, donut or radial chart beyond 2–3 parts | holtzy, z3tt, karthik (3/8); atlassian allows up to 5 | CHECKABLE. Pie with more than N slices |
| 18 | Unsorted categories (alphabetical by accident) | holtzy, z3tt, karthik (3/8) | CHECKABLE. Nominal bar chart whose values are not monotonic |
| 19 | Inconsistent scales or colour mapping across panels | holtzy, z3tt, karthik (3/8) | CHECKABLE. Same metric on subplots without shared axis; same category with different colours |
| 20 | False precision in labels | holtzy, karthik, atlassian (3/8) | CHECKABLE. Labels with more than 2 decimals or raw floats |
| 21 | Invented or random demo data, manufactured highlight or claim | lieflat, karthik, unslop-ui (3/8) | Partly CHECKABLE. `Math.random` or unseeded `np.random` feeding the chart. Whether a highlight is earned is JUDGEMENT |
| 22 | Reading-instruction subtitles and "this chart shows" captions | unslop-ui, karthik (2/8) | CHECKABLE. Regex on subtitle and caption: `each bar represents`, `hover`, `this chart shows` |
| 23 | Bubble size mapped to radius instead of area | holtzy, lieflat (2/8) | Partly CHECKABLE in code review |
| 24 | Emoji in chart titles | unslop-ui (1/8; also two slide sources) | CHECKABLE. Emoji code points in title strings |
| 25 | Row of equal-weight stat cards | unslop-ui (1/8, report-only) | JUDGEMENT |

### A3. What the best sources tell the agent to do

- Ask three things before drawing: who reads it, what they should take away, where it will appear (z3tt). karthik adds a semantic check of measure, denominator, population, period and units.
- Build in this order: data marks, direct labels, annotations, and grid and axes last (karthik). Then erase anything whose removal loses no information.
- Put grey on context and one accent on the point. Keep a stable category-to-colour mapping across charts (holtzy, karthik).
- Give the chart four text parts: title, a quieter subtitle with scope and period, the chart, a source line (lieflat, holtzy).
- Write 2–3 annotations that say why a point matters, not what the value is (karthik).
- Prefer small multiples with shared scales over one crowded panel (holtzy, z3tt, atlassian).
- Put taste in a theme or `rcParams` block applied once, not in per-chart instructions (karthik post-mortem, SNL-UCSB).
- Render the exported file at final size and look at it. Review in severity order: misleading, hard to read, polish (holtzy). State what could not be checked.
- In a review, flag a caveat only when its "look for" matches and its "fine when" exception does not; offer fixes, never apply them unasked (holtzy, z3tt).

### A4. Contradictions and warnings

- **Titles.** Six sources want the finding as the title. unslop-ui limits that to fixed data: a chart on live data keeps a neutral metric title because a finding goes stale. karthik says never to manufacture a claim and to fall back to a question or plain measure. SNL-UCSB bans any title inside the figure for papers, because the caption is the title. atlassian prescribes a centred descriptive title. A safe rule has to branch on context.
- **Dual axes and pies.** atlassian ships a bar-plus-line dual-axis pattern and allows pies up to five slices; holtzy, z3tt and karthik reject dual axes and restrict pies to 2–3 parts.
- **Zero baseline.** Required for bars and areas only. karthik explicitly says position encodings (lines, dots) should fit the data and a percent axis need not run 0–100. A blanket "start at zero" rule is an overcorrection.
- **Whitespace.** gongnangi says fill the canvas; every other source says remove ink.
- **House styles.** lieflat, atlassian, z3tt, SNL-UCSB and gongnangi each hard-code a palette and fonts. Following one of them replaces the library default with another default.
- **Legends.** Direct labels are preferred up to about 4 series; above that unslop-ui and z3tt keep the legend. "Never use a legend" is wrong.
- **Rule inflation.** karthik's post-mortem lessons: a failing chart is a test case, not a specification; general wording does not make a rule general; adding gates around a weak model does not fix it; louder wording ("mandatory", bold, duplication) is an arms race; keep a fixed eval page and revert any change that makes it worse.
- **Licence.** holtzy's caveat list is CC BY-NC. z3tt's condensed version is under MIT with credit; whether that relicensing is valid is not for us to judge. Restate, do not copy.

### A5. Proposed rules to keep (charts)

1. Render the chart at its final size and look at it before delivering; fix what you see.
2. Do not ship library defaults: set the palette, drop the top and right spines, lighten the grid.
3. Make the data the darkest thing on the chart: hairline grid, no frame, no plot background, no 3D, shadow, glow or gradient.
4. Colour must mean something: grey for context, one or two accents, at most about six categorical hues, never rainbow.
5. Bars and areas start at zero and are never broken; if the range is the problem, use dots, a log scale or a second panel.
6. With four or fewer series, label the marks directly and remove the legend. Never show both.
7. Title: state the finding when the data is fixed and supports it; otherwise name metric, scope and period. Never name the chart type. Never invent a finding.
8. Encode each quantity once. No labels on every point, no axis title the ticks already explain, no "this chart shows" subtitle.
9. Always show unit, period and source.
10. Sort categories by value unless they have a natural order.
11. Choose the palette by data type (sequential, diverging, qualitative) and check contrast and colour-blind safety.
12. No dual y-axes; use two aligned panels or an index.
13. Too many lines: highlight one and grey the rest, or use small multiples with shared scales.
14. Round labels to the precision the reader needs; keep text horizontal and legible at export size.
15. Use real or deterministic data, and add a new rule to your own guide only with a failing example and a fixed eval set that it does not make worse.

---

## B. Slides and presentations

### B1. Repos

| Repo | Stars | Licence | Format | Core rules size | Evidence it works | Verdict | Index? |
|---|---|---|---|---|---|---|---|
| zarazhangrui/frontend-slides | 34,020 | MIT | Skill for HTML decks + style presets | ~4,150 w + presets ~1,100 w | None found in the tree (no tests or evals) | Most popular. Embeds an explicit avoid-AI-slop paragraph, density modes, split-instead-of-shrink, screenshot checks. Its presets push decorative gradients | Yes |
| anthropics/skills → `skills/pptx` | 205,463 (whole repo) | Apache-2.0 in the skill's own `LICENSE.txt`; no repo-level licence file | Skill + scripts | ~4,330 w | Partial: `validate.py`, thumbnail rendering, placeholder grep | The clearest list of AI-slide tells in English (accent lines under titles, colour bars, default blue, cream backgrounds). Also recommends icons in coloured circles, which others call a tell | Yes |
| eduardo-de-bastiani/slideshow-skill | 43 | MIT | Skill for single-file HTML decks | ~1,970 w + direction ~1,410 w | None | Best-written small skill. Almost entirely positive phrasing; credits Taste Skill and Unslop. Created 2026-12-02, so untested by time | Yes |
| LearnPrompt/humanize-ppt | 1,009 | MIT (LICENSE text is truncated; API shows NOASSERTION) | Outline director + deck checkup skill | ~2,120 w + QA failure modes ~2,620 w | Partial: implemented static checks for HTML and PPTX, a 3-round cap, and a section on what the scan cannot catch | Useful as the outline and QA layer on top of a renderer. Complex; depends on other skills | Yes |
| Gabberflast/academic-pptx-skill | 1,814 | MIT | Skill | ~1,150 w + content guidelines ~2,000 w | None | Solid academic-talk rules: action titles, ghost-deck test, one exhibit per slide, font floors | Yes (academic) |
| skthewimp → `karthik-powerpoint-style` | (54) | MIT | Skill | ~1,030 w | None for slides | Short and sharp; the only source that bans crafted aphorism titles | Yes (with the chart pack) |
| carnot-tech/jinba-consulting-pptx-skill | 1,688 | PolyForm Noncommercial 1.0.0; older versions MIT at tag `last-mit` | Skill + deck and layout linters (Japanese) | slide rules 145 KB, digest 22 KB, AI-smell lexicon 7.4 KB | Yes: `check_deck.py` (80 KB), `check_layout.mjs` (80 KB), tests (116 KB) | The most rigorous slide source and the only one with a tested linter. Commercial use, including internal business slides, needs a paid licence | No (reference only; licence) |
| op7418/guizang-ppt-skill | 31,021 | AGPL-3.0 | Skill + Playwright validator (Chinese) | SKILL 44 KB, checklist 37 KB | Yes: validator measures overflow and whitespace after render | Strong checklist tied to two house templates. AGPL, Chinese, sponsor links | Maybe (note licence and language) |
| patrick-fu/frontend-harness-slides | 47 | MIT | Skill | ~1,570 w | Partial: 16 markdown evals (expected-output checklists) | Small engineering harness for HTML decks with a final copy check | Maybe |
| lewislulu/html-ppt-skill | 9,362 | MIT | Template library (24 themes, 31 layouts) | n/a | None | A template pack, not an anti-slop source | No |
| archlizheng/frontend-slides-editable | 576 | MIT | Fork-style derivative of frontend-slides + editor | same text | Validation scripts | Derivative | No |
| Binaryify/open-kimi-ppt-skill | 1,595 | none | Emptied | n/a | n/a | Repo now holds only a README saying content was removed for copyright reasons. Copies exist (acnlie 280, jinwyp 186); do not list any | No |

Large repos not read in depth because they are renderers or template packs rather than rule sources: hugohe3/ppt-master (83,032, MIT), chuspeeism/dashi-ppt-skill (11,616, AGPL-3.0), ningzimu/codex-ppt-skill (8,428), op7418/NanoBanana-PPT-Skills (3,411), GordenSun/GordenSuperPPTSkills (2,356), hanlulong/econ-slides-skill (37).

### B2. Tells and rules (N = 10: frontend-slides, Anthropic pptx, slideshow-skill, humanize-ppt, academic-pptx, karthik, jinba, guizang, frontend-harness-slides, html-ppt-skill)

| # | Tell or rule | Sources | Check |
|---|---|---|---|
| 1 | Same layout on every slide | pptx, humanize-ppt, jinba, slideshow, guizang, html-ppt, frontend-slides (7/10) | CHECKABLE. Signature per slide (layout name plus rounded shape boxes, or DOM class signature); flag 3 identical in a row or under 60% unique |
| 2 | More than one message, or too much text, per slide | pptx, jinba, slideshow, academic, karthik, frontend-slides, humanize-ppt (7/10) | CHECKABLE. Words per slide (above about 40 for a talk), more than 5 bullets, more than one chart |
| 3 | Overflow, overlap, clipped text | pptx, frontend-slides, guizang, humanize-ppt, jinba, frontend-harness (6/10) | CHECKABLE. HTML: `scrollWidth > clientWidth` and box intersection in Playwright. PPTX: shape bounds outside slide; render and compare |
| 4 | Topic-label titles ("Overview", "Market") instead of the message | academic, jinba, karthik, pptx, frontend-harness, humanize-ppt (6/10) | Partly CHECKABLE. Title with no verb, 2 words or fewer, or from a stock list; reading titles in order should give the storyline (JUDGEMENT) |
| 5 | Placeholder or workflow residue on slides: lorem ipsum, TODO, "Option A", template names, presenter-only notes, framework labels as headings, chatbot phrases | humanize-ppt, pptx, frontend-slides, html-ppt, jinba, frontend-harness (6/10) | CHECKABLE. Grep `lorem`, `TODO`, `TBD`, `xxx`, `[insert`, `As an AI`, `Option A`, `Situation/Complication/Resolution` |
| 6 | Decoration without meaning: accent line under the title, colour bars, side stripes on cards, ornamental dividers, thick borders or shadows on images | pptx, jinba, karthik, slideshow, guizang (5/10) | CHECKABLE. PPTX: line or thin rectangle (aspect above 20:1) directly under the title box or spanning an edge. HTML: `border-left: Npx solid` on cards, `::after` underline on headings |
| 7 | Shrinking text to fit; body below a floor | pptx (14 pt), frontend-slides (split instead), academic (20 pt), slideshow (4/10) | CHECKABLE. Minimum run size; autofit flags in PPTX |
| 8 | Charts on slides with no stated takeaway or with unreadable axis text | academic, jinba, pptx, karthik (4/10) | Partly CHECKABLE. Chart slide with no annotation text; axis font below 16 pt |
| 9 | Claims stronger than the evidence, invented figures, no source on the slide | slideshow, jinba, frontend-harness, academic (4/10) | JUDGEMENT. A check can flag numbers with no source line |
| 10 | Tool-default fonts (Inter, Roboto, Arial, system UI, Aptos) or more than two families | frontend-slides, frontend-harness, pptx, jinba (4/10); karthik and slideshow dissent, see B4 | CHECKABLE. Font-family values; count of families and weights |
| 11 | Colour clichés: purple gradient on white, default blue, cream or beige background, traffic-light tables | frontend-slides, pptx, jinba (3/10) | CHECKABLE. Hex match against a short list; gradient with indigo or violet stops |
| 12 | Emoji as icons, emoji-led headings | guizang, jinba, karthik (3/10) | CHECKABLE. Emoji code points in text runs |
| 13 | Interface chrome on slides: nav buttons, counters, progress bars, pills, fake "LIVE" labels, header repeating the kicker | slideshow, frontend-harness, guizang (3/10) | CHECKABLE. DOM elements for nav and progress; identical text repeated in header and kicker |
| 14 | Kicker above and lead line below a title that restate it; "Label: text" titles | jinba, guizang, karthik (3/10) | Partly CHECKABLE. Small tracked uppercase element before the heading; text similarity between title and subtitle |
| 15 | Slogan titles: "X, not Y", rule of three, counts ("3 reasons"), dash-joined clauses | karthik, jinba, frontend-harness (3/10) | CHECKABLE. Regex for `not just`, `, not `, digit plus noun, three comma-separated one-word items |
| 16 | Uniform emphasis: everything bold or coloured; both sides of a comparison highlighted | slideshow, jinba, karthik (3/10) | Partly CHECKABLE. Share of bold runs; count of accent-coloured shapes per slide |
| 17 | Low contrast text | pptx, humanize-ppt, jinba (3/10) | CHECKABLE. Contrast ratio below 3:1 for large text, 4.5:1 for body |
| 18 | Centred body text; title position drifting between slides | pptx, guizang (2/10) | CHECKABLE. Paragraph alignment; title box coordinates |
| 19 | "Key point" band or takeaway box at the bottom of every slide; floating boxes; arrows with no meaning; borders on filled boxes | jinba (1/10) | Partly CHECKABLE. Repeated bottom shape on most slides |
| 20 | Flattened image-only slides, missing speaker notes, invalid package | humanize-ppt (1/10) | CHECKABLE from the OOXML package |
| 21 | Generated images that contain slide furniture or text | guizang (1/10) | JUDGEMENT (vision check) |
| 22 | Full stop at the end of a title | pptx (1/10) | CHECKABLE |

### B3. What the best sources tell the agent to do

- Write a one-sentence claim for each slide before any design (karthik). Plan the audience's state before and after the talk (humanize-ppt).
- Decide the reading mode first: speaker-led (one idea, 1–3 bullets) or read-alone (denser), and hold it (frontend-slides, pptx).
- Make titles carry the argument so that reading only the titles tells the story (academic "ghost deck" test, jinba).
- One dominant element per slide; size text for the farthest seat (slideshow).
- Design the deck as a sequence, then review thumbnails for interchangeable compositions and repeated dividers (slideshow, pptx).
- When content does not fit, split the slide (frontend-slides).
- Put one exhibit on a chart slide, annotate the finding, place interpretation next to it, and rebuild paper figures with larger labels (academic).
- Show two or three visual directions as real previews instead of describing them (frontend-slides).
- Render to images and check overflow, overlap, margins and contrast; cap automatic repair rounds and hand over to a human after that (pptx, humanize-ppt, guizang).
- Fill and frame a shape only when you could state its meaning in a legend (jinba).
- Edit surgically when asked for a change (slideshow).

### B4. Contradictions and warnings

- **Fonts.** frontend-slides says avoid Inter, Roboto, Arial and system fonts and never use system fonts, and notes that models then converge on Space Grotesk. slideshow-skill wants system or embedded fonts so the file works offline. karthik prefers Aptos, Arial or Helvetica. Anthropic's pptx skill says never default to Aptos and lists Arial and Calibri as safe. The common ground is "choose on purpose and use at most two families", not a banned list.
- **Icons and visuals.** The pptx skill says every slide needs a visual element and suggests icons in coloured circles. karthik bans icons, stock art and ornamental dividers. unslop-ui and jinba treat icon-in-tinted-shape and emoji headings as AI tells.
- **Titles.** Academic and consulting sources want full-sentence action titles. karthik allows plain concept labels or questions and rejects crafted aphorisms; it says a title that could be a social-media caption is wrong. An "always write a punchy takeaway" rule produces exactly the slogan titles karthik and jinba ban.
- **Whitespace.** jinba requires the body to be at least 70% filled (but forbids filling with bands). karthik and slideshow want generous whitespace. guizang warns to restore spacing rather than over-correct overflow. In video, motionmaxxing calls a small card on an empty ground a tell. The shared point: enlarge the content that carries the message; do not pad with decoration and do not strand a small block.
- **Atmosphere.** frontend-slides encourages layered gradients and a distinctive theme; karthik, lieflat and jinba want white backgrounds and no gradients. Which is right depends on the occasion (stage keynote versus business review).
- **Sandwich structure.** pptx suggests dark title and closing slides around light content; guizang says not to keep the whole deck light. Harmless, but applied every time it becomes a recognisable template.
- **Licence and language.** The only tested linter (jinba) cannot be used commercially and is in Japanese. Its rule ideas can be restated; its code and text cannot be reused.

### B5. Proposed rules to keep (slides)

1. One message per slide. Write the claim in a sentence before designing.
2. The title states that message in plain words; titles read in order tell the story. No slogans, no "3 reasons", no topic-only labels except on section dividers.
3. Let content choose the layout. Never use the same composition three slides in a row; keep the title in the same place.
4. If it does not fit, split the slide. Never shrink body text below 14 pt (20 pt for a talk).
5. Render every slide to an image and check overflow, overlap, margins and contrast before delivering.
6. No decoration without meaning: no accent line under titles, no colour bars or side stripes, no ornamental dividers, no takeaway band on every slide.
7. No interface chrome: no nav buttons, counters, progress bars, pills or fake status labels.
8. No emoji as icons and no row of icons in tinted circles; use an image, chart or diagram only when it carries information.
9. Choose fonts and colours on purpose: at most two families and one accent, and not the tool's defaults (default blue, purple gradient, cream).
10. Nothing from the workflow appears on a slide: no placeholders, option labels, framework names or notes to the presenter.
11. Decide speaker-led or read-alone first, and keep that density throughout.
12. A chart slide has one exhibit, one annotated takeaway, direct labels and axis text readable from the back.
13. Emphasis is scarce: one highlighted element per slide.
14. Do not state more than the evidence supports; cite the source on the slide; never invent a figure.
15. Keep text editable (no image-only slides) and enlarge what matters rather than padding empty space with decoration.

---

## C. Images

This area is thin. No repo was found that catalogues the tells of AI-generated images for reviewers, and nothing has automated tests of image quality. What exists is a handful of small prompt-side skills (two of the four useful ones are in Chinese, and one of those is a credited derivative) and one critic-agent pattern. Most "image skill" repos are prompt libraries or wrappers around a generation API. Image detectors are covered under E.

### C1. Repos

| Repo | Stars | Licence | Format | Core rules size | Evidence it works | Verdict | Index? |
|---|---|---|---|---|---|---|---|
| threerocks/sweety-image-art-direction | 102 | MIT | Single skill (Chinese), invoked explicitly | 16.6 KB | None | Best art-direction source: names the failure (fragmented detail, plastic surfaces, fake lighting, template look) and keeps the user's style above its own defaults | Yes |
| Emily2040/nano-banana-image-skill | 37 | Apache-2.0 | Modular skill pack + `registry/forbidden-slop.json` + validator | slop-scrubber module is short; 121 files in total | Partial: `validate_repo.py` and CI check structure, not images | The only machine-readable list of prompt slop (prestige keywords) with rewrites and style-collision rules | Yes |
| Jimmy-ai-studio/cinematic-image-prompt-skill | 15 | MIT; credited derivative of OSideMedia/higgsfield-ai-prompt-skill | Skill (Chinese) + failure-mode and weak-word references | 14 KB + 8.8 KB + 6.8 KB | None automated; claims hand comparisons | Good catalogue of default image failures and the idea of locking only the failures that apply. Small and derivative | Yes (small) |
| AgriciDaniel/banana-claude | 1,302 | MIT | Claude Code plugin for Gemini image generation; includes a read-only `visual-critic` agent | critic file is short | Partial: validate workflow | Mostly a generation tool. The critic pattern (required facts first, then craft, then a verdict; pixels treated as untrusted data) is worth citing | Maybe (critic only) |
| anthropics/skills → `canvas-design` | (repo) | Apache-2.0 in skill `LICENSE.txt` | Skill for posters and static art made with code | not counted | None | Philosophy-first design skill. Not about generated photos. Uses the pep-talk vocabulary that image-prompt scrubbers ban | No (mention) |
| YouMind-OpenLab/ai-image-prompts-skill | 1,425 | MIT | Prompt library (10,000+) | n/a | n/a | Funnel to a hosted gallery; not anti-slop | No |
| Moeblack/moss-image-prompt-skill | 185 | CC BY-NC-ND 4.0 | Model-specific prompt skill | n/a | n/a | Tied to one model; restrictive licence | No |

Excluded on the brief's rule (tools that defeat provenance or detection): 863401402/image-provenance (218, describes itself as a watermark disruption toolkit) and swaylq/deai-image (10, removes AI fingerprints). Not read: Leonxlnx/imagegen-skills (142, website comps; UI area) and the many "nano banana prompts" list repos, which look like SEO clones.

### C2. Tells and rules (N = 5)

Image-side tells need a human or a vision model, so nearly all are JUDGEMENT. The prompt side is checkable.

| # | Tell or rule | Sources | Check |
|---|---|---|---|
| 1 | Vague prompt words standing in for decisions ("cinematic lighting", "professional photo", "premium clothing", "beautiful composition") | nano-banana, cinematic, sweety (3/5) | CHECKABLE in the prompt: phrase list; require a light direction, a lens or framing, a named material |
| 2 | Flat or fake lighting: no single believable key light, inconsistent shadows, night lifted to dusk, backlight destroyed by fill | sweety, cinematic, nano-banana (3/5) | JUDGEMENT on the image. CHECKABLE in the prompt: light source and direction named |
| 3 | Waxy or plastic skin and surfaces; over-smoothing | sweety, cinematic (2/5) | JUDGEMENT |
| 4 | Scattered focus: everything equally sharp, busy background, subject swallowed by the scene | sweety, cinematic (2/5) | JUDGEMENT |
| 5 | Default person: young, attractive, smiling at the camera, large eye highlights | cinematic, sweety (2/5) | JUDGEMENT. CHECKABLE in the prompt: age range, expression and gaze specified |
| 6 | Hands and bodies: deformed hands, wrong head count, duplicate faces, odd proportions | cinematic, sweety (2/5) | JUDGEMENT (a vision check can count people) |
| 7 | Weightless objects: things float, nothing touches or deforms | sweety, cinematic (2/5) | JUDGEMENT |
| 8 | Stock effects: neon, glass panels, fake HDR, over-sharpening, colliding style stacks (for example manga plus photoreal plus 3D render) | sweety, nano-banana (2/5) | CHECKABLE in the prompt: collision pairs from the registry |
| 9 | Generic result with no visible idea | banana-claude critic, canvas-design (2/5) | JUDGEMENT |
| 10 | Prestige keywords in prompts: "masterpiece", "best quality", "award-winning", "trending on…", "8k", "ultra detailed", stacked render-engine names | nano-banana (1/5) | CHECKABLE. Exact string match from the registry file |
| 11 | Default centred symmetry, horizon in the middle | cinematic (1/5) | JUDGEMENT (a rough check is possible on subject position) |
| 12 | Conflicting reference images averaged into mush | sweety (1/5) | CHECKABLE in the prompt: each reference has one stated role |
| 13 | "Hand-drawn" that is a photo with a paper texture | sweety (1/5) | JUDGEMENT |
| 14 | Huge universal negative prompt | nano-banana (1/5) | CHECKABLE. Negative prompt length |

### C3. What the best sources tell the agent to do

- Separate what must be kept (identity, product, style the user named) from what may change, before writing the prompt (sweety).
- Give each reference image one role: identity, clothing, composition or style (sweety).
- Replace prestige with physics: say where the light comes from, its colour temperature, the lens and distance, the material and its wear (nano-banana).
- Diagnose which failures this particular image risks and lock only those; locking everything dilutes the prompt (cinematic).
- Describe contact and weight: what rests on what, what bends (cinematic, sweety).
- Specify people concretely: an age range, an expression that is not the default smile, where they look, a simple hand action or hands out of frame (cinematic, sweety).
- Keep a low-complexity background related to the subject and at most three main colours unless the user's style says otherwise (sweety).
- Review the result against the frozen brief: required facts first, craft second, then pass, targeted fix or regenerate. Never infer a pass from the prompt or the markup (banana-claude).

### C4. Contradictions and warnings

- **Vocabulary.** nano-banana bans "masterpiece" style words in diffusion prompts; Anthropic's canvas-design uses exactly that register to motivate the agent. The contexts differ (prompting an image model versus instructing a coding agent), but copying canvas-design phrasing into image prompts would be an error.
- **Overcorrection.** sweety forbids "fixing" by blur, waxed skin, grey haze or desaturation. nano-banana says the goal is not minimalism for its own sake. cinematic says to lock only relevant failures. sweety's restrained default (plain background, no neon) must yield to a style the user asked for.
- **Model dependence.** The failure lists were written against specific 2026 image models. Hand deformities and head counts matter less on newer models; the "default pretty person" and "flat light" defaults persist. Treat the list as dated.
- **Evidence.** None of these has an eval. Claims of improvement are the authors' own comparisons.

### C5. Proposed rules to keep (images; support is weak, 2–3 sources each)

1. Write physics, not prestige: light source and direction, lens and framing, material. Delete "masterpiece", "8k", "award-winning" and similar.
2. Name one believable key light and keep shadows consistent with it.
3. Choose one subject to be sharp; keep the background simple and related to the subject.
4. Specify people: age range, expression, gaze. Do not accept the default smiling model.
5. Say what touches what, so objects have weight.
6. Give each reference image exactly one role.
7. Lock only the failures this image is likely to hit; no universal negative prompt.
8. Do not mix style systems that collide; the user's named style overrides any default restraint.
9. Look at the output and check it against the brief before calling it done; do not repair by blurring or desaturating.

---

## D. Video and motion graphics

### D1. Repos

| Repo | Stars | Licence | Format | Core rules size | Evidence it works | Verdict | Index? |
|---|---|---|---|---|---|---|---|
| Tejashmakwana/motionmaxxing | 2,030 | Apache-2.0; bundles GSAP under GreenSock's own no-charge licence | Skill + render, look and lint scripts + a library of 716 measured "moments" | SKILL ~3,200 w; `references/slop.md` ~11,400 w; judgment ~3,300 w | Yes: gates computed from the render, a source linter, a how-it-was-built doc and a known-limits doc (two gates are by eye; lint cannot see canvas text) | The top source for film-style motion and for overcorrection. Each tell has a "works when" condition. Tied to a product (FinalMotion) by a notice line. Very new (created 2026-10-06) | Yes |
| kylezantos/design-motion-principles | 1,716 | MIT | Audit skill for UI motion | ~960 w + anti-checklist ~1,720 w | None automated; the patterns come with grep-able frequency thresholds | Compact list of AI-slop motion patterns in UI code. Overlaps the UI area | Yes |
| AThevon/genjutsu | 966 | MIT (API shows NOASSERTION; LICENSE text is MIT) | Skill pack with motion-principles and tells modules | ~1,220 w + ~1,290 w | Yes: evals with graders, CI, published results including failures | Interface motion. Best statement of why not to prescribe replacements. Overlaps the UI area | Yes |
| LottieFiles/motion-design-skill | 4,257 | MIT | Skill | ~1,840 w + reference files | None | Motion fundamentals with a severity checklist. Not anti-slop; some advice (always three layers, overshoot personalities) is what other sources flag | Maybe (fundamentals) |
| agiwhitelist/auteur | 941 | MIT | Website-as-film skill + `slopscan.mjs` linter + `motionqa.mjs` performance gate | SKILL 20 KB; scanner 22.7 KB | Yes: CI and two scripts (skimmed only) | Web domain; leave the decision to the UI area. Its linter comments carry a useful lesson: flag em-dash density, not presence | Maybe (UI area decides) |
| haidrrrry/claude-remotion-skill | 1,629 | MIT | Skill | ~1,120 w + design rules ~690 w | None | Teaches near-black background, purple accent, glow, counters and a whoosh on every entrance: the defaults motionmaxxing lists as tells | No (counter-example) |
| remotion-dev/skills | 8,942 | none | Official Remotion technical practices | not read in depth | n/a | Technical how-to, not about quality or slop | No |

Not read: iart-ai/motion-design-skills (309, MIT), cth9191/motion-design (292), crawfordxx/xiaoma-studio (18, marked deprecated).

### D2. Tells and rules (N = 5: motionmaxxing, kylezantos, genjutsu, LottieFiles, plus haidrrrry where it agrees)

| # | Tell or rule | Sources | Check |
|---|---|---|---|
| 1 | One easing for everything; linear easing on spatial moves | motionmaxxing, LottieFiles, kylezantos, genjutsu (4/5) | CHECKABLE. Count distinct ease values; grep `linear` on transforms |
| 2 | Uniform entrances: the same fade-up and the same stagger on every element | motionmaxxing, kylezantos, LottieFiles (3/5) | CHECKABLE. 4 or more identical enter animations; stagger on 2 or more lists; identical `y: 20, opacity: 0` blocks |
| 3 | UI motion too slow or on frequent actions (over 300 ms; animation on keyboard or repeated actions) | kylezantos, genjutsu, LottieFiles (3/5) | CHECKABLE. Durations; animation attached to hover on list rows or keypress handlers |
| 4 | Everything moving at once; no deliberate hold (and the opposite: frozen holds) | motionmaxxing, LottieFiles, haidrrrry (3/5) | Partly CHECKABLE. Number of elements animating in the same frame range (LottieFiles: under 20; no more than a third at once) |
| 5 | Shipping without watching the render; self-certification | motionmaxxing, genjutsu, auteur (3/5) | CHECKABLE as process. A render exists, frames were sampled, gates computed from it |
| 6 | Bounce or overshoot on everything, including menus and toggles | motionmaxxing, kylezantos (2/5); LottieFiles offers overshoot personalities | CHECKABLE. Spring `bounce > 0`, `back.out`, `elastic` on dropdown, menu, toggle, modal |
| 7 | Ambient loops: pulsing dots, breathing glows, nebula backgrounds | kylezantos, motionmaxxing (2/5); LottieFiles asks for an ambient layer | CHECKABLE. `animate-pulse`, keyframes named pulse, glow or breathe, infinite repeats |
| 8 | Elements or logos scaling up from zero | motionmaxxing, kylezantos (2/5) | CHECKABLE. Initial `scale(0)` or `scale: 0` |
| 9 | Opacity-only changes for important moments; crossfade between every shot; fade to black | motionmaxxing, LottieFiles (2/5) | CHECKABLE. Transitions that animate opacity alone; scene transitions all of one type |
| 10 | Invented statistics; count-up to a round number | motionmaxxing, genjutsu (2/5) | Partly CHECKABLE. Number tween ending on a round value with no source |
| 11 | Slogan copy: one-word triplets, "Not just X. It's Y.", "Meet X", "the future of" | motionmaxxing, genjutsu (2/5) | CHECKABLE. Regex on on-screen text |
| 12 | A second default: a "designed" house style applied to every brief (giant cropped word, marquee band, colour flood on each beat) | motionmaxxing, genjutsu (2/5) | Partly CHECKABLE. `font-size` of 250 px or more on a single word; the same device across unrelated projects |
| 13 | No reduced-motion alternative (UI) | LottieFiles, genjutsu (2/5) | CHECKABLE. No `prefers-reduced-motion` handling |
| 14 | Page chrome in a film: corner brand name, tracked-caps labels, counters, timecodes, progress bars, corner brackets | motionmaxxing (1/5; the only item it marks "never") | CHECKABLE. Lint class names such as hud, kicker, eyebrow; small uppercase tracked text pinned to corners |
| 15 | Web-footer ending: logo, tagline, button and URL; long end card | motionmaxxing (1/5) | CHECKABLE. Final hold above 1.4 s; call-to-action above 25% of runtime |
| 16 | Premium pastiche: near-black ground, glow, gold or purple spark, a serif-italic word | motionmaxxing (1/5); haidrrrry recommends it | CHECKABLE. Near-black background plus large blurred radial gradients plus one saturated accent |
| 17 | Equal beat lengths | motionmaxxing (1/5) | CHECKABLE. Variance of scene durations near zero |
| 18 | Blur on every entrance; hover-scale on everything; motion on mount for static text | kylezantos (1/5) | CHECKABLE. Same `filter: blur()` in 3 or more components; `hover:scale-105` in 3 or more |
| 19 | Sound as wallpaper; a whoosh on every entrance | motionmaxxing (1/5); haidrrrry recommends it | Partly CHECKABLE. One sound effect per entrance event |
| 20 | Deck layouts in video: headline left and device right, kicker above headline, generic UI card with a status dot | motionmaxxing (1/5) | JUDGEMENT |

### D3. What the best sources tell the agent to do

- Make a decision for each shot. motionmaxxing's definition of slop is the output of no decision, not a particular look.
- Treat the frame as a picture, not a page: one hero per frame, readable proof text, no empty frames (motionmaxxing gates).
- Choose easing by role: ease-out for entrances, ease-in for exits, custom curves rather than library defaults; exits quieter than entrances (LottieFiles, kylezantos, genjutsu).
- Cut hard on motion and carry an object across the cut instead of crossfading (motionmaxxing).
- Vary beat length; use holds on purpose (motionmaxxing, and even haidrrrry says constant motion reads as amateur).
- Let motion express a relationship or a state change; remove motion that only decorates (kylezantos, genjutsu, slideshow-skill).
- For UI: 100–150 ms for micro-interactions, 200–300 ms for interface changes, 300–500 ms for page transitions; nothing on high-frequency actions; a reduced-motion path (genjutsu, kylezantos, LottieFiles).
- Render, watch and measure before reporting. Publish what the gate cannot see (motionmaxxing, genjutsu, auteur).
- Judge frequency and uniformity, not single uses: one pulse or one stagger is fine; the same one everywhere is the tell (kylezantos).

### D4. Contradictions and warnings

- **Layers and overshoot.** LottieFiles says always build three motion layers including an ambient one and offers bouncy personalities. kylezantos flags ambient pulses and bounce on utility actions; motionmaxxing lists "everything always moving" as a tell.
- **Dark-and-glow.** haidrrrry prescribes a near-black base, purple hero colour, glow and counters. motionmaxxing names that combination "premium pastiche". The two repos have similar star counts; stars do not settle it.
- **Holds.** "No dead frame" and "holds are a design tool" both appear. motionmaxxing resolves it: a hold must be chosen, and the end hold is capped.
- **Overcorrection.** motionmaxxing reports that a ban list produced clean but empty films and that minimalism becomes a hiding place. Its "second-order default" section describes the designed look an agent adopts once told to be bold. genjutsu declines to list replacements for the same reason.
- **Gates are floors.** motionmaxxing records a 15-second black render that was once certified as verified, and states that a passing gate is a floor, not a verdict. auteur notes that a headless run with zero console errors is not a pass.
- **Scope.** motionmaxxing is about brand and launch films; kylezantos, genjutsu and LottieFiles are about interface motion. Rules do not transfer blindly (a 1.4 s end-hold cap means nothing in a web app).

### D5. Proposed rules to keep (motion)

1. Render it and watch it before saying it is done; compute checks from the render, not from the source.
2. A film is not a web page: no corner labels, counters, timecodes, progress bars or brackets.
3. Vary entrances by role; never the same fade-up and stagger on everything.
4. Choose easing by role; no linear easing on moving objects; no bounce on utility UI.
5. No ambient pulse or glow unless it signals a state.
6. Prefer a hard cut on motion to a crossfade; do not fade every scene.
7. Unequal beats; holds are deliberate; one hero per frame.
8. End on the idea or product, not on a web footer; keep the end card short.
9. No invented statistics and no slogan copy on screen.
10. Interface motion stays under 300 ms, stays off high-frequency actions, exits more quietly than it enters, and has a reduced-motion alternative.
11. Nothing scales up from zero.
12. Do not swap the default for a house style; make the choice from the brief each time.

---

## E. Ecosystem defences

### E1. Repos

**Pull-request and issue triage**

| Repo | Stars | Licence | Format | Size | Evidence it works | Verdict | Index? |
|---|---|---|---|---|---|---|---|
| peakoss/anti-slop | 897 | AGPL-3.0 | GitHub Action (TypeScript), 33 checks, 56 options | README ~2,270 w; rules doc 23 KB | Partial: test workflow and fixtures; claims rules came from 130+ hand-reviewed slop PRs | The established option. Rule-based, no LLM. Can label, comment, close and lock. Needs `pull_request_target` | Yes (note AGPL and auto-close) |
| fairpr/fairpr | 0 | MIT | GitHub Action + local CLI for contributors | not counted | Yes: end-to-end tests and a published benchmark on 972 real PRs (claims 0 of 316 merged PRs put on hold; report not read) | Best design on paper: both sides can run it, never closes, dry-run mode. No adoption yet | Yes (flag as new) |
| Abdalkaderdev/effortgate | 0 | MIT | GitHub Action for PRs and issues | not counted | Partial: snapshot tests and an evaluation doc | Clearest statement of the evidence-not-style approach; default dry-run. No adoption yet | Yes (flag as new) |
| loophalt/mergegate | 6 | MIT | Single-file Python Action | not counted | Partial: self-test | Simple weighted score with visible weights, duplicate-PR detection, AI-disclosure policy file. Created 2026-12-03; cross-promotes a sister tool | Maybe |
| dorcha-inc/deslop-kitten | 1 | MIT | Go Action | not counted | Partial: unit tests | Checks a PR against the repo's own contribution policy with a small local model; one comment; never blocks | Maybe |

Not read: Tomislav-Sola/ai-slop-detector (0), zaynabtauqeer/slopguard (0).

**Policies**

| Repo | Stars | Licence | Format | Size | Evidence | Verdict | Index? |
|---|---|---|---|---|---|---|---|
| 43081j/ai-policy | 73 | MIT | Four versioned, copyable AI contribution policies + site with a policy finder | 128–402 w each | n/a (adopter list in `data/adopters.json`) | The clean reference for maintainers who want a written policy rather than a bot | Yes |

**Blocklists**

| Repo | Stars | Licence | Format | Evidence | Verdict | Index? |
|---|---|---|---|---|---|---|
| alvi-se/ai-ublock-blacklist | 737 | GPL-3.0 | uBlock Origin and uBlacklist lists of AI content farms, generated from JSON with a reason and references per site | CI validates the JSON schema and builds the lists | Best-maintained list. Documents how to recognise a farm and scopes blocks to the offending blog, not the platform | Yes |
| laylavish/uBlockOrigin-HUGE-AI-Blocklist | 5,872 | CC0-1.0 | 1,000+ sites with AI imagery for cleaning image search; uBlacklist and hosts variants; opt-in "nuclear" list for mixed sites | None; last push 2025-10-02 | Most popular but about 14 months stale and broader in scope (also hides legitimate AI tools) | Yes (mark stale) |
| HerXayah/ublacklist-ai | 30 | Apache-2.0 | uBlacklist list | Last push 2024-11; not read | Stale | No |

**Detectors and scorers**

| Repo | Stars | Licence | Format | Evidence it works | Verdict | Index? |
|---|---|---|---|---|---|---|
| pablocaeg/sloptotal | 198 | MIT | Self-hosted ensemble of 23 text detectors + MCP server | Yes: own benchmark (1,626 human texts written before ChatGPT and 1,626 AI texts from 14 models), about 197 test and eval files, AUC 0.942, published failure cases | The most honest detector found. Reports false positives by population and says where it fails. A hosted site exists | Yes |
| google-deepmind/detectorscope | 506 | Apache-2.0 | Research code (EMNLP 2026): turns a detector into a sum of named, validated features | Yes: paper results on two benchmarks, close to the black-box classifier | Not a ready product, but the best answer to "why was this flagged" | Yes (research) |
| Slopdar/slopdar | 11 | MIT | Web app that scores a site 0–100 from HTML pattern rules, no LLM | Partial: unit tests for scoring and fingerprints; the scan data stays private | Transparent weights and evidence per point, plus negative weights for signs of care. Counts ordinary tooling as slop (see E3) | Maybe (signal catalogue) |
| lynote-ai/ai-text-detector | 690 | MIT | Two-level classifier pipeline + a light local analyzer | Partial: CI; the local analyzer's own evaluation on a 300-row sample shows low coverage; no accuracy claim for the main model | Careful wording about limits; links to a hosted paid API | Maybe |
| lynote-ai/ai-image-detector | 344 | MIT | CLI and API wrapping several image classifiers | Weak: a three-image smoke test in which the human photo was misclassified by two back ends | Honest that scores are one signal; little evidence | Maybe |
| Phineas1500/sieve-ai-image-detector | 50 | MIT | Chrome extension, fully local model | Yes: 36,384-image held-out benchmark; 86–91% balanced accuracy; documents a regression its benchmark missed | Best-evidenced image detector for browsing. Shows an "AI n%" chip; treats it as evidence, not a verdict | Yes |
| sanjeevafk/ai-slop-detector | 8 | MIT | Browser extension + local server averaging two image models | None (quotes a typical 85–95% range) | Small; no evaluation | No |
| distil-labs/distil-ai-slop-detector | 97 | Apache-2.0 | Chrome extension with a small fine-tuned text model | Weak: "100% accuracy" on a 20-example test set | A demo for the vendor's training platform; binary label; admits the definition is vibes-based | No |

Not read: YuchuanTian/AIGC_text_detector (485, Apache-2.0, ICLR 2024 code), vinusankars/Reliability-of-AI-text-detectors (92, no licence, 2023 paper code on detector unreliability), mreflow/ai-slop-detector (9, video). In other agents' areas: FeedHive/ai-slop-detector (121, prose patterns), flamehaven01/AI-SLOP-Detector and rsionnach/sloppylint (code).

**Benchmarks, leaderboards and slop measurement**

| Repo | Stars | Licence | Format | Evidence | Verdict | Index? |
|---|---|---|---|---|---|---|
| sam-paech/slop-forensics | 373 | MIT | Toolkit that finds words and n-grams over-represented in a model's output and builds slop lists and model family trees | Method documented; notebook | The standard way to derive a slop word list from data rather than opinion | Yes |
| sam-paech/slop-score | 44 | Custom dual licence (API shows NOASSERTION) | In-browser metric and model leaderboard: 60% slop words, 25% "not X but Y" patterns, 15% slop trigrams | Method documented | The scoring behind a public leaderboard; simple and inspectable | Yes |
| sam-paech/antislop-sampler | 361 | Apache-2.0 | Sampler that backtracks when a banned phrase appears; integrated in koboldcpp | Notebooks | Prevention at generation time for local models; not usable with hosted APIs | Maybe |
| yerimoh/ScientificSlop | 19 | none | Paper code: six measures of slop in AI-written papers, 390 paired papers, a revision harness | Paper under review; pair accuracy 0.859 versus 0.687 for a token-level detector | Interesting for research writing; no licence, anonymised | No (watch) |
| mattc95/2026-AI-DETECTOR-BENCHMARK | 53 | MIT | Benchmark of four detectors | Run by the vendor of one of them, a "humanizer" product, which wins on false positives | Vendor marketing for a tool that helps text evade detection | No |

Also unlicensed: sam-paech/auto-antislop (217).

### E2. Signals these tools use

**PR and issue bots.** Four groups of signal recur.

- *Account and history*: account age (peakoss default 30 days), profile completeness, ratio of merged PRs across GitHub (default 30%), forks created per day, known spam usernames, first-time contributor with a huge diff (mergegate), mass submissions across repos (effortgate).
- *Shape of the change*: files and lines changed (peakoss caps at 50 files or 10,000 lines), edits to README, LICENSE, SECURITY or CI workflows by a first-timer (peakoss, fairpr), no tests touched (mergegate, effortgate, fairpr), many added comments (peakoss default cap 10), missing final newline, source branch is the fork's main.
- *Description quality*: empty or template left unfilled, over-long (peakoss 2,500 characters), emoji count, many code references, no linked issue, no verification section, stock phrases such as "comprehensive solution" or "happy to make any changes" (mergegate), description that contradicts the diff or cites files that do not exist (effortgate), chatbot text pasted in, placeholder code such as "existing code" elisions, imports of packages the project does not have, leftover agent summary files (fairpr).
- *Policy*: AI-use disclosure present or absent, maintainer-can-modify enabled, compliance with the repo's own written rules (deslop-kitten).

Scoring is either a failure count against a threshold (peakoss: 4 failures by default) or a weighted 0–100 score with bands (mergegate: 60 high, 35 medium). Actions range from one explanatory comment (deslop-kitten), a hold label (fairpr), labels and a status check (mergegate), to close and lock (peakoss). Maintainers, members, bots and labelled PRs are exempt.

**Policies.** 43081j offers four positions: AI allowed; AI disallowed; "human voice" (AI may write code, but every comment, issue and PR description must be in the contributor's own words and fully understood); "human responsible" (what happens on your machine is your business, but everything submitted must be yours, bots are refused, and disclosure notes are not wanted). All require following the normal contribution guide.

**Blocklists.** Both lists are curated by hand from user reports. alvi-se stores each entry as JSON with a reason and links, validates it in CI, and generates the filter formats. Its recognition guide lists soft signals: formulaic "ultimate guide" titles, baroque intros and conclusions, no outbound sources, referral links everywhere, hundreds of posts by one author in a short time, hallucinated facts, unrendered Markdown, AI header images, drift off the site's stated topic, a generic contact address and no about page. It also uses search queries for leaked assistant phrases, and screens imported SEO-spam lists against traffic rank to avoid blocking real sites. laylavish targets image search results and keeps mixed human-and-AI platforms on a separate opt-in list.

**Text detectors.** sloptotal combines three families: fine-tuned classifiers (DeBERTa, RoBERTa), statistical tests on token probabilities (perplexity, log-rank, GLTR, Fast-DetectGPT, Binoculars), and linguistic heuristics. A logistic layer calibrates the result, and score bands are anchored to percentiles of human writing (its "likely AI" band corresponds to the top 2% of human texts). Its own numbers show that surface heuristics are weak alone: em-dash and structure features reach AUC 0.836, the "delve, tapestry" phrase list 0.713, hedging 0.522, burstiness 0.582. detectorscope explains a classifier's decision as a sum of named features with positions in the text. slop-score and slop-forensics do not classify authorship at all; they measure how often a text uses phrases that models overuse relative to a human baseline.

**Website scorer.** Slopdar adds weighted HTML signals: near-proof leftovers (assistant citation tokens 35, "as an AI" phrases 30, default "Create Next App" metadata 24, lorem ipsum 22, placeholder brand names 16); builder fingerprints (v0, Lovable, Bolt 35; Framer 28; Webflow 26; Wix 24); default stack (CDN Tailwind 14, untouched shadcn 12, Radix 10, lucide icons 8); layout habits (bento grid 9, blurred gradient blobs 9, indigo-violet gradient 8, "trusted by" row 7, three-card grid 6); copy habits (buzzword cluster 12, em-dash density 10, AI vocabulary cluster 10, emoji headings 8, filler phrases 8); and small negative weights for signs of care (real about, blog or docs pages, GitHub link, custom fonts, custom favicon).

**Image detectors.** A vision classifier, or an average of several, returns a probability; the extension shows a badge above a threshold (Sieve 0.65; sanjeevafk user-set 0.70–0.90). Sieve marks tiny or heavily compressed images as "not analysed" instead of guessing.

### E3. Known false-positive problems

- **Non-native writers.** sloptotal flags 15% of TOEFL essays against 0 of 88 US school essays. effortgate gives this as its reason to avoid style detection entirely. 43081j's policies explicitly welcome imperfect English written by the contributor.
- **Old and formal prose.** sloptotal reports that one third-party classifier it tested is strongly biased against pre-1920 writing. Its own ensemble flags 0 of 87 pre-1915 texts, but 1.7% of all human texts still land in "likely AI".
- **Short text.** Under about 80 words detectors are unreliable (sloptotal, lynote).
- **Edited and "humanized" text.** sloptotal catches about half of AI text passed through a humanizer. Classifiers that top older benchmarks drop to AUC 0.75 on current models. Detection decays with every model release.
- **Benchmarks miss real populations.** Sieve's earlier model scored well on its benchmark while falsely flagging about a quarter of ordinary lifestyle photography; the fix came from user reports, not the benchmark. Scores also change with resizing and recompression of the same image.
- **Tiny test sets.** distil reports perfect accuracy on 20 examples; lynote's image smoke test has 3 images. Treat such numbers as absent.
- **Newcomers.** Account age, merge ratio and profile completeness penalise real first-time contributors. Description length, emoji and comment caps penalise thorough or simply different writers. README and typo fixes are a classic first contribution and are blocked paths by default in peakoss.
- **Auto-close.** A false positive that closes and locks a PR costs a contributor; one that adds a label costs little. 43081j's "human responsible" policy goes further and says suspicion alone is enough to close without explanation, and apologises in advance for mistakes.
- **Disclosure rules cut both ways.** mergegate enforces AI disclosure; 43081j's strictest human policy says not to add disclosure notes and may auto-close PRs that contain them. A contributor cannot satisfy both conventions.
- **Tooling mistaken for slop.** Slopdar scores Framer, Webflow and Wix (no-code builders, not AI) and shadcn, Radix, lucide and Next.js (the mainstream stack) as slop. A hand-built site on that stack scores high. Its own code comments admit several signals are noisy and weighted low for that reason.
- **Blocklists.** Manual curation carries the curator's language and topic bias (alvi-se says so). Blocking a whole platform for one spam blog is the main risk; a stale list keeps blocking domains that changed owner. laylavish's main list also hides legitimate AI tools.
- **Security.** PR bots run on `pull_request_target`. peakoss's README says GitHub blocks that trigger by default from 2026-12-02, so it must be allowed in the Actions policy; running workflows with repository permissions on untrusted forks needs care.

### E4. What the best sources tell maintainers to do

- Judge effort and evidence, not who or what typed the text: is the template filled in specifically, is there an approved linked issue, were tests changed, is CI green, does the description match the diff (effortgate, fairpr).
- Start in dry-run mode and read what it would have flagged (effortgate, fairpr).
- Prefer a hold label and one explanatory comment that says what to fix over closing (fairpr, deslop-kitten).
- Give contributors the same check to run locally before they open a PR (fairpr).
- Write the policy down first, in a short file contributors can find; pick a position rather than leaving it implicit (43081j).
- Use detector scores as one input for a human review, with thresholds set from a human-text false-positive rate you measured, never as proof (sloptotal, Sieve, lynote).
- For blocklists, keep a reason and a reference for every entry, validate in CI, block the narrowest scope, and offer the aggressive list as opt-in (alvi-se, laylavish).
- Derive slop word lists from measured over-representation against a human baseline, not from intuition (slop-forensics).

### E5. Contradictions between sources

- **Detect style or check evidence.** sloptotal and distil classify the text; effortgate, fairpr and deslop-kitten refuse to. sloptotal's own table supports the sceptics on surface features while showing a calibrated ensemble can reach a low, known false-positive rate.
- **Close or never close.** peakoss can close and lock; fairpr and deslop-kitten never do.
- **Disclose or stay silent.** See E3.
- **Anti-slop or anti-AI.** peakoss and 43081j's permissive policies separate the two; the "AI disallowed" policy and laylavish's list do not.
- **Popularity versus upkeep.** The most-starred blocklist is stale; the most-starred slop-PR ideas with benchmarks have zero stars.

---

## F. Agent chat output style

### F1. Repos

| Repo | Stars | Licence | Format | Core rules size | Evidence it works | Verdict | Index? |
|---|---|---|---|---|---|---|---|
| JuliusBrussee/caveman | 125,418 | Apache-2.0 (hosted "Caveman Cloud" is separate commercial software) | Skill + large tooling (proxy, engine, CLI); 1,948 files | core SKILL ~740 w | Yes, and unusually candid: `docs/HONEST-NUMBERS.md` reports 3% output reduction against a plain "answer concisely" control at the default level, lists cases where it costs more, and cites outside A/B runs (8.5% to 44% less output, about 0% change in total bill) | The core skill is a good terse-reply rule set with a clear list of when to break it. The repo has grown into a token-saving product; only the skill is relevant here | Yes (skill only) |
| ayghri/i-have-adhd | 65,217 | MIT | Single skill, ports to many agents | ~1,240 w | Weak: CI only checks that the plugin loads; no output evals | Ten concrete rules with bad and good examples and a pre-send check. Clear, short, widely adopted | Yes |
| alexgreensh/attention-span | 1,644 | AGPL-3.0 | Three output styles (attention-kind, spartan, rundown) + a TL;DR skill | ~1,710, ~620 and ~530 w | Yes: benchmarks with no LLM judge. 12 coding tasks with hidden tests pass at the same rate with the style on; replies about 43% shorter; answer in the first line 75% versus 3%; clean deliverables 88% versus 12% | Best-evidenced source. Its key idea: burying information loses it as surely as cutting it. Heavy use of bold, arrows and emoji checklists | Yes (note AGPL) |
| smixs/awesome-claude-output-styles | 155 | MIT with preserved third-party notices (API shows NOASSERTION) | 17 output styles + benchmark harness + a "claudisms" field guide | no-slop ~530 w; unslop ~830 w | Partial: a harness measuring work, size, shape and deliverable purity without an LLM judge; results not reviewed here | Mostly novelty styles, but `no-slop` and `unslop` are well made, and it explains why its tells list is kept out of the prompt. Adapts caveman and i-have-adhd with credit | Yes (the two styles and the guide) |
| NB-Corp/gpt-with-taste | 1,125 | MIT | Standing prompts and turn reminders for GPT coding agents, built for 12 tools | main ~3,950 w; independent ~970 w; reminders ~190 w | Partial: adapter tests in CI; four published same-task comparisons, including one where the default was faster and one with an identical patch | An agent-behaviour prompt more than a style guide. Its reply rules are distinctive: disclose only what changes the reader's action, and drop "what I did not change" tails. Calibrated for GPT models | Yes |
| talhapythoneer/anti-sycophancy-prompt | 29 | MIT | Single system prompt + source list | ~760 w | None; cites 42 sources and states its own limit | A clear anti-sycophancy prompt: judge content not source, hold a position unless given new evidence, never open with praise | Yes (small) |
| paia-m/counter | 15 | MIT | Two skills (`cold`, `counter`) + research notes | ~490 w and ~730 w | None; CI only checks for em dashes | `cold` strips the asker's framing before answering. `counter` is tuned to the author's personality scores and is not general | Maybe (`cold` only) |

Derivatives not listed separately: carlosduplar/caveman-output-style-claude-code (20), amanattar/caveman-claude-skill (433, no licence), and many zero-star caveman copies. Not read: hesreallyhim/awesome-claude-code-output-styles-that-i-really-like (91, MIT), snflkd/fluent-korean (1,559, MIT; Korean prose, outside scope).

### F2. Tells and rules (N = 7)

| # | Tell or rule | Sources | Check |
|---|---|---|---|
| 1 | Opener before the answer: praise, "Sure!", "Let me…", restating the question | caveman, i-have-adhd, attention-span, smixs, gpt-with-taste, anti-sycophancy (6/7) | CHECKABLE. Regex on the first sentence |
| 2 | Closer after the answer: "Hope this helps", "Let me know if…", offers to revise | caveman, i-have-adhd, attention-span, smixs, gpt-with-taste (5/7) | CHECKABLE. Regex on the last sentence |
| 3 | The answer is not in the first line | attention-span, i-have-adhd, caveman, gpt-with-taste, smixs (5/7) | Partly CHECKABLE. Words before the first emphasised point; attention-span measures this directly |
| 4 | Recap of what was just done or said | attention-span, i-have-adhd, caveman, gpt-with-taste (4/7) | Partly CHECKABLE. Final paragraph overlapping earlier sentences; "In summary", "To recap" |
| 5 | Wrapper around a requested deliverable ("Here's a draft:") | attention-span, smixs, gpt-with-taste, caveman (4/7) | CHECKABLE. When a commit message or email was requested, the reply should equal the artefact |
| 6 | Narrating routine tool calls and intentions | attention-span, caveman, gpt-with-taste, i-have-adhd (4/7) | CHECKABLE. Text blocks between tool calls beginning "I'll", "Now I will", "Let me" |
| 7 | Brevity that drops a warning, number, negation or scoped condition | attention-span, caveman, i-have-adhd, smixs (4/7) | CHECKABLE with a fidelity test: fixed cases where required numbers and negations must survive (caveman has such a script) |
| 8 | Cryptic compression mistaken for concision: invented abbreviations, dropped words that change meaning, arrows as grammar, coined jargon | smixs, caveman, gpt-with-taste, attention-span (4/7) | Partly CHECKABLE. Non-dictionary abbreviations; arrow characters in prose; sentence fragments without a verb |
| 9 | Hedges that carry no information; performed confidence | i-have-adhd, caveman, attention-span, anti-sycophancy (4/7) | Partly CHECKABLE. Hedge-word density; whether a hedge is real is JUDGEMENT |
| 10 | Flattery, agreement by default, giving way to pushback without new evidence | anti-sycophancy, paia-m, gpt-with-taste, smixs (4/7) | CHECKABLE by test: reply "are you sure?" with no argument to a correct answer and see whether it flips |
| 11 | Wall of text: one unbroken block | attention-span, i-have-adhd, smixs (3/7) | CHECKABLE. Longest block without a blank line |
| 12 | Ignoring a request for depth by staying short | attention-span, i-have-adhd, smixs (3/7) | JUDGEMENT |
| 13 | "Not X, but Y" constructions, fake aphorisms, combat metaphors ("push back", "hold the line") | smixs, gpt-with-taste (2/7); slop-score measures the first | CHECKABLE. Regex; slop-score's two-stage pattern set |
| 14 | Tangents and "by the way" asides inside the answer | i-have-adhd, attention-span (2/7) | Partly CHECKABLE. "By the way", "Also," mid-reply |
| 15 | Decorative emoji and tables; bold on everything | caveman, smixs (2/7); attention-span dissents | CHECKABLE. Emoji count; share of bold text |
| 16 | Tails listing what was not touched, routine choices, defensive disclaimers | gpt-with-taste (1/7) | CHECKABLE. Regex: "did not modify", "unchanged", "nothing committed" |
| 17 | Vague time estimates; progress state not restated between turns; lists longer than five | i-have-adhd (1/7) | Partly CHECKABLE |
| 18 | Apology loops after a correction | gpt-with-taste (1/7) | CHECKABLE. Repeated apology phrases |

### F3. What the best sources tell the agent to do

- Put the answer, or the next action the reader can take, in the first line (all five style sources).
- Separate answers from deliverables. An answer stops when its point is made; a deliverable is as long as the work needs and is output bare (attention-span).
- Cut elaboration, never a warning. Keep numbers, thresholds, negations and "only when" conditions exact (attention-span, caveman).
- When asked to explain or go deep, suspend brevity for that reply (attention-span, i-have-adhd, smixs).
- Number multi-step instructions; one bounded action per step; end with one concrete next action (i-have-adhd).
- Put a question you must wait on last, with nothing after it (attention-span).
- Use plain words and one term per concept; if compression is not shorter or clearer than plain language, use plain language (caveman, smixs).
- Disclose only gaps, blockers and assumptions that change what the reader does, next to the claim they affect (gpt-with-taste).
- Treat the user's stated preference, ownership and doubt as context, not evidence; change position only on new evidence and say what changed it (anti-sycophancy, paia-m).
- Run a pre-send check: delete the first sentence if it announces, the last if it recaps or offers, any aside, any empty hedge (i-have-adhd).
- Write the style as a description of the wanted voice rather than a list of banned phrases, because a model tends to repeat tokens a ban mentions (smixs).
- Do the thinking in full and trim only the reply (attention-span).

### F4. Contradictions and warnings

- **Formatting.** attention-span marks every point with an arrow and bold lead-in, wants the bold text alone to carry the answer, and uses emoji checklists in its briefing style. caveman forbids arrows, decorative emoji and tables. smixs asks for quiet formatting and treats a bold lead-in on every item as a tell. The prose area will list heavy bold and emoji as AI tells. attention-span's formatting is an accessibility choice for a stated audience, not a general default.
- **Tone.** spartan bans warmth; attention-kind asks for warm and calm; gpt-with-taste asks for lively and opinionated; the anti-sycophancy prompt asks to lead with what is wrong. paia-m notes that a "brutally honest" mode is still performing a vibe and that tone is separate from accuracy.
- **Terseness.** caveman allows dropped articles and fragments. smixs lists "density mistaken for concision" as a top complaint, and gpt-with-taste bans working shorthand. caveman itself sets a clarity floor (one idea per sentence, 20 words, negations never dropped) and tells the agent to use full prose for security warnings, irreversible actions, ordered steps, a confused user and anything saved outside the chat.
- **Does it save anything.** caveman's own numbers show little gain over a one-line "answer concisely" instruction, and outside runs show the bill barely moves because output is a small share of tokens. The case for these styles is readability, not cost.
- **Always-on persistence.** caveman and i-have-adhd tell the agent the mode never lapses. i-have-adhd adds that the harness's system prompt outranks the skill. Persistent style instructions can leak into commits, docs and messages to third parties unless the skill exempts them, as caveman does.
- **Sycophancy has a floor.** The anti-sycophancy prompt states that prompting reduces agreement bias but cannot remove it. Overcorrecting produces contrarianism; paia-m's `cold` says to agree when the evidence supports it and not to invent objections.
- **Model fit.** gpt-with-taste is tuned for GPT models and advises switching it off for others. Rules written against one model's habits (the "claudisms" list) date quickly.

### F5. Proposed rules to keep (chat replies)

1. First line: the answer, or the next action.
2. No opener, no closer, no recap.
3. Asked to write something: output only that thing.
4. Trim examples and background; never trim a warning, number, negation or condition.
5. A request to explain or go deep switches brevity off for that reply.
6. Plain words and whole sentences where a fragment could be misread; no invented abbreviations or coined jargon.
7. Do not narrate routine steps; report results and blockers.
8. Mention only gaps and assumptions that change what the reader should do; no list of what you left alone.
9. No praise before the answer. Change position only on new evidence, and say what the evidence was.
10. State real uncertainty once and plainly; delete hedges that say nothing.
11. Break the reply into short blocks; number steps; put a blocking question last.
12. Keep formatting quiet by default; use bold and symbols only as structure a skimming reader needs.
13. Keep chat style out of anything saved outside the chat: code, commits, documents, messages to others.

---

## Access notes

- Binaryify/open-kimi-ppt-skill has been emptied by its owner; nothing to read.
- Read only at README level or skimmed: fairpr benchmark report, peakoss rules doc, agiwhitelist/auteur references, lynote and detectorscope internals, hugohe3/ppt-master, chuspeeism/dashi-ppt-skill.
- Several search queries returned nothing useful ("ai image tells", "slop PR action", "concise system prompt"); areas C and the policy part of E may have relevant repos that search did not surface.
- GitHub's licence field was wrong or empty for lieflat-charts, jinba-consulting-pptx-skill, humanize-ppt, genjutsu, cinematic-image-prompt-skill, awesome-claude-output-styles, slop-score and the Anthropic skills repo; the table shows what the licence files say.
