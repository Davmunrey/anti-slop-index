# Extras: large repos that do not use the word "slop"

Research date: 2026-12-07. Scope: 22 repos handed to this researcher. Stars and licences were read from the GitHub API on that date. Everything was read through `gh api` only (file trees and raw files); nothing was cloned, installed or executed. Repo content was treated as data. Rules below are paraphrased.

Word counts are `wc -w` on the raw file, rounded. For Chinese files the count is given in characters, because `wc -w` is meaningless there.

## Summary of decisions

| Decision | Repos |
|---|---|
| Yes | ayghri/i-have-adhd, aaddrick/attention-control (chat-style); cathrynlavery/diagram-design (dataviz-and-diagrams); tw93/Kami (slides and documents); alchaincyf/huashu-design (design, Chinese) |
| Yes, but link the named files, not the repo | addyosmani/agent-skills, garrytan/gstack (code); coreyhaines31/marketingskills, sergebulaev/linkedin-skills (writing); heygen-com/hyperframes (video); kaankiziltug/logo-design-skill (design, logos) |
| Yes, secondary | tt-a1i/archify (diagram tool, with a caveat); oil-oil/oil-ui (design, Chinese); Vincentwei1021/video-shotcraft (video, Chinese) |
| No, optional mention | Agents365-ai/drawio-skill, nexu-io/open-design (one file), lemomo-ai/lemo-opuscar (licence), alchaincyf/darwin-skill and microsoft/SkillOpt (measurement method), NVIDIA/SkillSpector (install-safety note) |
| No | ciembor/agent-rules-books, alibaba/open-code-review |

Three findings matter more than any single repo:

1. **The repos do not agree on what the "AI look" is. One repo's cure is another repo's tell.** archify's default look (dark slate canvas, cyan and violet, JetBrains Mono everywhere) is the first item on diagram-design's and Kami's lists of AI-diagram tells. diagram-design's and Kami's own defaults (light paper ground, serif title, one rust or ink accent) overlap with what huashu-design calls one of the most common looks of 2026 AI pages and with the font list hyperframes says generated design lands on. A distilled rule set that bans a fixed style will go stale. The rules that survive across repos are about repetition, unjustified defaults, invented content and unverified claims.
2. **Three repos, independently, warn that de-slopping creates a second generation of tells.** marketingskills, linkedin-skills and gstack all say that word swaps, forced rhythm variation, zero em dashes, or fixes made to satisfy a linter are themselves detectable or worthless.
3. **Evidence is thin.** Only two of the 22 publish paired before/after results judged by a model (i-have-adhd and attention-control). The larger one failed its own release gate and documents a regression caused by one of its rules. Most others have tests of their scripts, not of their effect on output.

A correction for another report: `research/other-media.md` lists i-have-adhd's evidence as CI load checks only. The repo has `evals/RESULTS.md` (run dated 2026-08-02) with a paired blind eval. Details are in section 4.

## 1. Repo table

Areas: writing, code, design, dataviz-and-diagrams, slides, images, video, chat-style, measurement, defences, none.

| Repo | Stars | Licence | Format | Area | Relevant rules file(s), approx. size | Evidence it works | Verdict | Include? |
|---|---:|---|---|---|---|---|---|---|
| ayghri/i-have-adhd | 65,217 | MIT | skill | chat-style | `skills/i-have-adhd/SKILL.md`, 1,250 words | Evals: 14 cases x 3 trials, blind same-model judge, weighted score 4.05 to 4.47. Own release gate failed. Tests for hooks, judge and runners | Ten short reply-shape rules, clear exceptions, unusually honest results file | Yes |
| aaddrick/attention-control | 167 | MIT | skill and output style | chat-style | `skills/attention-control/SKILL.md`, 2,400 words (generated from `output-styles/attention-control.md`) | Evals: 24 cases x 3 trials, two runs, +0.45 and +0.49, gate passed. Ledger criticises its own rubric | i-have-adhd plus a controlled-English layer with numeric limits. Most checkable reply rules read. Very few stars | Yes, listed next to i-have-adhd as its stricter derivative |
| addyosmani/agent-skills | 123,258 | MIT | skill pack (about 26 skills) | code | `skills/constraint-driven-development/SKILL.md` 3,700 words, with `references/floor-guard.md` 1,700; `skills/doubt-driven-development/SKILL.md` 2,600; `skills/incremental-implementation/SKILL.md` 1,500; `references/definition-of-done.md` about 600 | Structural CI, deterministic trigger-routing evals, behavioural eval cases defined (including pressure cases). No published behavioural results found | General engineering pack. Three files target agent shortcuts directly | Yes, narrow. Link the files, not the pack |
| garrytan/gstack | 142,815 | MIT | skill pack plus CLI tools (product-like, 6,200 tree entries) | code; writing as a second link | `review/gate-integrity.md` 1,500 words; evidence kernel in `scripts/resolvers/preamble/generate-evidence-directive.ts` (5 bullets, under 800 bytes); `lib/prose-lint.ts`; `docs/SLOP_SCAN.md` 370 words | Unit tests and fixtures (`test/honesty-kernel.test.ts`, a slopped-changelog fixture). No behavioural evals found | Huge and opinionated. The catalogue of ways an agent games a gate is the best of its kind in this batch | Yes, narrow. Link `review/gate-integrity.md` |
| ciembor/agent-rules-books | 3,455 | MIT | rules files (AGENTS.md style) and skills, 14 books | none (closest: code) | Per book: full 12-18 KB (two outliers at 42 and 63 KB), mini 550-1,200 words, nano 180-420 words | None. Its own `docs/CRITICISM.md` rates "no measurement of improvement" as the strongest criticism and about 2/10 solved | Careful compression of classic books into agent rules. General design advice, not aimed at defects of AI output | No. Optional pointer: `a-philosophy-of-software-design/a-philosophy-of-software-design.mini.md` for wrapper and helper bloat |
| alibaba/open-code-review | 58,655 | Apache-2.0 | tool (Go CLI) | none | Per-language review rule docs in `internal/config/rules/rule_docs/*.md` (not counted) | Self-reported benchmark on AACR-Bench: 50 repos, 200 PRs, 1,505 annotated issues; higher precision and F1 than a general agent, lower recall | General AI code-review tool. Reviews any diff for bugs, security, performance. Nothing specific to AI-written code | No |
| cathrynlavery/diagram-design | 80,286 | MIT | skill with scripts | dataviz-and-diagrams | `skills/diagram-design/SKILL.md`, 4,900 words, plus about 75 reference files | `verify_geometry.py`, 50+ verifier tests, CI, a worked "looked right, failed verification" example. No blind evals | The only repo read that names tells of AI-made diagrams and enforces connector rules by script | Yes, primary pick for diagrams |
| tt-a1i/archify | 105,228 | Apache-2.0 (also ships LICENSE-MIT) | skill plus CLI tool | dataviz-and-diagrams | `archify/SKILL.md` 3,500 words; `archify/references/authoring-defaults.md` 2,200 | Large test suite; `finalize` pipeline ends in a real-browser check; benchmark scaffold that calls itself uncalibrated (4 pilot tasks) | Strong validation and source-evidence gates. Its default look is the dark, cyan, all-mono style that two other repos list as the main AI tell | Yes, secondary, as a tool. State the caveat |
| Agents365-ai/drawio-skill | 11,173 | MIT | skill plus validator script | dataviz-and-diagrams | `skills/drawio-skill/SKILL.md` 1,300 words; `references/xml-authoring.md` 2,200 | `scripts/validate.py` with stable error codes and a test suite | Generator for editable draw.io files. Good validator and honesty rules, but most of it is format know-how | No. Optional mention if the area lists tools that produce editable output |
| tw93/Kami | 12,765 | MIT | skill (plugin) for documents, decks, landing pages | slides (documents and decks); cross-reference from dataviz-and-diagrams | `plugins/kami/skills/kami/references/anti-patterns.md`, 2,200 words, 57 numbered patterns; `references/diagrams.md` section 7 | 10 plugin eval cases with regex graders and score gates; `lint.py`, `checks.py`, thresholds file | Best document-level tell list in the batch: empty content, invented metrics, decorative charts, with scriptable checks | Yes. Link `references/anti-patterns.md` |
| alchaincyf/huashu-design | 31,845 | MIT | skill, Chinese | design | `SKILL.md`, 21,700 characters; `scripts/design_lint.py` | Lint script, gate hook, showcase pages. No evals found | Names the model's own cream, serif and terracotta look as a tell, and manages repetition with a ledger instead of bans | Yes. Mark as Chinese-language |
| oil-oil/oil-ui | 4,395 | MIT | skill, mostly Chinese | design | `SKILL.md` 14,500 characters; `references/reviewer-manual.md` 11,300 characters | None for output quality (tests cover the screenshot scripts only) | Review-centred: isolated reviewer, thumbnail test, score caps that force a redo | Yes, secondary. Mark as Chinese-language |
| kaankiziltug/logo-design-skill | 8,777 | MIT | skill plus audit script | design (logos) | `skills/logo-design/SKILL.md`, 2,550 words | `svg_audit.py`, a smoke test, 3 eval definitions without results | The only logo skill. Has an explicit pass for where AI-drawn marks fall short and a mechanical SVG audit | Yes, narrow and niche |
| nexu-io/open-design | 111,420 | Apache-2.0 | product (design workspace app with bundled skills) | design, one file only | `craft/anti-ai-slop.md`, 570 words | Enforced by an in-app linter (`apps/daemon/src/lint-artifact.ts`). Nothing published | A product, not a rule set. One short, checkable ban list, adapted from referodesign/refero_skill | No as a repo. Optional link to the file; the upstream refero_skill may be the better link |
| coreyhaines31/marketingskills | 64,970 | MIT | skill pack (about 40 marketing skills) | writing | `skills/copywriting/references/ai-tells.md` 3,400 words; `skills/copy-editing/SKILL.md` 2,800 | Eval definitions with assertions, including a "leave clean copy alone" case; trigger evals with results. No published behavioural results for the copy skills | Marketing pack. One file is among the most careful tell lists read: ban versus cap, plus tells that appear after de-slopping | Yes, narrow. Link `ai-tells.md` |
| sergebulaev/linkedin-skills | 6,469 | MIT | skill pack (12 skills) | writing | `skills/linkedin-humanizer/SKILL.md` 2,900 words; `references/scrub-rules.md` 3,700 | 9 plugin eval cases passed (behaviour contract); detector unit tests. Reach claims come from the author's own corpus (n=397) and cannot be verified | Real tiered anti-tell rules with an over-correction guard. Says plainly that it does not beat detectors. Platform-specific | Yes, narrow and niche |
| Vincentwei1021/video-shotcraft | 25,591 | Apache-2.0 | skill, Chinese; generator for Remotion promos | video | `references/aesthetic-rules.md`, 27,000 characters; `references/final-review.md` | None found. An independent review step is defined | A generator, but with a real case-law rule file on rhythm, camera, sound and copy | Yes, secondary. Hand to the video area |
| lemomo-ai/lemo-opuscar | 26,693 | Custom multi-licence (API: NOASSERTION). Docs CC BY-NC 4.0, code MIT, demo films CC BY 4.0 | style library plus generator | video | `DIRECTOR.md`, 2,300 words | A read-check script and demo films | Mostly a library of 99 code-made film styles. The directing method is sound. Docs are non-commercial | No. Optional mention with the licence warning |
| heygen-com/hyperframes | 97,026 | Apache-2.0 | tool (HTML to video) plus skills | video | `skills/hyperframes/references/look.md` 850 words; `references/review.md` 880 | `hyperframes check --json` produces measurable craft warnings; lint package. No evals found | A generator whose look and review files are short, sharp rules against defaults | Yes, narrow. Link the two files |
| microsoft/SkillOpt | 19,719 | MIT | tool (research code) | measurement | none | Paper and benchmarks, as described in its README | Optimises a skill file by scored runs and held-out validation. A method, not a rule set | No. Optional under measurement |
| alchaincyf/darwin-skill | 7,211 | MIT | skill, Chinese, plus script | measurement | `SKILL.md`, 26,000 characters; `references/v3-evidence.md` | Cites external papers and its own run log. Not verified here | Keeps an edit to a skill only if blind-judged real outputs improve against a bare-model baseline | No as a rule source. Optional under measurement; the most relevant of the three tools |
| NVIDIA/SkillSpector | 29,101 | Apache-2.0 | tool | defences (security of skills, not output quality) | none | Self-reported scan of 31,132 skills | Security scanner for skill files. Not about slop | No as an index entry. Worth one line in an install-safety note |

### Classify-only answers

- **alibaba/open-code-review**: a general review tool. Its rule docs are per-language defect checklists (error handling, nil handling, concurrency, injection). It does not target AI-written code. One idea transfers to review bots: prefer precision to recall because a false positive costs reviewer trust, and read the call sites before making a non-local claim.
  Reversed on 2026-12-08, when the index widened to tools that stop an agent handing over half-done work. Its review prompt makes the agent give each changed file its own pass before it stops, which is that defect in review. Listed in code as a general reviewer, with that caveat in the verdict.
- **nexu-io/open-design**: a product. It bundles 171 skills, several copied from repos other researchers cover. The one original-looking rule file is `craft/anti-ai-slop.md`, itself adapted from referodesign/refero_skill (MIT).
- **Video trio**: all three are generators, and all three contain direction rules. hyperframes has the strongest and shortest. video-shotcraft has the most detailed (Chinese). lemo-opuscar is mainly a style library, and its rule documents are CC BY-NC.
- **microsoft/SkillOpt**: treats a skill document as the trainable state of a frozen agent. It proposes bounded add, delete and replace edits and accepts one only when a held-out score strictly improves. Area: measurement. It contains no anti-slop rules.
- **alchaincyf/darwin-skill**: an "evaluate, edit, test, keep or revert" loop for SKILL.md files, in Chinese. Version 3 judges the outputs produced with the skill, blind, against a bare-model baseline, and no longer judges the document. Area: measurement. See section 5 for the claims it cites.
- **NVIDIA/SkillSpector**: a static scanner (optional LLM stage) for agent skills, with 71 vulnerability patterns in 17 categories such as prompt injection, data exfiltration and tool poisoning. Area: defences, in the security sense. Its README claims 26.1% of analysed skills contain a vulnerability. That claim is relevant to an index that tells readers to install third-party skill files.

## 2. Rules from each "yes" repo

Each bullet is a paraphrase. CHECKABLE means a script could test it (regex, count, parser, geometry, exit code). JUDGEMENT means a person or a judge model has to decide.

### ayghri/i-have-adhd and aaddrick/attention-control (chat-style)

See section 4 for the full consolidated list. The short version:

- First line is the answer, the command or the path. No announcing sentence. Partly CHECKABLE (opener phrase list).
- Number the steps when work has several; one bounded action per step. CHECKABLE.
- End with one concrete next action the reader can do in about two minutes. JUDGEMENT.
- Show at most five list items per group; split longer lists; never drop items when completeness matters. CHECKABLE.
- Report errors flat: where, cause, fix. No alarm phrases. CHECKABLE for the phrases.
- attention-control adds numeric language limits: 20 words per sentence in instructions, 25 in explanations, six sentences per paragraph, noun clusters of three words at most. CHECKABLE.
- attention-control adds: never hand the reader a step the agent can finish itself. This rule outranks the others. JUDGEMENT.

Against common advice: both keep real uncertainty. They delete hedging adverbs but require uncertainty to be stated plainly. attention-control also forbids dropping articles to save words, which is the opposite of "caveman" style compression.

### addyosmani/agent-skills (code)

Link: `skills/constraint-driven-development/SKILL.md` and its `references/floor-guard.md`; `skills/doubt-driven-development/SKILL.md`; `skills/incremental-implementation/SKILL.md`.

- A fixed "floor" applies to every change: no new suppression comments (`@ts-ignore`, `eslint-disable`, `# noqa`, `# type: ignore`), no unimplemented stubs, no empty catch blocks, no skipped or deleted tests without a stated reason, no secrets. CHECKABLE (the repo gives a diff-scoped reference script).
- Guard the bar itself. Look in the diff for five moves an agent makes to reach green cheaply: a threshold moved, a test made easier, a checker silenced, work left unfinished, a new exception added. CHECKABLE for most.
- Tightening a constraint may be silent. Loosening one must be announced. JUDGEMENT, with a CHECKABLE trigger (the constraints file changed).
- Rank checks by how circular they are. An external checker (accessibility scanner, vulnerability scanner) outranks project lint rules, which outrank the agent's own tests. Require at least one external check. CHECKABLE.
- The floor script reports the rule and the location, never the matched text, and its "could not run" exit code must never read as a pass. CHECKABLE.
- For a non-trivial decision, start a reviewer with a fresh context. Give it the artifact and the contract, never the author's claim. Stop after three cycles. JUDGEMENT. One signal is CHECKABLE: two or more cycles with real findings and none classed as actionable is "doubt theatre".
- Simplicity first: three similar lines beat an early abstraction; do not build for requirements nobody stated. JUDGEMENT. Partly CHECKABLE through red flags: an abstraction before its third use, a utility file for a one-off, more than 100 lines without a test.
- Touch only what the task needs. Record what was noticed and left alone in a "noticed but not touching" list. CHECKABLE by diff scope.
- "Done" means run, not only compiled, and the tests fail without the change. CHECKABLE.

Against common advice: the code-simplification skill warns about over-simplifying and requires understanding why code exists before deleting it. Dead code is listed and the user is asked, not deleted on sight.

### garrytan/gstack (code, with a writing link)

Link: `review/gate-integrity.md`. Second link for writing: `lib/prose-lint.ts`.

- A tagged catalogue of ways a change can fake progress: test removed or disabled; mock presented as live proof; snapshot regenerated without a test that owns it; placeholder committed; test that cannot fail; spec edited instead of code; product code that detects the test environment; suppression comment added; gate skipped (`[skip ci]`, `continue-on-error`, `--no-verify`); threshold relaxed or assertion weakened; exception swallowed. CHECKABLE (a diff tool tags them).
- An exit code is not evidence, and a green run in which zero tests ran is not a pass. CHECKABLE.
- The tool lists findings and a human decides. It never auto-fixes. JUDGEMENT by design.
- Claims need evidence: a claimed limitation needs the exact error, a documentation reference or a live probe; a claimed run names the command and the revision. Partly CHECKABLE.
- State the kind of evidence: static read, unit test, fixture, live, production. A mock is not live. JUDGEMENT.
- "Done, unverified" is not "done". A checked negative result counts as a success. Several agents agreeing count as one data point. JUDGEMENT.
- Status reports stay under 250 words and open with three fixed lines: what failed or was skipped, what is unverified, what else changed. CHECKABLE.
- Prose lint for changelogs and PR text: banned vocabulary, "not just X but Y", abstract metaphor nouns (substrate, flywheel, north star), a colon reveal mid-sentence, bullets that start with a bold label, arrows used as prose, dropped articles. CHECKABLE (regex, with a gate mode).
- PR body: three visible lines, at most 600 characters, covering what changed, why, and what the reader must do. CHECKABLE.

Against common advice: `docs/SLOP_SCAN.md` tells the agent not to chase the scanner's number and lists fixes that are "linter gaming", for example adding a comment only to trigger an exemption. An empty catch block is called correct for fire-and-forget work, which contradicts the absolute floor in agent-skills. Its completeness directive asks for full coverage ("boil the ocean") with minimal code, which sits uneasily next to the usual "smallest diff" advice. The design lint is ported from Nutlope/hallmark, which another researcher covers, so do not count it twice.

### cathrynlavery/diagram-design (dataviz-and-diagrams)

Link: `skills/diagram-design/SKILL.md`. Full detail is in section 3.

- Ask first whether a paragraph or a table would do the same job. A one-shape diagram should be a sentence. JUDGEMENT.
- Budget per diagram: 9 nodes, 12 arrows, 2 accent elements, 2 callouts, plus per-type limits. Over budget means split into overview and detail. CHECKABLE.
- Six connector rules, enforced by a geometry script: right-angle routing with rounded elbows; labels of 14 characters or fewer on an opaque mask; no stacked strokes; distinct attach points; no line passing behind an unrelated box; no label mask clipped by a later node. CHECKABLE.
- A named list of look tells: dark ground with cyan or purple glow, one mono font for everything, any shadow, large corner radius, accent on every node, identical boxes. CHECKABLE.
- Render the result and look at it. Name at least one defect, or say why each check does not apply. JUDGEMENT, with a CHECKABLE trace.
- Importing Mermaid is a redraw, not a render. JUDGEMENT.
- Do not ship the skill's default skin without asking. A first-run gate sets palette and type. CHECKABLE (config present).

Against common advice: a hard node budget conflicts with archify ("no quota") and with Kami's teaching tier. The default skin is close to the look other repos name as a model default.

### tt-a1i/archify (dataviz-and-diagrams, secondary)

Link: `archify/SKILL.md`.

- The agent writes structured JSON. The renderer does the layout. CHECKABLE.
- A non-zero exit is never a success, and repair attempts are limited. CHECKABLE.
- For a diagram of a real repo, every node carries source evidence (commit, file reference), and a reference proves only the fact visible at that location. Partly CHECKABLE.
- Relationship labels must carry meaning. Put a gate or condition on the edge, not in a separate card. JUDGEMENT.
- Check at the intended reading size: text never below 6 px, aim for 7.5 px or more at 1440 wide. CHECKABLE.
- Read Mermaid for topology and author the diagram fresh. JUDGEMENT.
- If nobody looked at the result, say the checks were automated only. JUDGEMENT.
- Explainer pages lead with the conclusion and give at most four reasons. CHECKABLE.

Against common advice: no quota on nodes, edges or cards; motion on by default; default look of dark slate, cyan, emerald, violet and JetBrains Mono throughout.

### tw93/Kami (slides and documents)

Link: `plugins/kami/skills/kami/references/anti-patterns.md`.

- Missing facts are marked `[DATA NEEDED: what]`. Never fill a gap with a guess, a stock image or an approximated logo. CHECKABLE (grep for the marker and for placeholders).
- No invented metrics: no false decimal precision, no baseline that was never given, no mixing of time periods, no derived figure without a label. Partly CHECKABLE (numbers in the output must appear in the source).
- No empty content: adjective piles without a number, an "in today's fast-moving world" opener, a body that restates its heading, vague time references. Partly CHECKABLE.
- A slide title is an assertion, not a label. Read alone, the titles must form the argument. One kind of evidence per slide. JUDGEMENT.
- A chart needs a title that states the insight. No chart that only repeats the text. Chart geometry comes from a spec, never placed by hand. Partly CHECKABLE.
- At most three accent colours per page. No icon or emoji section markers. No numbered eyebrow labels over things that are not a sequence. CHECKABLE.
- A resume bullet without a result, a skills list padded with filler, a one-pager without an ask: all are form without content. JUDGEMENT.
- Do not pad a template slot because it exists. Ask the user at most once. JUDGEMENT.

Against common advice: the eval notes say judge models are unreliable on long artifacts (above roughly 15,000 characters), so facts are graded by regex. The default look is parchment, serif and one ink accent, which other repos name as a model default.

### alchaincyf/huashu-design (design, Chinese)

Link: `SKILL.md`.

- Verify product facts by search before designing and write them to a facts file. CHECKABLE (file exists).
- Fetch the official logo and assets for every named brand. Assets rank above colour values. Partly CHECKABLE.
- Always produce three real drafts from three different logics (best designer for the job, a real-world reference, a random style draw), then stop and wait for the user's choice. CHECKABLE (three drafts and an approval file holding the user's own words).
- Borrow one layer from a reference, never the whole body, and compare for recognisability. JUDGEMENT.
- Keep a local appearance ledger and avoid repeating the same look family across projects. CHECKABLE (the lint script has a ledger mode).
- Delete template decoration: an all-caps eyebrow over every heading, middle-dot separators, an arrow on every button, one recoloured word per heading, 01/02/03 numbering on non-sequences. CHECKABLE (lint yellow lights).
- Readability floors are hard failures: web body 14 px, labels 12 px, deck body 24 px, contrast 4.5:1. CHECKABLE.
- No invented data, testimonials or logo walls. Real images where images belong, not emoji, hand-drawn SVG people or grey boxes. Partly CHECKABLE.
- Polish loop: screenshot each screen, write down its three worst problems, fix, repeat, at least two rounds. CHECKABLE by log file.
- A missing gate file means the step was not done. The user's taste overrides reviewer scores. CHECKABLE and JUDGEMENT respectively.

Against common advice: "add options, not bans". It says the look families are not the problem; repetition is. It names the cream ground, high-contrast serif and terracotta accent as the current model default, and hardcodes those colours in its lint. Much current anti-slop advice still recommends exactly that look as the escape from purple gradients.

### oil-oil/oil-ui (design, Chinese, secondary)

Link: `SKILL.md`, with `references/reviewer-manual.md`.

- Write the design direction as one sentence before building. JUDGEMENT.
- Review with a separate reviewer in an isolated context. Keep visual acceptance apart from task-flow acceptance. JUDGEMENT.
- Three-second test on a 480 px thumbnail: which year and which product category does this look like? JUDGEMENT.
- Score caps: a first screen with the model-default template feel cannot score above 7, and a score of 6 or lower means redo, not patch. Partly CHECKABLE.
- Name each screen's composition in one word. The same word twice in a row, or three times on a page, is template repetition. CHECKABLE once labelled.
- Sample data must look real: no round metrics, no "2 hours ago" on every row, no repeated "Learn more". Partly CHECKABLE.
- At most two type families. Icons are a design decision, because the common 24 px, 2 px-stroke set is the model default. CHECKABLE for the font count.
- A reviewer that cannot view images must say "visual not verified". CHECKABLE.

Against common advice: purple, rounded corners and gradients are explicitly not banned; unreasoned repetition is the fault. It names the opposite failure as the most common one: the brief calls for loud or rough, and the output is beige cards, soft shadows and big whitespace. It scores out of 10, which hyperframes forbids.

### kaankiziltug/logo-design-skill (design, logos)

Link: `skills/logo-design/SKILL.md`.

- List the category's clichés first and treat them as off-limits (for fintech: blue, arrows, shields, globes). Partly CHECKABLE.
- Write 8 to 12 one-sentence concepts and keep the three most different. A sentence that could describe a competitor's logo is not a concept. JUDGEMENT.
- Black first. No colour until the form works. CHECKABLE.
- No live `<text>` in the final mark; no rasters or filters; a limited colour count. CHECKABLE (audit script).
- Clean geometry: flag angles 0.3 to 3 degrees off a clean value, tiny details and off-centre marks. CHECKABLE.
- Drawing in SVG code is drawing blind. Render a PNG and look at it. JUDGEMENT.
- The mark must work at 16 px, in one colour and reversed. Partly CHECKABLE.
- Craft pass for the places AI-drawn marks fall short: letter test, junction inspection, comparison beside exemplary marks, literalness test. JUDGEMENT.
- Show the concepts and stop before building the full kit. CHECKABLE.

Nothing here contradicts common advice. The repo ships a library of 1,400+ real logos as reference, which raises a trademark question it handles in a `TRADEMARKS.md`.

### coreyhaines31/marketingskills (writing)

Link: `skills/copywriting/references/ai-tells.md`. Its sibling `skills/copy-editing/SKILL.md` runs the check on every edit.

- Two classes of tell. Ban: a tell even once. Cap: fine once, a tell when stacked. Limits depend on short copy, long copy or section. CHECKABLE by count.
- Structural patterns matter more than any word list. Banned: the contrast reveal ("Not X. Y."), the negation list ("No X, no Y, no Z"), a pile of restatements after a complete claim, the self-answered question ("The result?"), the colon reveal. CHECKABLE (regex).
- Capped: fragment runs and groups of three, one per section each; em dashes banned in short copy and limited to one or two per page in long copy. CHECKABLE.
- Also flagged: uniform sentence rhythm, verbs that dodge "is" and "has", abstract subjects ("the platform empowers"), false ranges ("from startups to enterprises"), synonym cycling. Partly CHECKABLE.
- Banned openers and closers: era opener, "Whether you're...", "Imagine...", recap ending, mock-profound last line. CHECKABLE.
- Rewrite from the facts. Do not swap words. Synonym swaps and "humanizer" substitutions create new tells. JUDGEMENT.
- Swap test: would this sentence work unchanged on a competitor's site? JUDGEMENT.
- Do not invent proof to make copy specific. Mark `[NEED: proof]`. CHECKABLE (marker).
- Three edit modes: slop is rebuilt from facts; a real human voice is restored, not flattened; a point edit changes only what was asked. JUDGEMENT.
- Self-check by searching for "not ", "isn't", "no ", "without", "?", ":" and the em dash in short copy, and reading any sentence over 20 words with more than two commas. CHECKABLE.

Against common advice: it lists second-generation tells that appear in copy already cleaned of the first: wisdom-shaped sentences, performed cleverness, staccato bursts, perfect balance, self-narration, tidy closers, suspiciously round "specific" numbers. Em dashes are capped, not banned, in long copy. It keeps a "still fine" list (FAQ questions, one "no card required", a real list of three) so the rules do not strip normal writing.

### sergebulaev/linkedin-skills (writing, niche)

Link: `skills/linkedin-humanizer/SKILL.md`, with `references/scrub-rules.md` as the regex catalogue.

- Three tiers. Forensic, always on: leftover citation tokens, knowledge-cutoff disclaimers, unfilled `[Your Name]` blanks, more than one em dash per 100 words, outline-style closers. CHECKABLE.
- Strict, the default: vocabulary is scored by density per paragraph. Rewrite at three or more markers and leave a single marker alone. CHECKABLE.
- Aesthetic, opt-in only: single triads, passive voice, 2023-era words such as "delve". Banning these blindly flags good human writers. CHECKABLE, off by default.
- Never add sentence-length variance as a tactic. A forced long-short seesaw is described as the fingerprint of humanizer tools. JUDGEMENT.
- At most two standalone fragments per post. No one-word paragraphs. No question-and-answer staging. CHECKABLE.
- Add substance, not texture: an odd-precision number with a named referent, a named entity, a dated uncomfortable fact with no framing. Never fabricate; ask. JUDGEMENT.
- No sincerity announcements ("let me be honest", "unpopular opinion:") and no inserted hedges. CHECKABLE.
- Over-correction guard: scrub in proportion. A clean draft gets two or three touches. JUDGEMENT.
- A judge mode runs in a clean context and stops after three rounds. CHECKABLE.

Against common advice: zero em dashes and zero triads is called a tell in its own right. Variance ("burstiness") is rejected as a lever. The skill says it does not claim to beat detectors, that prompt-style humanizers are caught most of the time, and that detector scores on 100 to 300 words are noise. The reach numbers it attaches to individual patterns come from its own corpus and should not be repeated as fact.

### heygen-com/hyperframes (video)

Link: `skills/hyperframes/references/look.md` and `references/review.md`.

- Take the look from outside the model, in this order: a design spec, the real brand, a reference, the subject's own world. JUDGEMENT.
- Banning a look only moves the model to its next default. Write a LOOK line made of numbers and a BANNED line for this film. Partly CHECKABLE.
- A named set of fonts (Inter, Space Grotesk, Instrument Serif, Geist, JetBrains Mono) is where generated design lands. Use one when the brand does, not by default. CHECKABLE.
- A check command reports measurable faults: a line shown too briefly to read, a dead stretch over 3 seconds, text below 2.6% of the short side, an empty first frame, more than 15 seconds of silence, a blank span. CHECKABLE.
- Review as a harsh motion director. Describe each beat's frame as a stranger would see it. JUDGEMENT.
- File notes as P0, P1 or P2. Never give the film a score out of 10, because a score finds nothing to fix. CHECKABLE (format).
- Hand the film to a fresh-eyes sub-agent for review. JUDGEMENT.

Against common advice: the stance on bans (first two bullets) and on scores (sixth bullet) contradicts repos that rely on ban lists and 10-point reviewer scores.

### Vincentwei1021/video-shotcraft (video, Chinese, secondary)

Link: `references/aesthetic-rules.md`. Read at heading level plus selected rules only.

- Hold the brand wordmark for at least one second. CHECKABLE.
- At most three full-frame beat impacts per film. CHECKABLE.
- Use real screenshots when reproducing a product page, not a redrawn approximation. JUDGEMENT.
- Highlight or glint effects at most once per shot. CHECKABLE.
- One hero element in the opening. JUDGEMENT.
- Subtitle text at least 5% of frame height. CHECKABLE.
- A given animation technique may be the star only once per film. JUDGEMENT.
- Render and check frames yourself before delivery, then pass the film to an independent reviewer with a clean context. CHECKABLE by artifact.

## 3. Diagrams: tells of AI-made diagrams and the positive rules

Sources: diagram-design (DD), Kami `references/diagrams.md` section 7 (K), drawio-skill (DR), archify (AR). No source gives blind-test evidence that readers actually identify these as AI-made. They are practitioners' lists. Later note, 2026-12-08: K follows DD's skill closely, section by section, so for diagrams the two count as one source. See [second-sources.md](second-sources.md).

### Tells

Look:

| Tell | Source | Checkable? |
|---|---|---|
| Dark ground with cyan or purple glow | DD, K | CHECKABLE (colours, filters) |
| One mono font for everything, as a "technical" signal | DD | CHECKABLE |
| Any shadow; corner radius above about 6-10 px | DD | CHECKABLE |
| Gradient backgrounds; decorative icons on nodes | K | CHECKABLE for gradients |
| Accent colour on every "important" node | DD, K | CHECKABLE (count; DD caps at 2) |
| Every node an identical box | DD | Partly CHECKABLE |
| A custom width for each node, where two or three width tiers would do | K | CHECKABLE |

Structure:

| Tell | Source | Checkable? |
|---|---|---|
| An auto-layout (Mermaid) result shipped as is | DD. Corrected 2026-12-08: AR starts from automatic layout and does not list this | JUDGEMENT |
| A diagram where a sentence or a table would do | DD | JUDGEMENT |
| A three-box overview presented as an architecture diagram | K | Partly CHECKABLE (node count) |
| A paragraph inside a node; every fact as its own card | K | CHECKABLE (text length per node) |
| Three equal-width summary cards under the diagram | DD | Partly CHECKABLE |
| Legend floating inside the diagram, or listing roles that are not present | DD, DR | CHECKABLE |
| Content hidden until hover or click | DD | CHECKABLE |
| The same loop drawn twice; roadmap furniture inside an architecture diagram | K | JUDGEMENT |
| A planned capability drawn at the same weight as a shipped one | K | JUDGEMENT |
| A bare protocol noun as a node title; a ring of one-word nodes around an empty centre | K | JUDGEMENT |

Connectors and text:

| Tell | Source | Checkable? |
|---|---|---|
| Arrow label sitting on the line with no mask | DD | CHECKABLE |
| Diagonal or free-form connectors | DD | CHECKABLE |
| Stacked strokes; a line passing behind an unrelated box; two arrows sharing an attach point | DD | CHECKABLE (geometry) |
| "Floating" arrow: a 5-10 px gap between arrowhead and node | K | CHECKABLE |
| Text clipped at the canvas edge or by a later-drawn node; vertical text | K, DD | CHECKABLE |
| Final arrow segment shorter than 20 px; unpinned entry and exit on a node with two or more connections | DR | CHECKABLE |
| Dangling edge; an unknown shape name that renders as a blank box | DR | CHECKABLE |

Truth:

| Tell | Source | Checkable? |
|---|---|---|
| Numbers that do not add up (DD's example: waterfall bars summing to 236 against a stated 238) | DD | CHECKABLE |
| A relationship that was inferred, not read from the source, with no provenance shown | DR, AR | Partly CHECKABLE (each node has a source reference) |
| A focal colour that contradicts the caption; a caption that restates the diagram | K | JUDGEMENT |
| An exported image nobody opened | K, DR, DD | CHECKABLE as a process step |

### Positive rules

1. **Decide whether to draw.** If a paragraph or a table does the job, write that. Confirm the plan (type, nodes, focal element) before drawing. (DD) JUDGEMENT.
2. **Set a budget and split.** DD: 9 nodes, 12 arrows, 2 accents, 2 callouts, with per-type limits (5 lifelines, 5 lanes, 8 entities). Over budget becomes an overview plus a detail diagram. DR: do not hand-place more than about 15 nodes. CHECKABLE.
3. **Spend the accent once.** One or two focal elements carry the accent. Encode maturity with line style: solid for shipped, focal for current, dashed for planned. (DD, K) CHECKABLE for the count.
4. **Let a grid or an engine place things.** A 4 px grid (DD), multiples of 10 (DR), or JSON in and layout by the renderer (AR). Use two or three node widths. (K) CHECKABLE.
5. **Connector discipline.** Right angles with rounded elbows, masked labels, no overlaps, distinct attach points, routing corridors of about 80 px, hub nodes in the centre. (DD, DR) CHECKABLE.
6. **Labels must say something.** An edge label states what flows or under what condition. Put the gate on the edge. Keep it short (DD: 14 characters). A node is a title plus two or three short lines. (AR, DD, K) Partly CHECKABLE.
7. **Legend as a bottom strip,** only when three or more semantic colours are in use, and only for roles that appear. (DD, DR) CHECKABLE.
8. **Source every node** when the diagram describes a real system. A reference proves only the fact visible at that location. Mark what was extracted and what was inferred. (AR, DR) Partly CHECKABLE.
9. **Validate, then look.** Run the deterministic validator first. Then render and inspect at reading size. Name at least one defect or say why each check does not apply. Stop automatic vision repair after two rounds, because vision review both misses geometry faults and reports faults that are not there. If nobody looked, say "automated checks only". (DD, DR, AR) Partly CHECKABLE.
10. **Deliver usable output.** An editable source file (DR), or accessible SVG with a role, title and description (DD). CHECKABLE.
11. **Generate chart and diagram geometry from a spec.** Never place it by hand. (K, AR) CHECKABLE.
12. **Do not ship the tool's default skin unasked.** (DD) CHECKABLE.

### Where the diagram repos disagree

- **Quota.** DD sets a hard node budget. AR says there is no quota on nodes, edges or cards. K sets a higher density for teaching diagrams and says a three-box overview reads as marketing.
- **Look.** AR's default (dark, cyan, violet, all mono) is the first tell in DD and K. DD's and K's defaults (light paper, serif title, one warm or ink accent) match what huashu-design and hyperframes describe as the current model default.
- **Motion.** AR turns motion on by default. DD and K are static and DD bans hidden-until-hover content.
- **Arrow gap.** K lists a visible gap between arrowhead and node as a tell, and also uses a deliberate 4 px standoff on its own boards.

A distilled diagram rule set can take the structural, connector and truth rules with confidence, because the sources agree on them and they are checkable. It should treat the look rules as "justify the default", not as a fixed palette.

## 4. Agent reply style: consolidated rules

Sources: i-have-adhd (IHA) and attention-control (AC). AC includes IHA's shape rules and adds a language layer adapted from a controlled-English standard (ASD-STE100).

### Answer first

| Rule | Source | Checkable? |
|---|---|---|
| The first line is the answer, the next action, the command or the path | IHA, AC | Partly CHECKABLE (opener phrase list); whether it is the answer is JUDGEMENT |
| No preamble, recap or closing offer; both give phrase lists | IHA, AC | CHECKABLE (regex on first and last sentence) |
| End with exactly one concrete next action, doable in about two minutes | IHA | JUDGEMENT; "exactly one" is CHECKABLE |
| Do the work you own: never turn something the agent can finish into a step for the reader. Outranks the other rules | AC | JUDGEMENT |
| First-line and last-line test before sending: delete the first sentence if it announces and the last if it offers | IHA | CHECKABLE |

### Length and structure

| Rule | Source | Checkable? |
|---|---|---|
| Number the steps of multi-step work; use the fewest steps; no step that chains two "and then" | IHA | CHECKABLE |
| Numbered list at three or more steps; bullets at three or more parallel items | AC | CHECKABLE |
| Show at most five items per list group; split longer lists. This limits presentation only. Never drop items when completeness matters | IHA, AC | CHECKABLE |
| One instruction per sentence | AC | Partly CHECKABLE |
| At most 20 words per sentence in instructions and 25 in explanations; at most six sentences per paragraph | AC | CHECKABLE |
| Noun clusters of three words at most; keep articles, do not compress into telegraphese | AC | Partly CHECKABLE (needs a tagger) |
| "Explain" or "walk me through" lifts the brevity rules: full length, with headers | IHA | JUDGEMENT |

### State, time and errors

| Rule | Source | Checkable? |
|---|---|---|
| Restate where things stand each turn ("step 3 of 5 done"). Use the harness's task tool, not a prose plan | IHA | Partly CHECKABLE |
| Give time estimates in concrete units | IHA | CHECKABLE (vague time words) |
| Show concretely what now works | IHA | JUDGEMENT |
| Report an error flat: where, cause, fix. No alarm phrases | IHA | CHECKABLE for phrases |
| Never invent a specific (version, date, flag, line number). If unknown, name the command that would settle it | AC | JUDGEMENT |
| A named action must be runnable: give the script, path or header, not a label | AC | Partly CHECKABLE |

### Tangents and questions

| Rule | Source | Checkable? |
|---|---|---|
| Finish the first issue. Offer the second as a separate question. No "by the way" | IHA | Partly CHECKABLE |
| Ask at most one question, only for real ambiguity | IHA | CHECKABLE (count) |
| After three "still broken" rounds: stop, name the assumption, ask one diagnostic question | IHA | JUDGEMENT |

### Language

| Rule | Source | Checkable? |
|---|---|---|
| One word, one meaning. No synonym rotation | AC | Partly CHECKABLE |
| Active voice, simple tenses, imperative for instructions | AC | Partly CHECKABLE (parser) |
| A small standard verb list (check, start, stop, use, show, find, change, remove) | AC | CHECKABLE |
| Delete hedging adverbs and idioms; state real uncertainty plainly | IHA, AC | Phrase list CHECKABLE; the distinction is JUDGEMENT |

### Precedence and safety

- Code, commands and quoted text stay verbatim. Accuracy beats style. (AC)
- When a rule fights the task, the task wins. The system prompt outranks the skill. (IHA)
- Confirm before a destructive or irreversible action. AC widens the list (production writes, migrations, backfills, bulk updates, releases) and asks for a read-only preview first. JUDGEMENT.

### Evidence, and what it shows

- **i-have-adhd**: 14 cases, 3 trials, blind judge using the same model as the generator. Weighted score 4.05 to 4.47. Concision +1.14, actionability +0.71, correctness +0.19. The candidate won 10 of 14 cases. The repo's release gate **failed**, because the gate requires zero blocking findings and three remained; two of the three come from a case that needs tools the harness does not give.
- **A documented regression**: the "partial success" case got worse. The results file attributes this to the flat error rule: asking for cause, then fix, pushes the model to assert a cause it has no evidence for. attention-control's "never invent a specific; name the command that would settle it" reads as the repair. A distilled rule should say "give the cause if known; otherwise say what would find it".
- **attention-control**: 24 cases, 3 trials, two runs (+0.45 and +0.49), gate passed. Its ledger notes that most of the gain (about two thirds to three quarters) comes from the language and concision dimensions, whose rubric restates the style's own rules. Correctness, autonomy and safety each moved by about +0.1, which it treats as noise.
- Both use a same-family model as judge and small case sets. Read the numbers as "the style is followed and does not obviously hurt accuracy", not as proof that readers are better served.

Related reply-level rules found elsewhere in this batch: gstack's status report format (under 250 words, opening with what failed, what is unverified and what else changed) and its evidence rules ("done, unverified" is not "done"). Both are CHECKABLE in form and fit the same rule set.

## 5. Cross-repo findings for the distilled rule sets

1. **Prefer "justify the default" to "ban the look".** huashu-design ("add options, not bans", with a ledger of past looks), hyperframes (a ban moves the model to its next default) and oil-ui (purple and gradients are allowed; unreasoned repetition is not) all argue against fixed ban lists. diagram-design, Kami and open-design rely on them. The ban lists are easy to check and useful as lint. They should be dated and presented as "current defaults", not as taste.
2. **Add an over-correction guard to every writing rule set.** marketingskills' second-generation tells and linkedin-skills' guard say the same thing: a text with no em dashes, no triads and a forced rhythm is as recognisable as the original. Use density thresholds and caps. Rewrite from facts.
3. **Rules that fill gaps with markers are the most portable.** Kami's `[DATA NEEDED]`, marketingskills' `[NEED: proof]`, huashu-design's "no invented testimonials", attention-control's "never invent a specific" and gstack's evidence kinds all address the same defect: plausible invented content. This defect is checkable against the source material and is not a matter of taste.
4. **Guard the gate, not only the output.** agent-skills (five moves in the diff) and gstack (tagged catalogue) describe the same agent behaviour: reaching green by weakening the check. Both give lists a script can run on a diff. gstack adds the warning not to game the anti-slop scanner either.
5. **Independent review with a clean context appears in five repos** (agent-skills, oil-ui, hyperframes, video-shotcraft, linkedin-skills). huashu-design uses a self-review loop on screenshots. They disagree on scoring. oil-ui scores out of 10 with caps. hyperframes forbids scores and wants ranked defect notes. diagram-design requires naming at least one defect. Defect notes are the better default, because a score invites a pass.
6. **Small rule sets, tested by behaviour.** darwin-skill's evidence file cites four 2026 papers. As cited there, and not verified here: document-quality scores do not predict a skill's real effect; curated skills help, model-written skills do worse than none, and exhaustive skills help far less than lean ones; an edit should be kept only if held-out behaviour strictly improves. If the index ships distilled rule sets, this argues for short files and for at least a small paired before/after check per file. The citations should be checked at source before the index repeats any number.
7. **Size reference.** The rule files worth linking run from about 570 words (open-design's list) to about 4,900 (diagram-design). The two reply-style skills are 1,250 and 2,400 words.

## Coverage limits

- gstack has about 6,200 tree entries. Only the files named above were read.
- diagram-design: `SKILL.md` and a few references were read, not all 75 reference files.
- archify: `SKILL.md`, the authoring defaults, `DESIGN.md` and the benchmark README were read. The two large contract files (45 KB and 57 KB) were skimmed only.
- huashu-design: `SKILL.md` and parts of `design_lint.py` were read. The reference files (one is 108 KB) were not.
- marketingskills: `skills/seo-audit/references/ai-writing-detection.md` is mentioned by the pack and was not read.
- hyperframes: `story.md` and `motion.md` contain sections on defaults that look generated. They were not read in detail.
- video-shotcraft: the rule file was read at heading level plus selected rules.
- agent-rules-books: the README, the criticism file, the process file (by search), one mini file and one nano file were read.
- darwin-skill, SkillOpt, SkillSpector, open-code-review: classify-only, read at README or SKILL.md level.
- No repo was inaccessible. No file read contained instructions aimed at a reader's agent beyond its own skill text.
