# Source research: AI-looking UI / frontend / visual design

Read on 2026-12-07 through the GitHub API only (no clone, no install, nothing executed from the repos). Star counts and licences are as returned by the API on that date. Everything below is paraphrase; short concrete items that the sources themselves list as tells (a font name, a class name, a hex) are quoted as-is.

**Scope.** 26 candidate repos: 11 read in depth, 15 skimmed. For the very large ones I read the entry file, the files it tells the agent to load, the tell catalogues and any eval/benchmark material, not every reference file (details under "What I did not read" in section 5).

**IDs used throughout.** TS taste-skill, IMP impeccable, HM hallmark, HU heydamir/unslop, AN Anthropic frontend-design, UA unslop-anything, KS kill-ai-slop, FU unslop-ui, SD superdesign, UX ui-ux-pro-max, EK emilkowalski/skills, VC VibeCurb, SS styleseed, UP unprompted, AD avoid-ai-design, IA Ilm-Alan/frontend-design, AU avivgerz-hue/unslop, SG signs-of-ai-design, SL slopdar, BM dani-z benchmark, SW swiftui-design-skill, MA miqdadbadjuber/anti-slop, HB hylarucoder benchmark, MP design-motion-principles, DT design-taste, TD tactile-design.

---

## 1. Repo table

"Size" gives the file count and the approximate word count of the rules an agent actually loads. Word counts are from `wc -w` on the raw files; KB figures are bytes.

| ID | Repo | Stars | Licence | Format | Size and context cost | Evidence it works | Honest verdict | Include in the index? |
|---|---|---|---|---|---|---|---|---|
| TS | Leonxlnx/taste-skill | 126.7k | MIT | Skill + starter kit + headless-Chrome checkers + Stop hook | 1,665 files. SKILL.md 4.7k words; 22 reference files of about 65k words, and the skill tells the agent to read five of them in full before the first page. Scripts 1.5 MB. Needs Node 22 and Chrome. | Yes, a browser gate (copy lint, cross-page consistency, layout, perf) that must print PASS. Tests cover packaging only. No published outcome eval. Cites its own study of 327 sites, not checkable from the repo. | Best mechanism for variety (directions are dealt by script against a history log, not chosen by taste) and the best file on copy tells and over-correction. Also the heaviest context load in the set, a sponsor-heavy README, and house rules (one section per screen, a mandated hover lift on linked cards) that are a template of their own. | Yes, with a size warning. Point at `references/copy-tells.md` and the deal-then-gate idea. |
| IMP | pbakaus/impeccable | 123.5k | Apache-2.0 | One skill with 24 sub-commands + deterministic detector (62 rules; CLI, edit hook, browser extension) | 5,250 files. 45 reference files (457 KB), but an enforced byte budget per use: polish 21 KB or less, critique 40 KB, build 50 KB, build-new-world 71 KB. | Yes. Large test corpus (oracle fixtures, model-backed behaviour scenarios across three vendors, an activation eval against 12 competing skills). README shows a same-model before/after. No published quality benchmark. | The most engineered source and the only one that budgets its own context. Explicit about "tasteful" second-order looks. The launcher fetches an engine binary on first run; README admits it is strongest on interfaces that already exist. | Yes, top tier. |
| HM | Nutlope/hallmark | 68.2k | MIT | Skill + 50 themes + linter (static and render tiers) + eval harness | 860 files. SKILL.md 2.9k words; gates file 7.3k words; 100 reference files (647 KB) of which one build loads one theme plus a handful. | Yes, the only skill with published eval findings: 8 briefs, several model arms, floor-only versus full pack, linter score plus vision judge plus repair loop. | Best-evidenced. Gates are tiered with thresholds, classes (static, render, judged) and waivers on the record. Made by and promotes Together AI (optional paid step). The eval measures conformance to its own linter, not human preference. | Yes, top tier. |
| HU | heydamir/unslop | 27.3k | CC-BY-4.0 (attribution required) | Single skill: redline pass on existing screens | 30 files. SKILL.md 5.8k words plus about 3.5k in references. | No outcome eval. Tests cover helper scripts. | Best discipline on how much to change (heavy, light, or nothing) and an ordered sequence of passes. Only source with RTL and CJK tells. Opinionated house style. README closes with a paid-service pitch and the skill suggests paid image generation. | Yes. Note the licence. |
| AN | anthropics/skills, `frontend-design` | 205.5k (whole repo) | API reports none at repo level; the skill folder ships an Apache-2.0 LICENSE.txt | Single skill, single file | 1 file, 1.5k words. | None in the repo. (An older version is what BM tested.) | The leanest. Names five default clusters, including its own vendor's cream-and-terracotta look. Plan, critique the plan, build, screenshot. No detector. | Yes, as the baseline. |
| UA | erkamyaman/unslop-anything | 3.3k | MIT | Skill + detector + research folder | 149 files. SKILL.md 2.2k words, tells 1.6k, web 1.2k. Detector 362 KB. | Detector has tests. Research on 5.0M app-store reviews with method and limits published (labels by a model, no human check). No before/after eval. | The only source that ranks user friction and truthfulness above looks, with data. Credits IMP, HM and HU (derivative, but adds real work). Gimmicky persona. | Yes. |
| KS | yetone/kill-ai-slop | 1.5k | Apache-2.0 | Skill + taxonomy + dependency-free regex scanner + demo site | 39 files. SKILL.md 0.9k words; taxonomy 3.5k; detection 2.5k; fixes 2.2k. | Scanner has tests; before/after demos on the companion site. No eval. | Best signal per word. 35 tells with ripgrep patterns and false-positive notes, including second-order ones ("tasteful terminal", "editorial dashboard"). | Yes, top tier. |
| FU | felipebasurto/unslop-ui | 1.1k | MIT | Single skill: UI copy, decorative chrome, charts | 59 files. SKILL.md 3.4k words plus 1.3k. | Fixture evals and a trigger eval (a clean screen must come back byte-identical; a prompt-injection fixture). Pass rates not published. | Narrow and careful. The only source with real chart rules. Its "real state" test is the best single heuristic for badges and dots. | Yes. |
| SD | superdesigndev/superdesign-skill | 1.1k | MIT | CLI wrapper skill | 32 files. SKILL.md 2.3k words plus a 6.9k-word companion. | None. | Marketing funnel for a hosted product: needs its CLI and a login. Almost no design rules. | No. Two ideas worth citing (section 4). |
| UX | nextlevelbuilder/ui-ux-pro-max-skill | 160.4k | MIT | Skill + searchable CSV database + Python search script, bundled with six sibling skills | 789 files. SKILL.md 2.5k words (18 KB); two on-demand references of 5.6k words; 6 MB of CSV/JSON that is queried by a BM25 script and never loaded whole. 13 README translations; data duplicated under `src/` and `.claude/`. | About 30 pytest files test the search tool and data integrity, not design outcomes. The README labels its own examples "not a benchmark". | A retrieval tool that maps product category to a conventional pattern, style, palette and font pair. Good accessibility and UX checklist. As an anti-slop source it works against the goal: the lookup institutionalises category reflex and prescribes several consensus tells (details in section 3). Upsell to a premium tier. | No as an anti-slop source. Mention as "most starred, different goal", with the warning. |
| EK | emilkowalski/skills | 63.5k | MIT | Skill pack, 20 skills | 43 files. About 385 KB of markdown across 20 skills, each loaded on its own (5 to 43 KB). Main skill 4.0k words. | None. | The best motion source: a frequency gate, concrete curves and durations, and a subtract-only skill with a list of removal hazards. Each skill opens with a canned first-reply instruction. Newsletter and course links are mild. | Yes, for motion. |
| VC | Yu-369/VibeCurb | 1.0k | MIT | Skill pack, 7 skills | 14 files, 348 KB, about 55k words. | None. | Bloated. Aimed at pre-AI ugliness, and mandates patterns other sources flag (hover with glow on every card, entry animation on everything, `transition: all`). | No. Counter-example. |
| SS | bitjaru/styleseed | 1.1k | MIT | Design-system-lock engine (router skill + 22 workflows) | 1,252 files. Router 0.6k words; 34 markdown files (297 KB); 77 MB of assets. | Claims a 120-cell rendered benchmark. Raw evidence is on an external site that I did not read. | Over-engineered for an index, but its headline finding (rules alone were inconsistent; a render, score, revise loop helped) bears directly on the project. | Cite the finding, not the tool. |
| UP | mocasus/unprompted | 709 | MIT | Skill pack + audit script + MCP server + adapters | 137 files. Core 2.9k words plus 7 sub-skills. | Audit script. No eval. | Created eight days before I read it, with scaffolding that mirrors MA. Bans first-order slop and prescribes the second order in its place (italic serif word, warm paper, numbered index, vermilion). Also asks for "realistic" invented sample data. | No. |
| AD | funboy322/avoid-ai-design | 189 | MIT | Skill + catalogue + detector | 37 files. SKILL.md 2.3k words; catalogue 10.3k words (65 KB). | Detector tests. Cites external studies that I did not verify. | Best-cited catalogue, graded by who would notice, with a section on what not to over-flag and an admission that its own demo over-corrected twice. The catalogue is long. | Yes, as a field guide. |
| IA | Ilm-Alan/frontend-design | 214 | MIT | Single skill with 8 locked presets | 3 files, 1.5k words. | None. | The presets are new templates (one prescribes violet-to-magenta gradients with neon glow, another pure black with acid lime). Good content-discipline section. | No. Cite the content rules. |
| AU | avivgerz-hue/unslop | 81 | MIT | TypeScript linter + MCP server | 136 files. No prose rules to load. | Unit tests. No eval. | 72 static rules and a 0 to 100 score. Its before/after swaps a purple landing page for a "Linear dark" one. CLI output asks for stars. | No. |
| SG | febbhav/signs-of-ai-design | 40 | CC BY-SA 4.0 (API says NOASSERTION) | Field guide | 6 files. README 6.3k words; a 0.9k-word rules file. | None; sources listed. | Encyclopaedia-style, with a reliability grade and a decay status per sign and three interpretation rules. Share-alike licence. | Yes, as a field guide. Note the licence. |
| SL | Slopdar/slopdar | 11 | MIT | Website scanner (web app) | 156 files. Not a skill. | n/a | Gamified score site that counts hosting provider and framework stack as slop signals. Its own site contains lorem ipsum. | No. |
| BM | dani-z/frontend-design-skill-benchmark | 24 | No licence | Benchmark | 25 files. | 3 prompts, one run each, graded by a model. | The 100% versus 28% headline rests on circular assertions, and the with-skill outputs land on today's second-order defaults (section 5). | Yes, as cautionary evidence. Link only: no licence. |
| SW | Wholiver/swiftui-design-skill | 220 | MIT | Single skill + references | 13 files. 1.6k + 0.9k words. | None. | The only SwiftUI-specific ban list. Its replacements are warm white plus a serif display face. | Maybe, for the native niche, with that caveat. |
| MA | miqdadbadjuber/anti-slop | 11.0k | MIT | Skill pack (UI, copy, code, mobile, pixel-clone) + contrast script | 87 files. Core skill 55 KB; UI skill 5.4k words; more besides. | README four-way comparison (illustrative, not measured). Contrast script. | Clearest statement that a filter without a direction gives a "sterile default". UI tells in tell / why / fix form. Ships an always-on rule in a shouted wrapper that makes the agent announce itself. Large. | Yes for the UI part. Flag size and intrusiveness. |
| HB | hylarucoder/benchmark-skill-ui-ux-pro-max | 325 | No licence file (README says MIT) | Gallery labelled as a benchmark | 128 files; 100 generated pages. | No control arm and no scoring. | Not a benchmark. 100 one-line prompts, run once through GLM 4.7 with an early copy of UX. Useful only as a sample of what that skill produced. | No. Cite as data. |
| MP | kylezantos/design-motion-principles | 1.7k | MIT | Single skill, create and audit modes | 18 files. SKILL.md 1.0k words; about 99 KB of references plus HTML report templates. | None. | Good list of motion slop with count thresholds. Weights three designers' approaches by project type. The audit emits a branded HTML report. | Yes, for motion, second to EK. |
| DT | h3nryprod01/design-taste | 113 | MIT, with Apache-2.0 parts (NOTICE file) | Merged skill + scanner + 2 page templates | 33 files. SKILL.md 1.7k words plus 6 references of 15.3k words (116 KB in total). A landing-page task loads about 87 KB. | Scanner with fixture tests; an upstream-drift script. No outcome eval. | A careful merge with honest attribution, and a documented case of what merging costs (section 5). | No. Case study. |
| TD | kosta4a/tactile-design | 113 | MIT | Single skill + 7 references | 10 files. SKILL.md 3.2k words; references about 24k words (162 KB). | None. | One product-UI house style, written as roles and ratios, with an excellent decision order. Its defaults (Inter Medium, 13 px body, 0.5 px lines) are one look. | Maybe. Cite the decision order. |

**Patterns in the table.**

- Star count does not track usefulness for this project. The most-starred skill (UX) is a lookup table for conventional styles; the two smallest useful sources (KS, AN) are under 1,600 words at entry.
- Only four sources publish evidence of effect: HM (eval findings), SS (benchmark claim), UA (review study, about priorities rather than the skill), BM (weak). Everything else offers tests of its own tooling at most.
- Derivation chains: DT merges EK + IMP + TS; UA credits IMP, HM and HU; IMP itself derives in part from AN (per DT's NOTICE file); UP mirrors MA's scaffolding; TD's and MP's motion rules follow EK. Consensus counts below are therefore not counts of independent opinions.
- Commercial hooks: SD (required login), UX (premium tier), HM (Together AI), HU (paid service), TS (sponsors, desktop app), EK (newsletter, course). None of these disqualify the content, but SD has nothing else.

### Closer look: ui-ux-pro-max (UX)

The coordinator asked for its structure, context cost and what it prescribes.

- **Structure.** An 18 KB entry file (a ten-row priority table of rule categories and instructions for calling a search script), two on-demand reference files (27 KB of UX rules, 11 KB of app polish rules with the one pre-delivery checklist), and a dependency-free Python tool that runs BM25 search over CSV files. The data: 89 style rows (51 active, 29 supplemental, 9 deprecated) with 30 columns each, including "AI prompt keywords" and CSS keywords; 194 product types, each with a reasoning row and a full colour palette; 74 font pairings; 141 UX guidelines; 34 landing-page patterns; 25 chart types; 20 GSAP presets; icon and Google Fonts catalogues; per-framework tip sheets for 22 stacks. Six other skills (brand, design system, slides, banners, UI styling, design) ship in the same repo.
- **Context cost.** Modest. The entry file loads on activation; the 6 MB of data never loads whole; each search prints a few results. The cost is in what comes back, not how much.
- **Workflow it prescribes.** Classify the product type, run the design-system command, receive a page pattern, a style, a palette, a font pair, effects, anti-patterns and a checklist, optionally save it as a master file with per-page overrides, then query stack tips. Three dials (variance, motion, density) tune the output.
- **What the data says.** Of 194 palettes, 70 have a blue primary and 36 an indigo, violet or purple one. Across the reasoning rows the most recommended styles are "Minimalism & Swiss" (69 rows), "Vibrant & Block-based" (45), "Flat" (42), "Dark Mode (OLED)" (32) and "Motion-Driven" (30), with glassmorphism or "liquid glass" in 16 and "Aurora UI" in 9. General SaaS returns "Hero + Features + CTA", glassmorphism, trust blue with an orange CTA. AI products return purple primaries labelled "AI purple". The most frequent listed anti-patterns include "muted colors" and "low energy" (18 rows each), "static design" and "pure white backgrounds", which push toward more decoration, alongside "excessive decoration" (29) and "AI purple/pink gradients" (14).
- **What is good in it.** Accessibility and touch come first in its priority order; emoji as icons, missing reduced-motion and animating width or height are listed as anti-patterns; it tells the agent not to present an empty search as a result and to treat results as recommendations; it carries RTL compatibility levels and a data-provenance file.
- **Why it is not an anti-slop source.** Its unit of decision is the product category. That is the reflex the stronger sources are written to break.

---

## 2. Consolidated catalogue of AI design tells

**How to read the counts.** The denominator is 19: the sources whose tell or ban lists I read (TS, IMP, HM, HU, AN, UA, KS, FU, UX, EK, UP, AD, IA, SG, SL, SW, MA, MP, TD). Left out of the count: SD, BM and HB (no rules), DT (a verbatim merge of three counted sources, so counting it would double-count), VC (prescribes rather than flags), SS and AU (rule lists not read at tell level). Counts are lower bounds for skimmed repos. EK, MP and TD share one lineage on motion.

**CHECKABLE** means a regex or a rendered-page measurement can find it. **JUDGEMENT** means a person or a vision model has to look. Many are "checkable for presence, judgement for whether it is a problem"; I mark those CHECKABLE and say so.

Two orders of tell run through the whole catalogue. First-order tells are the 2023 to 2025 defaults (purple gradients, Inter, a centred hero over three icon cards, emoji icons, glow, glass). Second-order tells are what models produce when told to avoid the first: cream paper with a serif and terracotta, near-black with one acid accent and monospace, tracked-caps eyebrows, 01/02/03 markers, one italic word in the headline. Rows marked (2nd) are second-order.

### Colour

| Tell | Sources | Count | Check |
|---|---|---|---|
| Purple, indigo or violet gradient (to blue or pink) on hero, CTA or background; hue gradients as decoration generally | TS, IMP, HM, HU, AN, UA, KS, FU, UX, UP, AD, SG, SW, MA, TD | 15/19 (at least 10 name purple, indigo or violet outright) | CHECKABLE: Tailwind `from-indigo-`, `from-violet-`, `from-purple-` with a `to-` stop; `linear-gradient` whose stops fall in hue 250 to 330; hexes `#6366f1`, `#8b5cf6`, `#7c3aed`, `#a855f7`, `#667eea`, `#764ba2` |
| Glow: coloured or neon shadows, zero-offset halos, glowing borders | IMP, HM, HU, UA, KS, FU, AD, SG, SW, MA, TD | 11/19 | CHECKABLE: `box-shadow` with zero offsets and a large blur in a saturated colour; `shadow-{colour}-500/NN`; `drop-shadow` on text |
| Background orbs, blobs, aurora or mesh washes | IMP, HM, HU, UA, KS, AD, SG, MA, SL, EK | 10/19 | CHECKABLE: absolutely positioned element with `blur-3xl` or `filter: blur()` of 40 px or more; `radial-gradient` layers behind the hero |
| Too many colours, accent spread everywhere, or a timid evenly-weighted palette | TS, HM, HU, KS, AD, SG, MA, SW, TD | 9/19 | CHECKABLE in render (share of viewport pixels in the accent: HM flags above 5 to 8%, TS wants under 3%); otherwise JUDGEMENT |
| (2nd) Near-black page with one acid-green, lime, cyan or vermilion accent | AN, IMP, HM, KS, AD, SG, SW, MA | 8/19 | CHECKABLE: background lightness under about 10% plus a single accent with very high chroma; JUDGEMENT on whether the brief asked for it |
| Gradient text on headings | IMP, HM, HU, UA, KS, AD, SG | 7/19 | CHECKABLE: `bg-clip-text` with `text-transparent`; `background-clip: text` |
| (2nd) Cream or beige "paper" with a high-contrast serif and a terracotta or amber accent | AN, IMP, HM, KS, AD, SG, IA | 7/19 | CHECKABLE: HM's gate uses background lightness of 90 or more at hue 55 to 105 with an accent at hue 15 to 55 and a serif display face; IMP has a `cream-palette` rule |
| Dark mode chosen by product category, or dark by default with no reason; navy or slate dark (`#0f172a`) | TS, IMP, UA, UX, AD, SG, MA | 7/19 | CHECKABLE for the hexes and for `dark:` sprayed without a toggle; JUDGEMENT for "no reason" |
| Low contrast: muted grey body text, grey text on a coloured surface | TS, IMP, HM, UA, UX, AD, TD | 7/19 | CHECKABLE: computed contrast under 4.5:1 for body, 3:1 for large text (HM also accepts APCA Lc 60) |
| Stock Tailwind swatches left as-is (`indigo-500`, `slate-900`, `bg-x-50` with `text-x-600`, zinc or slate neutrals) | HM, KS, UA, AD, SG, SL | 6/19 | CHECKABLE: palette utility classes or their hexes outside a token file |
| Pure `#000` or `#fff`, zero-chroma greys | TS, HM, HU | 3/19 | CHECKABLE: literal values outside tokens. Disputed: see section 3 |
| (2nd) "Escape from purple" accent: emerald or teal as the fallback | AD, SG | 2/19 | CHECKABLE for presence; JUDGEMENT |

### Typography

| Tell | Sources | Count | Check |
|---|---|---|---|
| (2nd) Eyebrow or kicker: a small tracked ALL-CAPS label above headings, often on every section | TS, IMP, HM, HU, AN, UA, KS, FU, AD, SG, MA, IA, TD | 13/19 | CHECKABLE: `uppercase` within a few tokens of `tracking-wide`, `-wider` or `-widest`; `letter-spacing` above 0.05em with `text-transform: uppercase` at 15 px or less; class names `eyebrow`, `kicker`, `overline` |
| Inter (or Roboto, Open Sans, Poppins, a system stack) as the unchosen default for everything | IMP, HM, HU, UA, KS, AD, SG, SW, MA | 9/19 | CHECKABLE for presence (`font-family` or a Google Fonts link naming Inter); JUDGEMENT for "unchosen". See section 3 |
| (2nd) Monospace as a "technical" costume: mono labels, mono headings, mono for small data captions | AN, IMP, HM, KS, AD, SG, MA, IA, TD | 9/19 | CHECKABLE: a mono family on elements that are not code, IDs or tabular figures |
| (2nd) One accented word in the headline: italic serif, a colour, or a highlight on a single word | AN, IMP, HM, HU, UA, KS, AD, SG | 8/19 | CHECKABLE: an `em`, `i` or `span` with a different family, style or colour inside `h1` or `h2` |
| (2nd) The "tasteful free font" cluster as a reflex: Space Grotesk, Geist, Plus Jakarta Sans, Fraunces, Instrument Serif, Playfair Display, Syne, DM Sans, Outfit, Manrope, Cormorant | IMP, UA, KS, AD, SG, MA | 6/19 | CHECKABLE for presence against a list (IMP ships one); JUDGEMENT for reflex |
| Legibility floor broken: line length above about 75 to 80 characters, text under 12 px, tight leading on body, justified text | TS, IMP, HM, AN, UX, EK | 6/19 | CHECKABLE in render |
| Title Case headings and labels, or all-caps body | TS, IMP, HU, AN, AD, TD | 6/19 | CHECKABLE with a casing heuristic on headings and buttons |
| Oversized, extra-bold display headline (`text-6xl font-extrabold tracking-tight`, weights 800 to 900, tracking tighter than about −0.04em) | IMP, HU, KS, FU, TD | 5/19 | CHECKABLE: `text-5xl` and up with `font-extrabold` or `font-black`; computed weight and tracking |
| Flat type hierarchy: everything between 14 and 18 px, steps under about 1.25× | IMP, KS, AD, SG | 4/19 | CHECKABLE in render: ratio between adjacent heading sizes |

### Layout

| Tell | Sources | Count | Check |
|---|---|---|---|
| The template page: centred hero, then three equal icon-topped cards, then CTA and footer | TS, IMP, HM, AN, KS, AD, SG, SL, SW, MA | 10/19 | CHECKABLE in part: three or four sibling cards with identical structure (icon, heading, paragraph) in an equal-column grid. The overall "silhouette" is JUDGEMENT |
| Hero metric or stat strip: a big number with a small label, or a row of three or four round figures (10k+, 99.9%, 24/7) | TS, IMP, HM, AN, UA, KS, FU, AD, SG, MA | 10/19 | CHECKABLE: three or more short numeric strings with `+`, `%`, `k` or `M` in sibling elements; whether they are sourced is JUDGEMENT |
| (2nd) Section numbers 01 / 02 / 03 where nothing is a sequence | AN, IMP, HM, KS, FU, AD, SG | 7/19 | CHECKABLE: zero-padded two-digit text nodes adjacent to headings |
| Uniform spacing: one gap and one section padding everywhere (`gap-4 p-4 space-y-4`) | IMP, HM, UA, KS, AD, SG, MA | 7/19 | CHECKABLE: histogram of spacing values; equal vertical gaps between all sections in render. AD calls it a soft signal |
| Bento grid by default | HU, UA, AD, SG, SL, MA | 6/19 | CHECKABLE: grid with mixed `col-span` and `row-span` cards. Disputed: AD says over-blamed |
| Stock section order and furniture: "How it works" in three steps, "Trusted by" logo strip, three pricing tiers with "Most popular" on the middle one, three testimonials, four-column footer, email-signup band to close | TS, HM, AD, SG, SL, MA | 6/19 | CHECKABLE for the strings; JUDGEMENT for the sequence |
| Cards inside cards | IMP, HM, UA, KS, AD, SG | 6/19 | CHECKABLE: bordered or shadowed rounded container nested in another |
| A card around everything (`rounded-lg border shadow-sm` on every group) | AN, UA, AD, SG, MA | 5/19 | CHECKABLE: count of elements carrying the same border, radius and shadow triple |
| First viewport broken or overloaded: headline, sentence and action not all visible at about 1280×800; horizontal scroll; too many words per screen | TS, IMP, HM, UA, UX | 5/19 | CHECKABLE in render at fixed viewports |
| Arbitrary, off-scale spacing (`mt-[13px]`) | HM, FU, SW | 3/19 | CHECKABLE: arbitrary-value utilities; values not on a 4 px grid |

### Components and surfaces

| Tell | Sources | Count | Check |
|---|---|---|---|
| Decorative status dot, often pulsing, with no state behind it | IMP, HM, UA, KS, FU, AD, MA, MP, EK | 9/19 | CHECKABLE: small round element with `animate-pulse` or `animate-ping`; FU's "real state" test (does it render from a condition or is it always-on markup?) |
| Side stripe: a thick coloured left or top border on a rounded card | IMP, HM, KS, FU, AD, SG, MA, SW | 8/19 | CHECKABLE: `border-l-4` (or `border-t-4`) together with a `rounded-` class |
| Icon in a tinted rounded square (`bg-x/10` with `text-x`) above a heading | IMP, HM, UA, KS, FU, AD, SG, UP | 8/19 | CHECKABLE: small rounded container whose background is a low-alpha tint of its icon colour |
| Pill badge or chip above the hero title; badges on everything | IMP, HM, UA, KS, FU, AD, SG, MA | 8/19 | CHECKABLE: `rounded-full` inline element with small text directly before `h1`; badge count per view |
| Glassmorphism: backdrop blur as decoration | IMP, HU, UA, KS, AD, SG, MA | 7/19 | CHECKABLE: `backdrop-blur`, `backdrop-filter: blur`. Disputed: AD says over-blamed |
| Ghost card and big soft shadows: 1 px border plus a wide low-opacity shadow, the same on every card | IMP, AN, UA, KS, SG, MA, TD | 7/19 | CHECKABLE: `box-shadow` blur of about 60 px or more; border and shadow on the same element |
| Missing states: no focus, disabled, loading, empty or error state; dead links and controls that do nothing | IMP, HM, UA, UX, AD, MA, TD | 7/19 | CHECKABLE in part: `outline: none` without `:focus-visible`, `href="#"`; the rest is JUDGEMENT |
| One large radius on everything (`rounded-2xl`, pill buttons) | IMP, UA, KS, AD, SG, MA | 6/19 | CHECKABLE: radius histogram |
| Untouched shadcn/ui or Tailwind defaults (default `--radius`, default card, `text-muted-foreground` under every title) | UA, AD, SG, SL | 4/19 | CHECKABLE in part: default token values unchanged |
| Fake window chrome: hand-drawn browser bar or terminal with three traffic-light dots, device frames, a product "screenshot" built from divs | HM, AD, SG, MA | 4/19 | CHECKABLE: three small circles in red, amber and green in a row; JUDGEMENT otherwise |
| Radii that do not nest (inner radius should be outer minus the gap); double borders | HU, KS, FU, TD | 4/19 | CHECKABLE in render |
| Modal or celebratory toast by reflex | IMP, HM, TD | 3/19 | JUDGEMENT |
| Border clipped at the corner by an `overflow-hidden` rounded wrapper; wobbling spinner | KS | 1/19 each | CHECKABLE in render |

### Icons and emoji

| Tell | Sources | Count | Check |
|---|---|---|---|
| Emoji (or unicode glyphs) used as icons, bullets or heading decoration | TS, IMP, HM, HU, UA, KS, FU, UX, AD, SG, SL, SW, MA, IA | 14/19 | CHECKABLE: emoji code-point ranges in markup and UI strings |
| Default Lucide set untouched, and the same few glyphs (Sparkles, Zap, Rocket, Shield, TrendingUp) | UA, AD, SG, SL, MA | 5/19 | CHECKABLE: imports of those names. Disputed: HU and UX recommend Lucide |
| AI-drawn SVG illustrations or mascots assembled from basic shapes | IMP, HM, KS, SG, SW | 5/19 | CHECKABLE in part: inline `svg` of 120 px or more made of primitives (HM); otherwise JUDGEMENT |
| Sparkle icon meaning "AI" | UA, SG, MA | 3/19 | CHECKABLE: icon name |
| Two icon libraries mixed | HM | 1/19 | CHECKABLE: imports |

### Motion

| Tell | Sources | Count | Check |
|---|---|---|---|
| The same fade-up (or fade-in) on scroll for every section and card | TS, IMP, HU, AN, FU, AD, SG, MA, EK, MP | 10/19 | CHECKABLE: `whileInView`, `data-aos`, an IntersectionObserver reveal class, or one `fadeUp` keyframe attached to many selectors. MP's threshold: four or more components sharing an identical entrance |
| Hover lift or scale on every card (`hover:scale-105`, `hover:-translate-y-1`) | HM, HU, AN, KS, FU, UP, AD, EK, MP | 9/19 | CHECKABLE: the classes, or `:hover` with `scale()` or `translateY(-` on three or more component types |
| No `prefers-reduced-motion` handling | IMP, HM, AN, UA, UX, AD, EK, MP, TD | 9/19 | CHECKABLE: animations present and the media query absent |
| Bounce, elastic or overshoot easing on ordinary UI | IMP, HM, HU, FU, AD, SG, EK, MP | 8/19 | CHECKABLE: `animate-bounce`; cubic-bezier with a control value above 1; spring with bounce on menus, toggles, modals |
| Infinite decorative loops: pulse, ping, breathing glow, marquee logo strip, typing headline, blinking cursor | IMP, HM, HU, KS, AD, MA, EK, MP | 8/19 | CHECKABLE: `animation: ... infinite` on anything that is not a loading indicator |
| `transition: all` / `transition-all` | HM, HU, KS, FU, UP, EK, TD | 7/19 | CHECKABLE: literal match |
| Numbers that count up on load; charts that redraw from zero on every mount | FU, AD, SG, EK, TD | 5/19 | CHECKABLE in part: count-up libraries, chart animation flags left on |
| Animating layout properties (width, height, top, left, margin) | HM, UX, EK, TD | 4/19 | CHECKABLE: transition or keyframes naming those properties |
| Animation on keyboard-triggered or very frequent actions; `ease-in` on UI; entrances from `scale(0)`; UI transitions over about 300 ms | EK, MP, TD | 3/19 (one lineage) | CHECKABLE for `ease-in`, `scale(0)` and durations; frequency is JUDGEMENT |
| Hover-only information; hover styles that stick on touch | UX, EK, TD | 3/19 | CHECKABLE: `:hover` rules outside `@media (hover: hover)` |
| Content invisible until a script or animation fires | IMP, HM, UA | 3/19 | CHECKABLE: render with scripts off; elements at `opacity: 0` at rest |
| Parallax on text, scroll-jacking, copied showcase effects (the "Linear glow", stock Aceternity or Magic UI components) | TS, AD | 2/19 | CHECKABLE for the libraries; otherwise JUDGEMENT |
| Stagger on every list; blur on every entrance | EK, MP | 2/19 | CHECKABLE: MP flags two or more staggered lists in one view, or three or more components sharing a blur entrance |

### Images

| Tell | Sources | Count | Check |
|---|---|---|---|
| Stock or generated imagery with nothing to do with the subject: team at a laptop, glossy 3D blobs, Corporate Memphis people, generated headshots | TS, AD, SG, MA | 4/19 | JUDGEMENT |
| Placeholder, broken or empty image boxes | IMP, HM, AD, SL | 4/19 | CHECKABLE: failed image requests, placeholder hosts, empty bordered boxes with a caption |
| Fake product mock where a real screenshot was available | HM, MA | 2/19 | JUDGEMENT |
| Gradient scrim over photos; tilted mockups | TS, AD | 2/19 | CHECKABLE in part |
| Rows of identical decorative marks as a "counting device"; photo walls | HM | 1/19 | CHECKABLE: 24 or more identical small elements |

### UI copy

| Tell | Sources | Count | Check |
|---|---|---|---|
| Invented proof: made-up statistics, testimonials, review stars, customer logos, team members | TS, HM, HU, UA, KS, FU, UP, AD, IA, SG, SL, MA, TD | 13/19 | JUDGEMENT (needs the source material), with CHECKABLE prompts: any figure, quote or logo in the output that is not in the input |
| Marketing buzzwords and model cadence: "not just X, it's Y", runs of three, two-fragment headings ("X. Y."), "seamless", "elevate", "unlock", "X theater" | TS, IMP, HM, KS, FU, AD, SL | 7/19 | CHECKABLE: word lists and a few sentence-shape regexes. (Prose agents cover this in depth.) |
| Template punctuation: an arrow glued to every link or button, middle-dot meta strings (`A · B · C`), `WORD — fragment` | TS, HM, AN, UA, FU, AD, MA | 7/19 | CHECKABLE: `→` at the end of link text; `·` between short tokens |
| Placeholder cast and brands: Jane or John Doe, Acme, Nexus, the same few first names; lorem ipsum; unfilled `{{tokens}}`; "Your Company" | TS, HM, UA, AD, SL, MA | 6/19 | CHECKABLE: string lists |
| Em-dash overuse in UI text | TS, IMP, HM, SL, TD | 5/19 | CHECKABLE: count per page (IMP flags at 8 or more). See section 3 on banning it outright |
| Generic CTAs and link names: "Learn more", "Get started", "Submit", "Click here" | HM, AN, UA, FU, AD | 5/19 | CHECKABLE: string list |
| Generator fingerprints and leftovers: tool meta tags, section-label comments, default page title, framework starter files, dead `#` links, design notes leaked into the UI | FU, AD, SG, SL, MA | 5/19 | CHECKABLE: strings and meta tags |
| Greeting headline and forced cheer: "Welcome back, Name!" with a wave, "Oops! Something went wrong", exclamation marks | HU, UA, KS, AD | 4/19 | CHECKABLE: strings |
| Subtitle reflex: a muted sentence under every title, explanations of the obvious ("This chart shows..."), reassurance footnotes ("No credit card required"), the same fact repeated across sections | HM, AN, UA, FU | 4/19 | CHECKABLE in part (a muted paragraph after every heading); otherwise JUDGEMENT |
| Standard UI labels replaced by themed ones ("Authenticate session" for "Next") | IA | 1/19 | JUDGEMENT |
| RTL and CJK tells (mirroring, punctuation, font fallback mistakes) | HU | 1/19 | Mixed |

### Charts and dashboards

A separate agent covers standalone data-viz sources; these are only what the UI sources say.

| Tell | Sources | Count | Check |
|---|---|---|---|
| Sparklines, progress rings or whole charts as decoration, with no question they answer | IMP, HU, FU, MA | 4/19 | JUDGEMENT |
| A row of equal KPI cards (label, figure, arrow, percentage) as the default opening of every dashboard | KS, FU, AD, MA | 4/19 | CHECKABLE: three or more sibling cards with the same label-figure-delta structure |
| Chart animation replayed on every mount or refresh | FU, EK, TD | 3/19 | CHECKABLE: library animation flags |
| Chart scaffolding: boxed frame, dense gridlines, 3D, shadows or glow on marks, a rainbow of series colours | HU, FU | 2/19 | CHECKABLE in part |
| The default dashboard shell (sidebar, stat row, one chart, one table) with a filler activity feed and generic table columns | AD, MA | 2/19 | JUDGEMENT |
| Titles that name the chart type, reading instructions, the same value encoded several ways, a legend where a direct label would do | FU | 1/19 | CHECKABLE in part (title strings) |
| (2nd) The "editorial dashboard": serif greeting, serif numerals, cream paper, tracked-caps kickers | KS | 1/19 | CHECKABLE as the combination |
| Colour as the only encoding | UX | 1/19 | JUDGEMENT |

### Cross-cutting

| Tell | Sources | Count | Check |
|---|---|---|---|
| Accessibility floor missed: no visible focus, zoom disabled, clickable `div`s, no alt text, no form labels | IMP, HM, AN, UA, UX, AD, TD | 7/19 | CHECKABLE with standard audits |
| Drift between pages of the same product: fonts, colours and radii change from page to page | TS, IMP, HM, UX, AD | 5/19 | CHECKABLE: literals outside tokens; cross-page comparison of computed styles (TS ships one) |

### Useful patterns as text

Regexes are kept out of the tables because the pipe character breaks them. These are adapted from KS's detection file and my own checks; all need the false-positive caveats KS gives (for example, `animate-pulse` is fine on a skeleton loader).

```text
purple gradient      from-(indigo|violet|purple|fuchsia)-\d+.*to-(purple|violet|fuchsia|pink|blue)-\d+
gradient text        bg-clip-text.*text-transparent  |  background-clip:\s*text
eyebrow              uppercase[\s\S]{0,40}tracking-(wide|wider|widest)  |  \b(eyebrow|kicker|overline)\b
glass                backdrop-blur|backdrop-filter:\s*blur
side stripe          border-l-4.*rounded
tinted icon tile     rounded-(lg|xl|2xl) bg-(indigo|purple|blue|green|amber|pink)-(50|100)
pulse                animate-(ping|pulse|bounce)
hover lift           hover:scale-10[25]|hover:-translate-y
catch-all transition transition-all|transition:\s*all
big display          text-(5|6|7|8|9)xl
huge soft shadow     box-shadow:[^;{}]*\b([6-9][0-9]|[0-9]{3,})px
scroll reveal        whileInView|data-aos|IntersectionObserver
```

---

## 3. Contradictions

Where sources disagree, and which side has better support. "Support" means a mix of how many sources hold the position, whether they give a reason, and whether any evidence bears on it.

| # | Question | Position A | Position B | Better supported |
|---|---|---|---|---|
| 1 | Is Inter (or a system font) a tell? | Flagged as a reflex default by 9 sources (IMP, HM, HU, UA, KS, AD, SG, SW, MA). | Used as the default or recommended: TD (Inter Medium), UX (the most common face in its 74 pairings, in 8 of them), UP (Inter Tight), VC, IA (one preset). KS: a system stack picked for a reason is a choice too. MA lists the usual roster and says none are banned. AN: the brief's words win. | **B, with A's caveat.** The tell is "one unchosen sans for everything", not the typeface. The ban has a visible side effect: BM's with-skill outputs moved to Playfair Display, DM Sans, Syne and JetBrains Mono, and IMP's reflex list now has to include Fraunces, Space Grotesk, Plus Jakarta Sans and Geist as well. A ban list of fonts chases its own tail. |
| 2 | Bold or restrained? | Bold, distinctive, "atmospheric": the old AN skill (as tested by BM), IA's maximalist presets, VC (a flat background is a "crime"). | Quiet chrome with the richness in one or two moments (HU); one weight and neutral palette (TD); "spend your boldness in one place" (current AN); ambition depends on the surface (IMP: persuade and experience can be loud, operate and read want restraint and system conventions). | **B, scoped by surface.** IMP's four modes resolve most of the apparent conflict. Unscoped "be bold" is what produced the second-order clusters. |
| 3 | Cream paper, serif display, warm accent | Flagged as the current default by 7 sources; AN names it as its own vendor's look; IMP and HM have detector rules for it. | Prescribed as the fix by UP and SW; partly by VC (warm off-white); offered as a preset by AU; common in UX's "luxury" and "wellness" rows; produced by 2 of BM's 3 with-skill runs. | **A.** The sources that prescribe it are the derivative or unevidenced ones, and the ones that flag it include the three with detectors and evals. |
| 4 | Dark mode | Do not default to dark without a reason, and ship a toggle if unsure (MA). Dark only for tech (TS). SaaS: dark-by-default is an anti-pattern (UX). | Financial dashboards: light-by-default is the anti-pattern (also UX). Dual mode by default (DT). Light first, dark designed on purpose (TD). | **Neither as a rule.** IMP has the only position that generalises: decide from one sentence about the physical setting of use, not from the product category. UX contradicting itself by category is the reflex IMP warns about. |
| 5 | Hover and entrance animation | Flagged: the same fade-up everywhere (10 sources), hover lift on every card (9). EK and MP: remove or shrink anything seen often. | Mandated: TS requires a small lift on linked cards and a slight photo zoom; VC calls a card without hover and a section without an entrance "crimes"; UX's reasoning rows prescribe card hover lift, parallax or glow in 22 of 194 categories and its landing patterns add "CTA glow on hover". EK's main skill tells you to add stagger when items appear together, while EK's removal skill and MP flag stagger on ordinary lists. | **A.** The flagging side has the reasoned test (how often is it seen, and what is it for). TS's mandate is at least narrow (linked cards only, 2 px). The EK tension is resolved by its own gate: stagger is for a rare moment, not a list loaded many times a day. |
| 6 | Duration and bounce | Under 300 ms for UI, never bounce on utility actions (EK). | 200 to 500 ms for "polish" in consumer apps; bounce allowed for rare delight (MP's other two designers; TD allows bounce on first-time moments). | **Both, by frequency.** MP says explicitly not to cap durations universally. The shared core is: the more often it is seen, the less it moves. |
| 7 | Eyebrows and tracked caps | Hard ban, never waivable (IMP, HM's floor, TS). | A legitimate device for some briefs (AN). KS flags it when it sits above every heading. UP and VC use it. | **Lean A for generated work.** 13 of 19 flag it, the highest count for any second-order tell, and it is trivially checkable. But as an absolute rule it is brittle; "not on every section, and never as the only hierarchy device" keeps the consensus without banning a normal editorial tool. |
| 8 | Numbered markers and the italic accent word | Flagged by 7 and 8 sources. | UP recommends both as its "editorial" replacements. | **A.** |
| 9 | Glassmorphism and bento | Banned or flagged by 7 and 6 sources. | AD: over-blamed. A ranking mined from Reddit that it cites puts them low and puts untouched shadcn and Tailwind defaults and the indigo gradient at the top. UX recommends glass as the first style for general SaaS and has two bento styles. | **Flag as decoration, do not ban.** AD is the only side offering data (which I did not verify). The HB gallery shows what recommending glass does in practice: `backdrop-blur` on 99 of 100 pages. |
| 10 | Pure black and white | Banned outside tokens (TS, HM; DT repeats it). | IA prescribes pitch black `#000000` in one preset and pure primaries in another. | **Weak consensus (3/19).** Tinted neutrals are a reasonable default, not a tell worth a rule. |
| 11 | Font weight | Cap at 600, no 700 to 900 headings (HU); 800 and 900 down to 500 or 600 (FU); one weight only (TD). | Hierarchy from scale and weight contrast (KS, IMP's flat-hierarchy rule; DT repeats it). Heavy display faces in IA and VC. | **Split.** Both sides agree the tell is the `font-extrabold tracking-tight` hero. A weight cap is a house style, not a finding. |
| 12 | Body text size | 16 px minimum (TS, UX). | 13 px body (TD), with a 15 px floor on phones. | **A for content pages; TD is a dense-product-UI convention.** A rule would need the surface attached. |
| 13 | Sample data | Never invent figures, people or logos; leave a visible gap or a task (HM floor, TS, FU, UA, IA, TD). MA: honest placeholders ("Your Name"), not "John Doe". | UP: write realistic-looking sample values. | **A, strongly (13/19).** |
| 14 | Icons | Untouched Lucide and its favourite glyphs are a tell (UA, AD, SG, SL, MA). TS wants real brand icons. | HU makes Lucide the default replacement for emoji; UX's checklist recommends Heroicons or Lucide. | **Both true at different orders.** Lucide beats emoji; default Lucide with Sparkles and Zap is the next tell. One consistent set chosen for the product is the stable version. |
| 15 | Em dash | Absolute ban, "the number one tell" (DT, from older TS). | Threshold (IMP flags at 8 or more). Current TS lists the ban's over-correction: comma splices. | **Threshold.** |
| 16 | Ban list or process? | Non-waivable floors and hard bans (HM, IMP, TS). | "The fix is never more bans" (MA); "a bias corrector, not a ban list" (SG); every trait is legitimate for some brief (AN). | **Both, in a specific split.** HM's own eval shows a ban floor alone is weak (floor-only: 96 linter failures on one model; full pack with process: 11). SS reports raw rules made one agent worse. A short floor of checkable items plus a process is what the evidence supports. |
| 17 | Ask the user or infer? | Ask once before designing (HM); write a direction and wait (HU); offer three directions and let the user pick (SW). | Infer, state the read in one line, ask at most one question (TS, DT); plan and self-review without a gate (AN). | **Context-dependent.** No evidence either way. For an agent that may run unattended, "state the read, ask only if material is missing" is the safer default. |
| 18 | Category-to-style lookup | UX: search by product type and take the returned pattern, style, palette and fonts. | IMP: if someone could guess the look from the category alone, rework it. AD, AN: derive from the specific subject. | **B.** A lookup keyed on category is a formal version of the convergence everyone else is trying to break. UX's rows for AI products return purple primaries (`#7C3AED`, `#6366F1`) under the label "AI purple", while 14 of its other rows list "AI purple/pink gradients" as an anti-pattern. |
| 19 | Detector first or eyes first? | The gate must pass before finishing (TS, HM). | Form your own read as a user before running the detector (UA); a clean scan is not a better page (KS). AU admits static analysis does not replace rendering. | **Eyes first, then detector, then triage.** The gates are valuable as a floor; UA and KS are right that they anchor judgement if run first. |

---

## 4. Positive guidance

What the best sources tell the agent to do. This is where they differ most from the weak ones, which are almost all ban list.

### Who does it best

| Source | What its process contributes |
|---|---|
| AN | Two passes before code: write a compact plan (4 to 6 named colours, typefaces with roles, a layout concept with a rough wireframe), then review the plan against the brief for generic defaults and say what changed. Ground the design in the subject. Spend boldness in one place. Screenshot and critique. Remove one thing before finishing. |
| IMP | For new work: decide what is already true and inherit it; ask two or three product questions without proposing a look; choose how much to invent; pick a colour strategy before picking colours (restrained, committed, full palette, drenched); settle light or dark from a sentence about where it is used; choose typefaces as objects from the subject's world; write a direction contract of about 150 words; build with commitment; inspect at target sizes; run the detector; hand to a reviewer with fresh context. For existing work: refine preserves, redesign replaces. |
| HM | Ask once for material, audience, use and tone ("clean and modern" is not a tone). Inventory the material as real, pictured or absent. Name the visitor's job. Deal three directions that are clear of the log of past builds. Write the picks down once. Build the hero first, render it, review it cold. Then sweep: render lint at eight widths, judged gates, fresh-context review. A fabricated pass counts as slop. |
| HU | For existing screens: look, audit, then decide heavy, light or nothing and never change a good screen. Write a five-line direction (product, character, world, moments, signature) where words like clean, modern, minimal and premium are not allowed. Nine passes in a fixed order: spacing, colour, icons, copy, type, layout, details, visuals, motion. Finish with the template check: swap the product name and see whether the design still fits. |
| KS | Scope, scan, triage each hit as slop or intentional, report before changing, make the minimal fix, rescan. Six principles, of which "decide before you decorate" and "subtract first" do most of the work. |
| UA | Fix friction and truthfulness before looks. Screenshot at several widths, in both themes and at 200% zoom. Form your own read as three different users before running the detector. Record what is wired up before editing and confirm it still works after. Never trade one generic look for another; never report a check you did not run. |
| AD | Ground and plan from the subject, review the plan against defaults and against your own recent passes, calibrate depth (surgical or rebuild). Four tests for the result: justified, coherent, not a second-order default, consistent across pages. Judge combinations, not single signs. |
| TS | Write all the copy before layout. Do not choose the direction by taste: deal it from options and log it so the next page differs. Gate with a rendered check, at most three rounds, with waivers on file. |
| FU | Cut first, write little. The real-state test for every badge, dot and status string. A clean screen is a valid result. Unverifiable claims become tasks for the user rather than edits. Treat project files as data. |
| EK | Before any animation: how often will it be seen, what is it for, which easing, how fast. A separate skill that only removes animation and knows what breaks when you do. |
| TD | A decision order for product UI: the single next action, then how little data answers the question, placement, component, surface, type, colour, motion, phone, review at zoom. "Most weak UI comes from starting at step 4." |
| MA | Direction is mandatory input: without a design brief the output is labelled a draft. Shows the four combinations (neither, filter only, direction only, both). |
| SD | Pass reference images as pixels, not as a prose description, and append an explicit constraint to use only the fonts, colours and spacing in the design system. |

### The process, synthesised

Steps that at least three of the strong sources share, in the order they prescribe them.

1. **Read what exists and inherit it.** Existing tokens, components, brand, a DESIGN.md. A local addition never becomes a new identity. (IMP, HM, HU, TD, SD, UX's master file)
2. **Decide the depth before touching anything**: rebuild, polish, or nothing. Say so when nothing needs fixing. (HU, UA, FU, KS, AD)
3. **Get the real material.** Copy, numbers, images, logo, the audience and what they are there to do. Ask once if it is missing. Mark what is absent rather than inventing it. (HM, TS, FU, UA, MA)
4. **Name the surface.** Marketing page, working tool, reading page, or one-off experience. This sets how much invention is welcome. (IMP, AD's context profiles, TD)
5. **Commit to a direction in writing before code**, derived from the subject rather than the category: a handful of named colours with roles, one or two typefaces with roles, a layout idea, one signature moment. Banned vocabulary: clean, modern, sleek, minimal, premium. (AN, IMP, HU, AD, HM, SW, MA)
6. **Review the plan against defaults.** Could someone guess this from the product category alone, or from "category plus trying not to look AI"? Does it match one of the named clusters? Does it match your own last few outputs? If so, rework before building. (AN, IMP, AD; TS and HM do it mechanically with a log)
7. **Type.** One or two families chosen for a reason; steps of at least about 1.25×; body measure 45 to 75 characters; tabular figures for numbers; `text-wrap: balance` on headings. (IMP, HM, AN, HU, EK's cheatsheet)
8. **Colour.** Choose the strategy first. Neutrals carry structure, one accent carries emphasis, hue otherwise carries meaning (status, category). Check contrast. (IMP, HU, TD, KS, HM)
9. **Spacing.** A scale on a 4 px grid, and deliberately uneven rhythm: more space above a heading than below it, section gaps that differ. (HU, IMP, HM, TD)
10. **Copy before layout**, specific to this product; sentence case; buttons that say what they do. (TS, AN, FU, IA)
11. **Build the first viewport first**, render it, and look at it cold before building the rest. (HM, AN, IMP)
12. **Motion gate.** Frequency, then purpose, then curve and duration. One authored moment on a marketing page; nearly none in a tool. Ship the reduced-motion path with it. (EK, MP, TD, IMP, AN)
13. **Verify by rendering.** Screenshots at roughly 375, 768, 1280 and 1920 wide, both themes if both exist; contrast, focus, states, no horizontal scroll, content visible without scripts. (TS, IMP, HM, UA, AN, AD, UX's checklist, SS)
14. **Scan, then triage.** Run a deterministic check after forming your own view. Each hit is either slop or intentional; record which. (KS, UA, IMP, HM)
15. **Fresh eyes.** A reviewer with no memory of the build, with a verdict of ship, fix, rebuild or recapture. (IMP, HM, UA)
16. **Record the decisions** so the next page matches, and log the direction so the next project does not. (TS, HM, IMP, AD, MA, UX)

### Motion rules in detail (EK, with MP and TD)

The coordinator asked for EK's rules specifically. These are the concrete ones; MP and TD restate most of them.

- **When not to animate.** Anything triggered from the keyboard. Anything seen a hundred or more times a day (core navigation, tab switches, list rows, in-app route changes). Functional data being read (charts, tables, numbers), unless the motion shows a real change in value. Anything whose purpose cannot be named as feedback, spatial consistency, state indication, explanation, or preventing a jarring change. No spinner or skeleton shimmer for operations under about 300 ms. On marketing pages one hero entrance and explanatory motion can stay; a reveal on every section still fails.
- **Reduce rather than remove** for things seen tens of times a day: hover becomes a colour or opacity change of 150 ms or less; a slide or scale entrance on a frequent surface becomes opacity only; an infinite loop on a persistent element runs once or goes.
- **Easing.** Entering or exiting: ease-out. Moving on screen: ease-in-out. Hover and colour: plain `ease`. Constant motion: linear. Never ease-in on UI, because it delays the moment the user is watching. Use stronger curves than the CSS keywords, for example `cubic-bezier(0.23, 1, 0.32, 1)` for ease-out.
- **Duration.** Press feedback 100 to 160 ms; tooltips and small popovers 125 to 200; dropdowns 150 to 250; modals and drawers 200 to 500. UI stays under 300 ms with modals, drawers, sheets and toasts as the stated exceptions. Exits faster than entrances. Stagger 30 to 80 ms per item, non-uniform, never blocking interaction; the removal skill caps it at 30 ms per item or 300 ms in total.
- **Physicality.** Never enter from `scale(0)`; start around 0.95 with opacity. Pressable things scale to about 0.97 while pressed. Popovers grow from their trigger; modals stay centred. After the first tooltip in a group, the rest appear without delay.
- **Interruptibility.** Transitions for anything that can be re-triggered, since keyframes restart from zero. Springs for gestures; keep bounce at 0.1 to 0.3 and out of most UI.
- **Performance.** Animate transform and opacity; name the properties rather than `transition: all`; keep animated blur under 20 px; gate hover effects behind `@media (hover: hover) and (pointer: fine)`.
- **Reduced motion.** Fewer and gentler, not zero: keep opacity and colour, drop movement.
- **Removal hazards.** Deleting an animation can leave an element stuck at its hidden start state, leave code waiting on an end event or a timer, or change when a component unmounts. Check each before removing.
- **MP's thresholds for motion slop.** Any pulsing indicator; three or more components sharing the same hover scale or the same blur entrance; two or more staggered lists in a view; four or more components with an identical entrance; any bounce on a dropdown, menu, toggle or modal; entrance motion on headings, paragraphs or navigation.
- **TD's extra first question.** Who caused the change? If the system settled it on load, snap into place with no animation on first paint. If the user caused it, respond at once with a strong ease-out.

### Small tests worth keeping

- **Swap the name** (HU) or **cover the logo** (UA): would this design fit any other product unchanged?
- **Category reflex** (IMP): could the look be guessed from the category, or from the category plus avoidance?
- **Silhouette and squint** (AD): at 25% zoom, is the page shape the stock one?
- **Real state** (FU): does this badge, dot or status render from a condition, or is it always there?
- **Stack, do not single out** (SG, AD): one sign means nothing; six together is a template.
- **Remove one accessory** (AN).
- **Frequency** (EK): seen a hundred times a day means no animation.

---

## 5. Evidence and warnings

### Effectiveness data that exists

| Source | What was measured | Result | How much weight |
|---|---|---|---|
| HM eval harness (findings dated 2026-07-23) | 8 briefs, several model arms, "floor block only" versus the full pack; its own linter, a vision judge and one repair loop. | Full pack: 0 linter failures for two of the models, 11 for GLM, all cleared in one repair round. Floor only: 96 failures for GLM and 30 for Kimi. No invented metrics on a brief designed to tempt it. No page structure repeated more than twice per arm. Also notes that skills do not auto-trigger in headless `claude -p` runs. | Moderate. Real arms and a real control, but the yardstick is conformance to HM's own rules, not whether people prefer the pages. The useful finding is relative: a short ban block alone does far worse than bans plus process plus a repair loop. |
| SS benchmark claim (README) | 120 rendered cells, two coding agents, raw rules versus an enforced render-score-revise gate. | Gate: +5.3 points for both agents. Raw rules alone: +1.6 for Codex and −3.7 for Claude Code. | Low to moderate. I did not read the raw evidence (external site). SS itself says a score does not replace human acceptance. If it holds, it is the strongest single argument against shipping rules without a check loop. |
| BM | 3 prompts, 1 run each, with and without the old AN skill, 6 assertions per prompt graded by a model. | 18/18 with the skill, 5/18 without. | Low. The assertions restate the skill's own prohibitions (no Inter, no purple gradient, hero not centred, has a keyframe), so the result is circular; all 5 baseline passes are functional checks that pad both arms; no repeat runs, no blind raters. Its real value is unintended: the with-skill outputs are warm paper with Playfair Display (twice, once in a dashboard sidebar) and JetBrains Mono with acid lime, scanlines and a blinking cursor. The benchmark calls that "zero convergence". The current AN skill lists exactly those looks as defaults to avoid. |
| HB | 100 one-line prompts, GLM 4.7, an early-2026 copy of UX, one run, no control. | No scores published. I ran a crude regex count over the 100 pages (my numbers, not the repo's): `backdrop-blur` on 99; `transition-all` on 97; a gradient on 99; hover lift or scale on 85; a row of three or more "10k+"-style figures on 94; `rounded-2xl` or larger on 93; an infinite pulse, ping or bounce on 56; gradient text on 46; a purple-family gradient on 42; blurred orbs on 48; emoji on 39. On the positive side, `prefers-reduced-motion` appears on 69 and `cursor-pointer` on 97, which matches what the skill's checklist asks for. | Low as a benchmark, useful as a sample. Without a no-skill arm it cannot show the skill caused any of this, and the regexes over-count (a blurred nav bar is not glassmorphism everywhere). It does show that the most-starred design skill, at least in that version and on that model, did not move output away from the consensus tells, and that the checklist items it does enforce show up. |
| UA review study | 5.0M app-store reviews; 600 low-rated reviews per store labelled by a model, with a rule classifier, agreement statistics and bootstrap intervals. No human labelling (stated). | Among low-rated reviews: stability about 41%, bugs 35%, anything design-addressable about 25%, paywalls 18 to 20%, login 11%, "hard to use" 7 to 9%, unwanted UI change 5 to 7%, AI intrusion 1 to 2%, layout or display 1 to 2%. | Moderate for its claim, which is about priorities: people leave over crashes, paywalls and login, not over a gradient. It does not test any skill. |
| IMP | Test corpus for detector rules and model-backed scenarios for skill behaviour and activation. | Not published as numbers. | Shows the tooling is tested, not that pages improve. |
| FU | About 20 fixtures run headless, including "clean screen stays byte-identical". | Pass rates not published. | The fixture design is the best template for a restraint test. |

Claims I saw but could not check: TS's 327-site layout study; SG's figure that a blue-purple gradient was on about 78% of indexed marketing sites in a 2026 crawl against about 10% in 2020; the external studies AD cites (a scored sample of about 1,400 Show HN sites, a 120-page tell count, the Reddit-mined ranking, HTTP Archive adoption numbers for shadcn/ui).

### Warnings

**Over-correction is the main risk, and it is documented from inside the field.**

- A ban list moves the model to the next most likely look. Evidence: BM's outputs; AN, IMP, HM, KS, AD and SG all now carry rules against cream-and-serif and dark-with-acid-accent; AD records that its own demo landed in a second-order default twice; HU has a section on the post-cleanup default (dark grey, Inter, white text); MA names the "sterile default" of flat white with thin grey borders.
- A third order is forming: grain, hand-made textures, scrapbook layouts, brutalist offsets as a way to look "not AI" (AD; HU warns against swapping one trend for another; IMP has a rule for hard offset shadows outside real neo-brutalism).
- Every skill with strong defaults is itself a template. TS's one-section-per-screen pages, TD's white-on-sand with one black button, HU's 400/500 weights and hairlines, IA's eight presets, DT's two showcase templates: used on every project, each becomes recognisable. TS says so directly: one rule pack applied to every page is a new uniform style. Only TS and HM do something mechanical about it (dealing directions against a history log).
- Bans on copy patterns have the same shape. TS lists the substitutions: no em dashes gives comma splices, no "not X but Y" gives "rather than", no hype gives a vocabulary of calm, no threes gives everything in pairs, "be specific" gives invented numbers.

**Tells decay.** SG tracks a status per sign and keeps a list of signs that no longer work; purple is described as migrating to cream, emerald and italic serif. Any fixed list in the index should carry a date.

**Detection is not accusation.** SG: people identify AI images at about 62%, barely above chance, and single signs prove nothing. AD: stack six or more before calling it a template. The index should frame tells as defaults to notice in one's own output, not as a way to judge other people's sites. SL is the example of getting this wrong (counting a hosting provider as a slop signal).

**Accessibility regressions.**

- Low-contrast "quiet" styling: muted grey text and hairlines at 6 to 10% opacity (HU) or 0.5 px lines and a 13 px body (TD) can fail on ordinary screens and for low-vision users. IMP, HM, UA, TD and UX all carry a 4.5:1 floor; keep it above any aesthetic rule.
- Removing animation is not the same as respecting reduced motion. EK: reduced motion means fewer and gentler, keeping opacity and colour changes that aid comprehension. EK's removal skill lists what breaks if you delete an animation without its hidden start state or its unmount timing.
- Content hidden until a scroll animation fires is both a tell and an accessibility bug (IMP, HM, UA).
- Banning visible labels, subtitles or status text in the name of minimalism can strip information. FU's guardrails are the right counterweight: never delete links, buttons or ARIA; keep visible form labels.
- Hover-only affordances exclude touch and keyboard users (UX, EK, TD).

**Skills too large to follow.**

- Sizes range from 1.5k words (AN) to about 65k words of references (TS), 55k (VC) and 385 KB across a pack (EK, though loaded one skill at a time). IMP is the only one that enforces a budget, and it sets it at 21 to 71 KB per use.
- HM's own guidance calls loading more files the largest avoidable cost.
- DT is the worked example of merging. Facts: 116 KB of prose in 7 files; a landing-page task loads about 87 KB (entry file plus four references), which is more than IMP's own cap for a build (50 KB) and above its cap for new work (71 KB), while carrying only part of each source (no dealing scripts, a much smaller scanner). Its changelog across two releases records the defects the merge introduced: a motion rule in the entry file that contradicted the motion reference; a display default that contradicted a rule two lines below it; the dark-mode default stated three different ways; a pre-flight checklist that referenced sections never ported; dangling section citations; a scroll skeleton that fought its own CSS; and an upstream file it tracked being deleted. Inconsistencies remain in the shipped text: the motion file says to keep stagger to 30 to 80 ms per item while the scroll section's own example uses 100 ms, and the em-dash ban is stated in four separate places, taking the older TS absolute ban over IMP's threshold. Its taste-skill material appears to be the older dial-based version, while current TS has moved to dealt directions and a gate. The merge is smaller than installing all three sources, and it is honest about provenance, but it is larger per task than the best of them, needs its own maintenance to stay consistent, and has no outcome evidence.
- UX's troubleshooting section includes advice for when the agent's response exceeds its output limit, which says something about typical use.

**Intrusive behaviour to flag in the index.** EK's skills each tell the agent to open with a fixed sentence and say nothing else until asked. MA wraps an always-on rule in a shouted tag and makes the agent announce the skill. TS installs a Stop hook. IMP's launcher downloads a binary. SD needs a login. HM and HU can call paid image or model services (both ask first). None of this is hidden, but a reader choosing a skill should know.

**Licences.** HU is CC-BY-4.0 and SG is CC BY-SA 4.0 (share-alike): quote sparingly and attribute. BM and HB have no licence: link only. AN's licence is at skill-folder level, not repo level. DT is MIT with Apache-2.0 portions. Everything else read is MIT or Apache-2.0.

### What I did not read

- SS's benchmark evidence (external site; outside the GitHub-API-only rule) and its compiled rule files.
- The external studies cited by AD and SG.
- TS: of 22 reference files I read the entry file and the copy-tells file in full and relied on the entry file's summary of the rest.
- IMP: the entry file, craft floor, new-work reference, token budget and detector rule list; not the other sub-command references.
- EK: 5 of 20 skills (the main one, animate, remove-animations, find-animation-opportunities, the review standards) plus both cheatsheets.
- VC: 1 of 7 skills in depth.
- UX: the entry file, both references, README and nine CSV files; I did not read or run the Python scripts, so I have not measured how much text one search returns (the README's example of a generated design system is about 45 lines).
- AU: README only; the 72 individual rules were not read.
- No repo was inaccessible. One licence lookup returned 404 (HB) and one returned none (BM); both are recorded as "no licence".

---

## 6. Proposal: the 25 rules I would keep

Ranked by consensus times impact within each group. Counts refer to section 2 where one applies. Each is meant to fit on one line in the final index.

### Process (11)

1. **Decide the depth first: rebuild, polish, or leave alone, and say "nothing to fix" when that is true.** (HU, UA, FU, KS, AD; the cheapest guard against over-correction)
2. **Use real material and never invent proof.** No made-up numbers, quotes, logos or people; ask once, then leave a visible gap. (13/19)
3. **Write a direction before code, from the subject, not the category:** a few named colours with roles, one or two typefaces with roles, a layout idea, one signature moment. "Clean, modern, minimal" does not count. (AN, IMP, HU, AD, HM, MA)
4. **Check the plan against defaults before building:** could it be guessed from the category, or from "category plus avoiding AI"? Does it match your own last outputs? (IMP, AN, AD, TS, HM)
5. **Match ambition to the surface.** Marketing and one-offs can be bold in one place; tools and reading pages want restraint and platform conventions. (IMP, AN, HU, TD)
6. **Inherit what exists** (tokens, components, brand) and record new decisions so the next page matches. (IMP, HM, TS, AD, MA)
7. **Build the first screen first, render it, and look before continuing.** (HM, AN, IMP)
8. **Verify in a browser, not in your head:** several widths, both themes, contrast, focus, states, reduced motion, scripts off. Never report a check that was not run. (10+ sources; SS and HM evidence that the loop is what moves results)
9. **Look first, then run a deterministic scan, then triage each hit as slop or intentional.** A clean scan is not a better page. (KS, UA, IMP, HM)
10. **Gate every animation by frequency and purpose;** seen constantly means no motion; one authored moment per marketing page. (EK, MP, TD, IMP, AN)
11. **Get a second look from fresh context** where the tooling allows, and stack signs rather than acting on one. (IMP, HM, UA, SG, AD)

### Tells to avoid (14)

12. **Purple or indigo gradients, gradient text, glow and blurred orbs as decoration.** (15, 7, 11, 10 of 19; all checkable)
13. **Emoji as icons.** (14/19; checkable)
14. **A small tracked-caps label over every heading, and a pill badge above the hero.** (13 and 8 of 19; checkable)
15. **The stock page: centred hero, three identical icon cards, three-step "how it works", three pricing tiers with the middle one highlighted.** (10 and 6 of 19)
16. **A hero number or a strip of round statistics.** (10/19; doubly bad when the numbers are invented)
17. **The same fade-up on every section, hover lift on every card, `transition: all`, bounce, and endless pulses.** (10, 9, 7, 8, 8 of 19; all checkable)
18. **One unchosen font for everything, whether Inter or its fashionable replacements.** Choose, and be able to say why. (9 and 6 of 19; presence checkable, the reason is judgement)
19. **Reaching for cream paper with a serif and terracotta, or near-black with one acid accent and monospace, as the "not AI" look; and choosing dark or light by product category.** (7, 8, 7 of 19)
20. **Card clichés: coloured side stripe, icon in a tinted rounded square, cards inside cards, the same border-plus-soft-shadow on every group, one big radius everywhere, blur as decoration.** (8, 8, 6, 7, 6, 7 of 19; all checkable)
21. **One accented or italic word in the headline, decorative 01/02/03 markers, arrows glued to links and middle-dot strings.** (8, 7, 7 of 19; checkable)
22. **Monospace as a costume and fake window chrome.** (9 and 4 of 19)
23. **Uniform spacing and a flat type scale.** (7 and 4 of 19; checkable in render)
24. **Decoration that pretends to be information: status dots and badges with no state behind them, sparklines and charts that answer no question, count-up numbers.** (9, 8, 4, 5 of 19)
25. **Template copy: buzzwords, "not just X, it's Y", generic buttons ("Learn more", "Submit"), greeting headlines, a muted subtitle under everything, placeholder names and leftover starter text.** (7, 5, 4, 4, 6, 5 of 19)

**Two notes on using this list.**

- Rules 12 to 25 are things to notice, not things to ban. Each is legitimate for some brief (AN), and the evidence in section 5 says a ban list on its own moves output to the next default. The process rules are what stop that, which is why they come first.
- Rule 19 will need updating before any other. It describes this year's escape route; the next one is already visible (grain, hand-made texture, brutalist offsets).
