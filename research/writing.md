# Research report: AI-sounding writing (prose)

Domain: prose only (not code, not UI). Compiled 2026-12-07.

## How this was done, and what it is worth

- 38 GitHub repos were read through the GitHub API only (nothing cloned, installed or executed), plus the Wikipedia page "Signs of AI writing". 9 repos were read in depth, 14 skimmed (README, main rules file, any eval or results file), 15 more at README level (language-specific repos, Spanish search results, and 4 candidates that were not in the brief).
- Stars and licences come from `gh api repos/OWNER/REPO` on 2026-12-07. "NOASSERTION" means GitHub could not classify the licence file; I say what the file actually contains where I read it.
- Everything in the repos was treated as data. Several READMEs contain install or "run this" instructions aimed at agents; none were followed.
- Counts in the pattern catalogue use 19 sources (18 repo rule sets or tools, plus Wikipedia). They come from a term-presence check over the rule files I saved, corrected by my reading notes. They are lower bounds. sloptrim's pattern file and vale-ai-tells' rule files were read in a follow-up, and 24 rows were corrected (section 8.4); slop-guard's rule sources are still unread.
- Raw consensus overstates independent agreement. Much of the ecosystem descends from two roots: Wikipedia → blader/humanizer → many, and stop-slop + tropes.fyi → several. A pattern at "16/19" may be three or four independent observations copied a dozen times.
- A follow-up on the same day added three deep reads (conorbronsdon/avoid-ai-writing, tbhb/vale-ai-tells, seyedehsanhadi/sloptrim). Results are in section 8; the rows they change were edited in place.
- Research figures (2025 and 2026 papers, vendor studies) are reported as the repos cite them. I did not verify them independently. Wikipedia was read through a summarising fetcher, so its content here is paraphrase.

Source abbreviations used below:

| Abbr | Source | Abbr | Source |
|---|---|---|---|
| BL | blader/humanizer | SD | stephenturner/skill-deslop |
| SS | hardikpandya/stop-slop | ST | seyedehsanhadi/sloptrim |
| PY | petergyang/no-ai-slop | SG | eric-tramel/slop-guard |
| AH | AIScientists-Dev/academic-humanizer | VA | tbhb/vale-ai-tells |
| SE | Nanako0129/sepia | FH | FeedHive/ai-slop-detector |
| TN | hexiecs/talk-normal | ED | etodanik/deslop |
| CU | theclaymethod/unslop | MU | MohamedAbdallah-14/unslop |
| HH | harshaneel/humanize | PA | sam-paech tools (4 repos, counted once) |
| MS | mshumer/unslop (writing profile) | WP | Wikipedia: Signs of AI writing |
| RR | realrossmanngroup/no_ai_slop_writing_rules | | |

---

## 1. Repo table

Sizes are approximate word counts of the main rules file (plus the references it loads). "Evidence" means something beyond before/after examples written by the author.

### Candidates from the brief

| Repo | Stars | Licence (API) | Format | Rules size | Tests / evals / evidence | Verdict | Include? |
|---|---|---|---|---|---|---|---|
| blader/humanizer | 77,988 | MIT | Skill | 5,400 (bloated but well ordered) | No evals. Cites Wikipedia and one arXiv paper. Changelog only. | The canonical list. v4 ranks 26 patterns strongest-first, marks weak-alone signals, and has a "when not to act" section. Third-party tests are lukewarm: it changed meaning or facts more than fact-preserving rivals (see section 5). | Yes. Reference entry; note the lack of evals. |
| hardikpandya/stop-slop | 19,483 | MIT | Skill | 360 + 1,600 refs | None. | Compact and memorable, but absolutist: delete all adverbs, never passive, no em dashes, no three-item lists, no Wh- sentence openers. Several of these contradict the evidence. | Yes, with a caveat about absolutism. |
| petergyang/no-ai-slop | 14,056 | MIT | Skill | 1,700 + 500 checklist | "eval.md" is a self-check list, not an empirical eval. | Best compact skill. Balanced: preserve voice, minimum effective edit, keep hedges and "empty" adverbs when they carry voice. Detect mode names patterns with quotes and refuses to guess authorship. | Yes. Top pick for a short skill. |
| AIScientists-Dev/academic-humanizer | 7,275 | NOASSERTION (file is MIT text with an added attribution paragraph) | Skill | 2,400 | Before/after examples only. | blader derivative with useful academic layers: over-claiming verbs, novelty padding, citation dumping, a "preserve" layer (evidence-tied hedges, passive, "we"), claim-evidence discipline. States it is not for evading AI-use disclosure. | Yes, as the academic entry. |
| Nanako0129/sepia | 4,056 | MIT | Skill + plugins | 2,700 + over 12,000 in references (bloat; loaded on demand) | One behavioural eval with graders, CI, a large research ledger. | The most research-grounded source. States it is tuned to pass no detector. Unique: calibration ("aim at the band, not the opposite pole"), what to add back, deletion and reversion tests, false-positive whitelist, discourse checks. Heavy. Many 2026 citations I could not verify. | Yes. Best source for evidence and overcorrection. |
| hexiecs/talk-normal | 1,897 | MIT | System prompt (EN + ZH) | 545 | 10-question length test (about 72% fewer characters; measures length, not quality). A documented regression log for one rule across versions. | Targets chat behaviour, not documents. The regression notes are the best public evidence on how to phrase anti-slop rules so models obey them. | Yes, as the chat-behaviour entry. |
| theclaymethod/unslop | 1,309 | None (no licence file; frontmatter claims MIT) | Skill + scanner + evals | 300 router + about 13,000 in packs and phrase lists | Adversarial evals in CI, a red-team critique of itself, published results that say "BETA" and "comparative claim not yet revalidated". | Most self-critical project. Found that its own output had become a detectable "anti-slop register" and added rules against it. Strong minimal-edit contract. No licence means its text cannot be reused. | Yes, link only. Do not derive text. |
| harshaneel/humanize | 664 | MIT | Skill | 5,600 + 4,000 (bloat) | Self-scored benchmark; admits detectors still read the output as 99 to 100% AI. | Detector evasion is the stated purpose: detector-scored best-of-N, synonym swaps to lower detector scores, disfluency injection, positioned against commercial "undetectable" tools. Also advises "plausible-specificity frames", which is fabricated experience. | No. Evasion tool. A few self-check ideas are noted in section 4. |
| mshumer/unslop | 576 | MIT | Generator tool | 240 (skill) + 565 (prebuilt writing profile) | Method is empirical (samples about 100 outputs and derives the avoid-list). No quality eval. | Not a rules file. Generates a model- and domain-specific avoid-list from sampled outputs. The method is the contribution. Requires running code. | Yes, as a method/tool. |
| Wikipedia: Signs of AI writing | n/a | CC BY-SA 4.0 | Editorial guide | Very long (about 250,000 characters) | Cites peer-reviewed work; maintained by editors who review AI text daily. | The root source. Now includes "Signs of human writing", "Ineffective indicators" and "Historical indicators", which retire several tells that popular repos still ban. | Yes. Primary source. |
| realrossmanngroup/no_ai_slop_writing_rules | 721 | None | Rules file + voice profile | 900 + 1,250 + 2,700 | None. | One author's house rules. Good rules on fabrication, dramatic headings and process narration. The reference file takes thresholds from humanizer vendors and cites figures I could not trace. No licence. | Optional link only. Not a source to derive from. |
| stephenturner/skill-deslop | 453 | MIT | Skill | 1,200 + 5,400 refs | None. | Openly derivative: stop-slop plus the tropes.fyi catalogue plus a scientific-writing register. Its value is the bundled tropes list. | No as a separate entry. Credit tropes.fyi (Ossama Hassanein) as an upstream source instead. |
| seyedehsanhadi/sloptrim | 443 | Apache-2.0 | Local linter + hooks + skill | 3,250 skill; pattern file 7,500 words; 71 patterns in 7 groups (62 with a detector, 48 of them scored) | 279 tests; benchmark on a published human-vs-machine dataset with ROC-AUC and false-positive rates; ethics file; changelog records each false-positive fix with counts on human text. | Most honest linter. Reports that at its default threshold it catches little (see section 5) and says it is not an authorship classifier. Its score is a capped sum that gives zero weight to em dashes, negative parallelism, hedge stacking, filler phrases and curly quotes, after measuring them on human text (section 8.3). Good rewrite guards (length cap, do not rewrite clean text). Caveats: designed to fire silently before delivering documents; a cleaning flag strips invisible characters; its "drastic" mode adds fragments and "And"/"But" openers, which other sources flag as the replacement tic. | Yes, as a linter, with the caveats stated. Pattern file and scoring read in full (section 8.3). |
| sam-paech/slop-forensics | 373 | MIT | Measurement tool | n/a | The tool is the methodology. | Counts over-represented words and n-grams per model against a human baseline. Default lists are fiction-biased and noisy. | Yes, as the measurement reference. |
| sam-paech/antislop-sampler | 361 | Apache-2.0 | Sampler | n/a | Paper (arXiv 2510.15061). | Backtracking sampler that suppresses banned phrases at generation time. Needs logit access, so local models only. | Yes, niche (local models). |
| sam-paech/auto-antislop | 217 | None | Fine-tuning pipeline | n/a | Same paper. | Generate, profile, ban, regenerate, then fine-tune. Re-derives the ban list each round because new slop appears after banning. No licence. | Link only. |
| sam-paech/slop-score | 44 | NOASSERTION (MIT plus Apache-2.0 and CC BY-SA parts) | Metric | n/a | Leaderboard over 300 outputs per model. | Score is 60% slop words, 25% not-X-but-Y, 15% slop trigrams. Does not measure structure. | Yes, as a metric, with that limit stated. |
| eric-tramel/slop-guard | 173 | MIT | Linter (CLI + MCP) | 24 rules | Weight-fitting tool and human-baseline benchmark scripts; no published accuracy. | Clean rule-based scorer at word, sentence, paragraph and passage level. One rule (copula chains) points the opposite way from the usual copula advice. | Yes, as a linter. |
| tbhb/vale-ai-tells | 152 | MIT | Vale rule pack | 170 rule files in 3 packs (137 core, 15 commit-message, 18 experimental); README 16,700 words | No accuracy data and no false-positive measurement on human text. Thresholds in the experimental pack come from cited research and a small validation set, by its own account. Discloses that an LLM wrote most rules. | Best documentation of substitution chains (the tic that replaces a banned tic) and of the late-2026 technical-prose dialect; the only commit-message rule set. All rule files read (inventory in section 8.2). Overreaches: every core rule is error level; it flags every em dash, en dash, double hyphen and clause-joining semicolon, every use of "earn", "mint", "ship" and "resonate", and nearly every "worth"; 48 rule messages tell the user to disable the rule for a named field. The opt-in experimental pack approximates sentence and paragraph uniformity, which its README says Vale cannot detect. | Yes, for docs and commit messages, as a pick-list of rules and not as a pack to enable whole. |
| FeedHive/ai-slop-detector | 121 | MIT | Skill + pattern JSON | 3,600; 120 patterns | None. | From a commercial social-media company; links its hosted checker. Heavy overlap with petergyang and Wikipedia. The social/LinkedIn category is its own contribution. | Yes, for social-post patterns only. |
| etodanik/deslop | 56 | MIT | Skill + scanner + A/B evals | 2,100 | Blind-judge A/B tests on its own passes, with numbers. | Best evidence per star. Shows a second pass makes text worse, that de-slopping creates new tells, and which checks survive across model releases. | Yes. Under-starred. |
| MohamedAbdallah-14/unslop | 203 | MIT | Plugin | 2,400; README 6,900 (marketing) | Self-measured: 21/21 blind LLM-judge preference; own rule counter. | Ships an "anti-detector" adversarial paraphrase mode and a detector feedback loop; README advertises zero scores on detectors. Its one useful datum: deterministic surface rewriting moved a detector score by 0.0 to 0.2 points. | No. Evasion tool. |
| s04/awesome-anti-slop | 0 | CC0-1.0 | Index | 191 resources | Lexical-similarity analysis of 70 skill files. | Neutral, alphabetical, no rankings, pinned revisions and licences. New and unstarred, but careful. | Yes, under related lists. |
| zhuyansen/awesome-humanizer-skills | 24 | NOASSERTION (file text is CC0) | Index | 316 repos | End-to-end test of 41 tools (36 produced a result), judged by one LLM. | Selection and grading are done by a model, not by hand. Lists detector-bypass tools next to writing tools with no exclusion. The cross-tool test is the useful part. | Yes, under related lists, with both caveats. |

### Found during the research, not in the brief

| Repo | Stars | Licence | Format | Evidence | Note | Include? |
|---|---|---|---|---|---|---|
| conorbronsdon/avoid-ai-writing | 6,581 | MIT | Skill + detector (npm, CLI, MCP, GitHub Action, generated Vale pack) | Measured by the maintainer with deterministic scripts on a hash-pinned corpus: per-rule firing rates on 903 human and 775 machine paragraphs with confidence intervals; composite-score ROC-AUC (0.50 by paragraph, 0.62 by document); 301 matched pairs of school essays by English-language learners; gate calibration on 376 human documents. Nothing validated by human readers for its rewrites. Full detail in section 8.1. | Read in full in the follow-up. The only project I saw that measures each rule against human text and publishes the result, including rules that fail and a composite score that does not work. Splits its word list into frequency markers and plain-clarity edits. States "signals, not proof" and refuses detector sponsors. Cost: a 5,456-word skill plus a 24,929-word reference it tells the agent to read in full. | Yes, for the evidence and the editing contract. Too large to recommend as a drop-in skill. |
| phuryn/work-humanizer | 147 | MIT | Skill | Blind test with four AI judges, per-text meaning-change audit, raw data published. | Focus on work writing where wording is a commitment. Its test shows the trade-off between "reads human" and "changed what was said". | Yes. |
| Aboudjem/humanizer-skill | 340 | MIT | Skill + CLI | CI; fact-check on rewrites. | 55 patterns, five voices. In the zhuyansen test it was the only detector that flagged structure in earnest. README level only. | Maybe. |
| miqdadbadjuber/anti-slop | 11,015 | MIT | Rulebook for coding agents | Before/after pairs. | Covers UI, copy and code comments together: 40 rules in three tiers. Relevant to the cross-domain index rather than prose alone. README level only. | Coordinator's call (cross-domain). |

---

## 2. Consolidated pattern catalogue

Count = sources that list the pattern as a tell, out of 19. CHECKABLE = a regex or word list can find it. JUDGEMENT = needs a reader. Many are both: a regex finds candidates, a reader decides.

### 2.1 Vocabulary

| # | Pattern | Examples | Sources | Count | Type |
|---|---|---|---|---|---|
| V1 | A list of over-used "AI words" (any list at all) | see word table below | all except TN | 18/19 | CHECKABLE |
| V2 | Stock filler and throat-clearing phrases | "It's worth noting", "In today's fast-paced world" | see phrase table below | 14/19 | CHECKABLE |
| V3 | Intensifiers and sincerity adverbs | "truly", "genuinely", "honestly", "simply", "fundamentally" | BL SS PY AH SE TN CU HH RR SD ST VA FH ED MU | 15/19 list them. PY, SE and BL say keep them when they carry voice. WP lists intensifiers as a sign of human writing. | CHECKABLE to find, JUDGEMENT to cut |
| V4 | Stacked formal connectives as sentence openers | "Moreover,", "Furthermore,", "Additionally,", "Notably," | BL AH SE CU HH RR ST VA FH ED MU PA WP | 13/19 (WP: transitions alone prove nothing) | CHECKABLE (density) |
| V5 | Brochure and travel-guide words | "nestled", "boasts", "breathtaking", "rich heritage", "vibrant" | BL AH SE CU HH ST VA PA WP | 9/19 (WP now files promotional tone under 2023 to 2025) | CHECKABLE |
| V6 | Second-generation vocabulary (what models moved to after the first lists spread) | "quietly", "load-bearing", "earns its keep", a feature that "lands" or "lives in", "Honestly?", "Look," | BL SE CU VA FH ED ST SD WP | 9/19 | CHECKABLE, ages fast |
| V7 | Academic markers | "elucidate", "underpin", "paves the way", "sheds light on", "novel", "to the best of our knowledge" | AH CU SE VA PA | 5/19 | CHECKABLE |
| V8 | Fiction slop | "barely above a whisper", "a shiver ran down", the name "Elara" | SE PA FH ST | 4/19 (ST: generic first names, fiction only) | CHECKABLE |
| V9 | Stiff or wordy constructions | "utilize", "in order to", "the fact that", "prior to" | PY AH CU HH RR SD VA FH ED PA | 10/19. WP says humans use these more than models do. | CHECKABLE; weak as a tell, fine as plain-style advice |

Word-level consensus (term appears in the source's list):

| Count | Words |
|---|---|
| 14 to 15 | delve (15), crucial (14), landscape (14), leverage (14) |
| 12 to 13 | robust (13), tapestry (13), pivotal (13), underscore (13), additionally/moreover/furthermore (13), foster (12), testament (12) |
| 10 to 11 | navigate (11), intricate (11), vibrant (11), transformative/revolutionize (11), multifaceted (10) |
| 8 to 9 | seamless, nuanced, utilize, comprehensive, paradigm, unlock/unleash (9 each); realm, harness, streamline, paramount, ecosystem, showcase (8 each) |
| 6 to 7 | game-changer, beacon, cutting-edge, meticulous, interplay, enhance (7 each); journey, elevate, boasts, nestled (6 each) |
| 5 or fewer | holistic, empower, quietly, load-bearing (5 each); garner (4) |

Phrase-level consensus:

| Count | Phrases |
|---|---|
| 14 | "it's worth noting" / "it's important to note" |
| 13 | "in today's [adjective] world/landscape" |
| 12 | "ever-evolving", "fast-paced", "digital age" |
| 11 | "let's dive in" / "deep dive" |
| 10 | "here's the thing"; "at its core"; "the truth is" / "the reality is" / "the real question is" |
| 9 | "at the end of the day" |
| 8 | "let me be clear" / "let me break this down"; "plays a crucial/vital/pivotal role" |
| 4 | "it turns out"; "whether you're X or Y" |

Paech's essay-domain lists (10 small models, measured against a human baseline) independently confirm much of the top of the table: crucial, furthermore, moreover, fostering, profound, robust, multifaceted, paramount, navigate, "plays a crucial/pivotal/vital role", "complex interplay", "nuanced understanding", "underscores the importance", "holistic approach", "cannot be overstated", "digital age".

### 2.2 Sentence-level rhetoric

| # | Pattern | Examples | Sources | Count | Type |
|---|---|---|---|---|---|
| S1 | Negative parallelism: a claim set up by rejecting an alternative nobody proposed. Includes the reversed order, the two-sentence split, and "rather than". | "It's not a tool, it's a mindset." "The answer isn't X. It's Y." | all | 19/19 | CHECKABLE for common shapes (Paech ships a regex; slop-score uses 10 surface and 35 part-of-speech patterns), JUDGEMENT for real contrasts |
| S2 | Inflated significance | "stands as a testament to", "marks a pivotal moment", "underscores the importance of" | BL SS PY AH SE CU HH RR SD ST VA FH ED MU PA WP | 16/19 | CHECKABLE |
| S3 | Dramatic fragments and staccato runs | "That's it. That's the whole thing." "No setup. No config. No hassle." | BL SS PY SE CU HH RR SD SG VA FH ED MU | 13/19. ST removed after the full read: it lists the absence of fragments as the tell (section 8.3). | Partly CHECKABLE (runs of very short sentences) |
| S4 | Throat-clearing, signposting, commentary about the text | "Here's what I mean:", "This distinction matters", "As you can see" | BL SS PY SE TN CU HH RR SD ST VA FH ED | 13/19 | CHECKABLE for stock phrases |
| S5 | Quotable last line: aphorism, mic-drop, kicker | "And that changes everything." "Clarity, not cleverness." | BL SS PY HH MS SD SG VA FH CU SE ED RR | 13/19 | JUDGEMENT (position-based heuristics help) |
| S6 | Grouping in threes by reflex, at phrase or paragraph scale | "fast, reliable, and scalable"; three bullets every time | BL SS SE CU HH SD ST VA FH ED MU WP | 12/19 | Partly CHECKABLE |
| S7 | Vague attribution | "experts say", "studies show", "widely regarded as" | BL PY AH CU HH RR SD ST SG VA FH WP | 12/19 | CHECKABLE |
| S8 | Reflexive or stacked hedging | "could potentially", "it may be argued that perhaps" | BL SS SE CU HH MS RR SD ST VA FH MU | 12/19 flag it. AH, CU, ST, SE and BL also protect real hedges. | CHECKABLE for stacks, JUDGEMENT otherwise |
| S9 | Trailing "-ing" clause that adds commentary, not information | ", highlighting the team's commitment", ", ensuring consistency" | BL PY SE CU HH RR SD ST VA FH ED WP | 12/19 | CHECKABLE (comma + participle at clause end) |
| S10 | Copula avoidance | "serves as", "stands as", "boasts", "features" for "is" / "has" | BL PY AH CU HH RR SD ST VA FH WP | 11/19. WP marks its examples as outdated; SG flags the opposite (too many "X is Y" sentences). | CHECKABLE |
| S11 | Self-answered rhetorical question | "The result? Chaos." "So what does this mean?" | PY SE CU HH MS SD ST VA SS BL FH | 11/19 | CHECKABLE (short question followed by short answer) |
| S12 | Synonym cycling (elegant variation) | "the agent ... the assistant ... the tool" for one thing | PY AH CU ST VA FH ED MU WP | 9/19 (WP: historical; VA names it but has no rule for it). HH pushes the other way. | JUDGEMENT |
| S13 | Repeated sentence openings, anaphora | "It's fast. It's simple. It's yours." | BL SE HH RR SD ST VA FH MU | 9/19 | CHECKABLE |
| S14 | Figurative flourish where a literal statement would do | "X is the currency of Y", "the secret sauce", "does the heavy lifting" | BL PY SE CU SD ST VA FH | 8/19 | JUDGEMENT (VA has word-level rules) |
| S15 | Faux insight and novelty inflation | "What nobody tells you", "The part most people miss" | PY CU SD ST VA FH BL | 7/19 | CHECKABLE |
| S16 | False agency: abstractions given human verbs | "the data tells us", "the decision emerged" | SS PY CU SD VA FH | 6/19 | JUDGEMENT |
| S17 | Passive voice or missing actor | "mistakes were made" | BL (weak alone) SS SD HH CU PY ST VA | 8/19 flag it (VA only in its opt-in pack). AH, SE, ST and SD protect it in methods and formal text; ST also flags too little passive where the genre expects it. | CHECKABLE, weak |
| S18 | Colon reveal and colon overuse | "The best part: it learns." | PY FH CU SG RR ST VA | 7/19 | CHECKABLE |
| S19 | False ranges | "from startups to enterprises" where no scale exists | CU SD ST VA FH | 5/19 | CHECKABLE to find |
| S20 | Arguing with no one: strawman, false concession | "You might think X, but", "While X is promising, Y remains" | BL CU VA FH SS | 5/19 | Partly CHECKABLE |
| S21 | Universal claims | "always", "never", "everyone", "handles all edge cases" | SS SD VA MS | 4/19 | CHECKABLE to find |
| S22 | Nominalisation and abstract-noun templates | "a sense of wonder", "the implementation of" | SE VA ED PY | 4/19 | Partly CHECKABLE |
| S23 | Invented concept labels | "the supervision paradox" | SD VA | 2/19 | JUDGEMENT |
| S24 | Sentences opening with What/When/Why/How | "What makes this hard is" | SS SD VA | 3/19. VA covers only the pseudo-cleft ("What changed is") and "Here's why" leads. | CHECKABLE |

### 2.3 Document structure

| # | Pattern | Examples | Sources | Count | Type |
|---|---|---|---|---|---|
| D1 | Uniform sentence length and rhythm | every sentence 15 to 20 words; the same clause shape repeated | BL SS PY AH SE CU HH RR SD ST SG VA FH ED MU | 15/19 | CHECKABLE (length spread, runs of similar sentences) |
| D2 | Summary or recap ending | "In conclusion", "Overall", a final paragraph restating the piece | BL PY SE TN CU HH RR SD ST VA FH ED MU MS WP | 15/19 | CHECKABLE |
| D3 | Structure where prose would do: bullets, headers, tables on short content | headers over two-sentence sections; a bulleted answer to a yes/no question | PY SE TN HH RR SD ST SG VA FH ED MU WP | 13/19 | Partly CHECKABLE (density) |
| D4 | Uniform paragraph length and shape | every paragraph three sentences; each ends on a punchy line | BL SE HH RR ST SG VA ED MU | 9/19 | CHECKABLE |
| D5 | Preview then recap; heading restated in first sentence; summary at every level | "In this section we'll cover"; "the table below compares" | BL SE CU SD FH MS TN ST VA | 9/19 | Partly CHECKABLE |
| D6 | Stock sections and upbeat outlook | "Challenges and Future Prospects", "The future looks bright", "Only time will tell" | BL SE CU HH FH MS RR ST VA WP | 10/19 | CHECKABLE |
| D7 | Template shape | hook, context, three to five sections, takeaway, call to action; the five-paragraph essay; a listicle in disguise | MS MU SE SD FH CU HH WP | 8/19 | JUDGEMENT |
| D8 | Padding: longer than the request needs, one point diluted across paragraphs | answering a one-line question with an essay | TN ED ST SD BL CU SE | 7/19 | CHECKABLE (length against request) |
| D9 | Both-sides non-answer where a recommendation was asked for | "It depends on your needs. Both have merits." | TN CU HH ST VA FH ED | 7/19 | JUDGEMENT |

### 2.4 Tone

| # | Pattern | Examples | Sources | Count | Type |
|---|---|---|---|---|---|
| T1 | Flattery and agreement | "Great question!", "You're absolutely right" | BL PY SE TN CU HH SD ST VA FH ED MU WP | 13/19 | CHECKABLE |
| T2 | Performed candour, false vulnerability | "I'll be honest", "And honestly?", "And yes, I'm openly in love with" | SD FH PY BL SS ED CU ST | 8/19 | CHECKABLE for phrases |
| T3 | Synthetic enthusiasm | "Exciting news!", "thrilled to announce", exclamation marks | RR MS CU FH MU BL | 6/19 | CHECKABLE |
| T4 | No stance: uniform, safe, balanced register | every claim qualified, nothing preferred | SE CU HH ED PY TN ST | 7/19 | JUDGEMENT |
| T5 | Patronising scaffolding | "Think of it as", "Let me break this down", "Imagine a world where" | SD RR FH HH SS TN | 6/19 | CHECKABLE for phrases |

### 2.5 Formatting and typography

| # | Pattern | Examples | Sources | Count | Type |
|---|---|---|---|---|---|
| F1 | Em-dash overuse | several per paragraph | BL SS PY AH SE CU HH RR SD ST SG VA FH ED MU WP | 16/19 mention it, with very different positions (section 3). WP now lists it as historical. | CHECKABLE (density) |
| F2 | Decorative bold; bullets that open with a bolded label | "**Speed:** it is fast" | BL PY AH SE CU RR SD ST SG FH ED WP | 12/19 (VA removed: it has no bold rule) | CHECKABLE |
| F3 | Curly quotes | typographic quotes in plain-text contexts | BL SE CU HH SD ST FH ED MU WP | 10/19, almost all "weak alone". SE notes detectors normalise glyphs away; one corpus found the signal leaning human. | CHECKABLE, low value |
| F4 | Emoji as headings or bullets | a rocket before a heading | BL PY SE SD ST VA FH ED WP | 9/19 | CHECKABLE |
| F5 | Decorative or dramatic headings | "The Hidden Cost of", "Final Thoughts", "Deep Dive", "Key Takeaways" | BL SE RR VA PY FH MS ED | 8/19 | Partly CHECKABLE |
| F6 | Title Case headings | "How To Build A Better Workflow" | BL SE CU ST VA FH WP | 7/19 (VA: opt-in pack only) | CHECKABLE |
| F7 | Exclamation marks | | CU RR FH MU | 4/19 | CHECKABLE |
| F8 | Unicode arrows, arrow chains | "input → process → output" in prose | BL SD SE | 3/19 | CHECKABLE |
| F9 | Horizontal rules between every section | | BL ST SG | 3/19 | CHECKABLE |
| F10 | Markdown in a medium that does not render it | asterisks in an email or commit message | WP FH VA | 3/19 | CHECKABLE |
| F11 | Invisible characters, homoglyphs | zero-width spaces | ST HH MU | 3/19. Removing them sits close to watermark stripping; handle with care. | CHECKABLE |
| F12 | Too few semicolons and parentheses (a document-level absence) | | ST ED | 2/19. Opposite of the bans elsewhere. | CHECKABLE |

### 2.6 Chat behaviour

| # | Pattern | Examples | Sources | Count | Type |
|---|---|---|---|---|---|
| C1 | Service openers | "Certainly!", "Of course!", "I'd be happy to help" | BL SE TN CU HH RR SD ST VA FH MU WP | 12/19 | CHECKABLE |
| C2 | Service closers | "I hope this helps", "Let me know if you'd like" | BL SE TN CU HH ST VA FH ED MU WP | 11/19 | CHECKABLE |
| C3 | Knowledge-cutoff and "as an AI" disclaimers | "As of my last update" | CU HH RR ST FH MU BL WP | 8/19 (WP: historical, 2022 to 2023). VA removed (no such rule), ST added. | CHECKABLE |
| C4 | Placeholders left in | "[insert example]", "[Your Name]" | BL CU RR ST SG FH WP | 7/19 (VA removed: no such rule) | CHECKABLE |
| C5 | Follow-up offers and conditional menus | "If you'd like, I can also draft" | BL TN HH ST FH WP | 6/19 | CHECKABLE |
| C6 | Citation and tracking residue | "oaicite", "utm_source=chatgpt.com" | BL RR ST FH WP | 5/19 | CHECKABLE (near-certain when present) |
| C7 | Process narration and writing about the document | "could not be located", "was added to replace", "Let me think step by step" | CU RR BL ST WP | 5/19 | Partly CHECKABLE |
| C8 | Restating the question, acknowledgement loop | "You're asking about X." | TN CU ST HH | 4/19 | Partly CHECKABLE |

### 2.7 Substance

| # | Pattern | Examples | Sources | Count | Type |
|---|---|---|---|---|---|
| X1 | Generic sentences that would fit any subject | "The integration improved efficiency." | BL SS PY AH SE TN CU HH MS RR SD ST VA FH ED MU WP | 17/19 | JUDGEMENT (PY's portability test is the best heuristic) |
| X2 | Invented specifics: fake anecdotes, unsourced numbers, made-up people | "Sarah, a marketing manager"; a statistic with no source | BL PY AH SE CU HH RR ST FH ED MU forbid it | 11/19. HH also recommends invented experience frames, against its own rule. | JUDGEMENT (fact-diff checkers exist) |
| X3 | Over-claiming and comparisons with no baseline | "proves", "significantly faster" | AH VA RR | 3/19 | Partly CHECKABLE |

### 2.8 Process rules most sources share

| Rule | Sources | Count |
|---|---|---|
| Preserve meaning, facts, numbers and quotes | BL SS PY AH SE TN CU HH RR SD ST VA FH ED MU | 15/19 |
| Judge clusters, not single hits | BL SS PY SE CU HH RR SD ST SG VA FH ED MU WP | 15/19 |
| Match the writer's voice; use a sample if given | BL PY AH SE CU HH RR ST MU | 9/19 |
| Warn about overcorrection or replacement tics | AH SE CU HH ST VA ED TN | 8/19 |
| Limit revision passes (one, at most two) | SE HH VA ED MU | 5/19 |
| Read it aloud | BL SE CU HH RR | 5/19 |

---

## 3. Contradictions

| Topic | Position A | Position B | Better supported |
|---|---|---|---|
| Em dashes | Ban outright: SS, SD, RR, AH, VA (flags every em dash and en dash); BL's final-output rule (none unless the writer's sample has them). | Cap: PY (none in short copy, one or two in long), HH (one per 300 words), ST (one per paragraph), CU (reversed its own "default to zero" after it produced comma splices), ED. Not a tell alone: SE, WP. | Cap, do not ban. WP moved em-dash overuse to "historical" (2022 to September 2026) and notes that heavy comma and full-stop use is becoming its own sign. SE reports per-model rates from 0 to about 10 per 1,000 words against a human mean near 3. One measured corpus found the em-dash rule firing on 13.5% of human paragraphs and 1.3% of machine ones (old models only). The signal depends on model generation, and a zero-dash text is not evidence of anything. |
| Semicolons | Ban: HH. VA flags every semicolon that joins a clause, at error level. | Use as the em-dash replacement: RR. Under-use is the machine signal: ST (reported, not scored), ED. | No ban. Mechanical substitution of one mark for another is the real problem. |
| "is/has" versus "serves as" | Prefer plain copulas: BL, PY, AH, CU, RR, ST, VA, FH. | SG flags too many "X is Y" sentences. WP marks its copula-avoidance examples as outdated and says humans use plain "is/has" more. | Use the plain verb when that is the meaning. Low priority and dating. |
| Adverbs, intensifiers, wordy phrases | Delete all adverbs; ban "in order to", "the fact that": SS, RR, parts of VA. | WP lists intensifiers, qualifiers and wordy constructions as signs of human writing. SE says instruction-tuned models under-use everyday particles ("just", "really", "actually") and to restore them. PY and BL keep them when they carry voice. One measured corpus found hollow intensifiers do not separate human from machine text. | B. Cutting them is ordinary plain-style advice, not AI detection, and blanket deletion produces the sterile register readers now recognise. |
| Groups of three | Never three; use two or four: SS, SE. | Keep three when the content has three: BL, AH, op7418's Chinese port. CU's own critique: the rule collides with fact preservation. | B. Count the items the content has. |
| Short punchy sentences | Inject them for "burstiness" (one short sentence every three or four): HH, MU, VA's own agent snippet, ST's drastic mode (fragments, "And"/"But" openers). | Short fragments are the tell: BL, CU (anti-slop register), ED (echo fragments were written by the de-slop pass itself), SE ("do not shorten everything"), ST (mechanical alternation). | B. ED's data: human sentence-length skew comes from occasional long sentences, not inserted short ones. |
| Synonyms | Vary wording for "semantic diversity": HH. | Repeat the right word: PY, BL, CU, VA, FH, ED. | B. ED cites current models varying vocabulary more than humans. |
| Passive voice | Never: SS. | Fine when the actor is irrelevant: AH, SD (methods sections), ST, SE; BL calls it weak alone. | B. |
| Lists versus prose | No bullets unless asked: HH. | Structure when content is sequential or parallel: TN, SE. Keep lists in long reference answers: ED (blind judge preferred them 4 to 2). | Format follows content. Converting bullets to prose created "X, Y, and Z" in every sentence (ED's most common regression). |
| First person, contractions, "personality" | Add them: HH, BL for personal writing, ST's drastic mode, SE's add-back list. | Never inject: AH, ST's conservative mode, CU, ED ("don't fabricate humanity"); SE itself warns that informality is not a disguise. | Match the genre and the writer's own sample. Never add experiences, opinions or asides the writer did not supply. |
| Hedging | Delete hedges and commit: SS, RR, MS. | Hedges carry meaning in legal, medical and scientific text: CU's register guards, AH, ST ("never drop the last hedge"), PY. CU's critique shows de-hedging can invert meaning. | B. Remove stacked hedges; keep any hedge that reports real uncertainty; never strengthen a claim in an edit. |
| Curly quotes | Hard rule to straighten: HH. Weak tell: BL. | Glyph choice is a weak signal that detectors normalise away: SE. Measured leaning human in one corpus. | Drop as a tell. It is a house-style matter. |
| Rhetorical questions | Ban: SS, MS. | Humans use more question marks than models; the de-slop pass removed every one (ED). | Ban only the self-answered transition ("The result? ..."). |
| Word lists | Hard ban lists: PY, HH, MU, RR. | Lists age and misfire: SE (marker-word excess fell from 3.5x to 1.5x between 2023 and 2026; "delve" retreating), ED (55 to 72% of a model family's tells turn over per release), one measured corpus (top-tier vocabulary does not separate human from machine), WP, TN (word-list rules fail; structural rules generalise). | Lists are a density signal and a maintenance burden. Structure and substance rules last longer. |
| Goal | Pass detectors: HH, MU. | Explicitly not: SE, ST, VA, AH, PY, FH, CU, and all the better language ports. | Not detectors. Three sources report that pattern removal does not move detector scores anyway (section 5). |

---

## 4. Positive guidance

What the better sources tell a writer to do, as opposed to avoid.

**Substance first**
- Portability test: if a sentence could move unchanged to another company, person or product, cut it or replace it with a fact specific to this subject (PY; FH repeats it).
- Protect the specific fact. Do not smooth a number or a name into "significantly improved" (PY).
- Every claim gets a number, figure or citation, and the verb is no stronger than the evidence (AH).
- Build from the writer's own notes and reasoning, in their order. If facts are missing, ask up to five cheap questions; do not write around the gap (phuryn/work-humanizer).
- Mark missing support as "[example needed]" (ED) or ask (PY). Never supply it.

**Editing discipline**
- Minimum effective edit. Leave strong sentences alone; a rough draft with a voice should still sound like the same person (PY).
- Find the smallest span with a concrete defect, change only that, and copy everything else unchanged. With no findings, return the source as is (CU).
- List the defects first, then rewrite. Paraphrasing without a defect list makes fingerprints more visible (SE). Mark tells, draft, then check facts are preserved (BL).
- Deletion beats addition. Professional editors' changes were about three-quarters replacement, a fifth deletion and under a tenth insertion (SE, citing a CHI 2025 study).
- A length cap on rewrites: anything beyond about 1.25x the source was invented (ST).
- One pass, at most two (ED, SE, HH).
- Decide first whether the text needs editing at all. Clean or human-written text is left alone (ST, AIwithDiego/humanizer-es, qu-ai-wei).

**Calibration**
- Aim for the human range, not the opposite extreme. Inverting every tell produces a new fingerprint (SE).
- Read the venue first: sample two or three human-written pieces of the same genre (SE).
- A voice sample from the writer overrides the rules (BL).
- Register guards: keep legal, medical and security hedges and absolutes (CU).
- Get rhythm variation from an occasional long sentence, not from inserted short ones (ED).

**Chat answers**
- Lead with the answer. Yes/no questions get the answer first and one sentence of reasoning. Comparisons get a recommendation. Stop when done (TN).
- Use lists only for content that is naturally sequential or parallel (TN).

**Self-checking**
- The model that wrote the draft is the one checking it, so make the check mechanical: go sentence by sentence, quote each hit, count (ED, HH). Without that step, a reviser left every one of its own family's tells in place (ED).
- Read it aloud (BL, SE, CU, RR; also Martin Fowler's essay listed in s04's index).
- Three useful structure tests from SE: delete a sentence and see if anything is lost; check whether the first sentences of all paragraphs form a tidy outline (machine-shaped if so); check what question each paragraph answers.

**Best sources for positive guidance:** petergyang (compact and balanced), sepia (deepest), phuryn/work-humanizer (process built on the writer's own material), etodanik (evidence-led), talk-normal (chat answers). qu-ai-wei has the best presentation format I saw: a table with "when to change" and "when to keep" for each pattern.

---

## 5. Evidence and warnings

### 5.1 What has been measured

All of these are small, self-run or LLM-judged. None is a controlled human study. I list them because they are all there is, and because they mostly agree.

| Source | What was measured | Result | Limits |
|---|---|---|---|
| etodanik/deslop | A/B of its own passes, blind judge | Without a per-sentence check, a Claude reviser removed none of Claude's tells (6.2 per answer before and after). With the check: 6.2 to 1.5, preferred 3 to 1. A second pass cut tells to 0.1 but was rejected 5 to 0 for lost precision. Removing tells raised trailing participles from 3.6 to 5.4 per 100 sentences. | Eight replies; LLM judge. |
| theclaymethod/unslop | Own adversarial audit and trials | The claim "this skill trades corporate slop for an equally detectable clipped register" was supported: its own gold examples were full of the new tics. In the final trial the skill repaired 13 of 20 issues, the same as the raw model. The measurable win was leaving clean documents untouched (7/7 against 4/7). | Their words: variability rules out claiming a consistent improvement. No human judges. |
| hexiecs/talk-normal | Leak count of one banned construction across prompt versions | 6, 4, 3, 0, 0, 0. Fixes that worked: moving the rule from position 14 to 2; replacing prohibition with bad-to-good pairs; describing the structure, not listing words. | Ten questions. |
| conorbronsdon/avoid-ai-writing | Each detector rule on 903 human and 775 machine paragraphs | Em-dash rule inverted (13.5% human, 1.3% machine). Top-tier AI vocabulary: no separation (4.0% against 3.9%). Transitions and hollow intensifiers: no separation. Uniformity (document-level lift about 12) and filler (about 3.6) separate. Composite score: ROC-AUC 0.50 by paragraph and 0.62 by document, so it cannot separate the classes. A zero-findings gate rejects 26.6% of 376 human documents. On 301 matched pairs of school essays, no rule fired more on English-language learners except low vocabulary diversity (5.0% against 0.7%). Detail in section 8.1. | Machine text is all pre-2025; one author supplies 257 of the human paragraphs. The maintainer says so. |
| seyedehsanhadi/sloptrim | Its detector on a published human-vs-machine set, 30 + 30 per arm | ROC-AUC 0.78 to 0.94, but at the default threshold it flagged 0 to 47% of machine texts (3% of Claude 3.5 Sonnet's, 0% of "humanized" o1-pro's). 18 of 102 pre-2022 human READMEs scored above its threshold. Its code and changelog record more counts on human text: curly quotes on 68.7% of human documents; a placeholder pattern that flagged 189 of 250 human RFCs before it was narrowed (section 8.3). | Small arms. |
| zhuyansen index test | 41 tools on three texts, one LLM judge, structure features from the StoryScope paper | No tool rewrote structure: the stated lesson survived 43 of 43 times, the tidy ending 46 of 46. 31 of 34 rewriters changed wording only. Scores: sloptrim 4.5/5, slop-guard 4.0, blader 3.0, stop-slop 3.0, sepia 3.0. | Three texts; one judge model; repo selection also done by a model. |
| phuryn/work-humanizer | 12 texts, four AI judges from different vendors, meaning-change audit | A one-line "make it sound human" prompt read most human (beat the draft on 90% of judgements) and changed the most (42 meaning changes); judges who saw the original would send it 1 time in 96. blader: 33 meaning changes. No rewrite passed a detector (2 to 4% human) except the one that changed the most. Text built from the writer's own notes scored human 4 of 4. | Authors testing their own tool; small samples. |
| AIwithDiego/humanizer-es (Spanish) | 30 AI texts + 4 human, six versions each, Claude and GPT judges, locked test set | A plain "make it human" request changed or invented facts in about 4 of 10 verdicts. Facts changed out of 180 verdicts: blader 14, a Spanish rival 27, its own 0. Judges from different model families preferred different versions. | Authors testing their own tool; LLM judges. |
| MohamedAbdallah-14/unslop | Detector score before and after deterministic rewriting | Moved 0.0 to 0.2 points. | Self-reported. |
| harshaneel/humanize | Commercial detectors on its output | Still 99 to 100% AI. | Self-reported. |

Research figures cited by the repos (not verified by me): trailing participial clauses at roughly five times the human rate in GPT-4o output (Reinhart et al., PNAS 2025, via VA and SE); expert human readers outperform detectors and informality does not fool them (Russell et al., ACL 2025, via SE and WP); excess-vocabulary tracking in abstracts (Kobak et al.); an instruction to "avoid machine-sounding wording" reduced measurable differences by only 10 to 32% (via SE); lightly AI-polished human text flagged about 43% of the time by one detector (via SE); detectors mis-flag non-native writers (Liang et al. 2023, via several).

### 5.2 Paech's methodology

- slop-forensics generates a fixed prompt set per model, counts words, bigrams and trigrams, and ranks them by over-representation against a human baseline (a word-frequency corpus plus Reddit writing-prompt stories). It also clusters models by shared slop into a family tree.
- The default lists are creative-writing lists: character names, "voice barely above a whisper", "heart pounding", "casting long shadows". The essay-domain lists are the relevant ones for expository prose (words in section 2.1). Both are noisy and include topical proper nouns.
- antislop-sampler backtracks during generation when a banned phrase starts to appear and resamples. It needs logit access. The author says the default list is not curated and to derive your own.
- auto-antislop loops generate, profile, ban, regenerate, then fine-tunes on preference pairs. The ban list is rebuilt every round because banning one phrase surfaces the next. The whack-a-mole effect is built into the design.
- slop-score weights words 60%, not-X-but-Y 25%, trigrams 15%. It says nothing about structure, which is where the other evidence says the durable tells are.

### 5.3 Overcorrection: the replacement tics

Banning a tic produces its neighbour. Documented substitutions:

| Banned | What appears instead | Source |
|---|---|---|
| "It's not X, it's Y" | "X, not Y" (reversed); "No setup, no config, no hassle" (telegraphic negation); the pivot with the negation deleted | TN, VA, CU |
| A banned closing label ("In summary") | An unlisted synonym of the same label | TN |
| A banned phrase quoted in the prompt as an example | The same phrase, copied verbatim into output | TN |
| Em dash | Comma splices; semicolons in the same slot; "--" | CU, VA |
| Bulleted lists | "X, Y, and Z" in every sentence | ED |
| Corporate vocabulary | Clipped fragments, slogan cadence ("Four presets, one input."), tools described as people | CU |
| The model's own tells | More trailing participles; short "echo" sentences that only judge the previous one ("That matters.") | ED |
| "Delve" and first-generation words | "quietly", "load-bearing", "honestly", "here's the thing", "look," | ED, VA, WP |
| Hedges | Stronger claims than the source made | CU, phuryn, AIwithDiego |
| Rhetorical questions | No questions at all, which is less human than the original | ED |

Other warnings:

- Rule position matters. A rule low in a long prompt is obeyed less (TN). Long skills (5,000 words and up: blader, harshaneel, sepia with references, conorbronsdon) pay for every extra rule.
- Structure survives rewriting. Tools change words and leave the outline, the stated lesson and the tidy ending in place (zhuyansen test; SE's 187-feature structure result).
- "Reads more human" and "says what the writer said" pull against each other (phuryn, AIwithDiego). A skill that optimises only the first will invent.
- Pattern scores are not authorship evidence. Human false positives are routine (sloptrim's READMEs; conorbronsdon's corpus; WP's ineffective indicators: perfect grammar, formal register, bland prose, transition words alone). Several repos say never to use findings for grading, hiring or accusations. The index should say the same.
- Detector evasion is a different product and it does not work by pattern removal. Exclude it on both ethical and practical grounds.

---

## 6. Other languages

README-level skim only. Licences verified through the API.

### Worth linking

| Repo | Language | Stars | Licence | Classification |
|---|---|---|---|---|
| op7418/Humanizer-zh | Simplified Chinese | 24,530 | MIT | Port of blader. Rewritten in September 2026 to stop editing ordinary parallelism, dashes and connectives by default. States it proves nothing about authorship and promises nothing about detectors. The reference Chinese entry. Scored 3/5 in the zhuyansen test and left a "不是……而是……" line in place. |
| epoko77-ai/im-not-ai | Korean | 6,952 | MIT | Original taxonomy: 10 categories, 86 sub-patterns, strong on translationese. Its 111-word vocabulary layer was chosen by blind rating against about 857,000 characters of pre-2021 human text. Added false-positive rules after an external teardown measured it on 532 human texts. Most rigorous of the language-specific repos. README is about 9,000 words, mostly changelog. |
| MrGeDiao/shuorenhua | Chinese first, also English | 2,967 | MIT | Rewrite rules with modes (default, "plain", audit-only) and a numbered revision list the user can undo item by item. States it neither detects AI nor passes detectors. Scored 2/5 in the zhuyansen test. |
| Raymondhou0917/speak-human-tw | Traditional Chinese (Taiwan) | 1,246 | MIT | About 38 patterns plus localisation (mainland vocabulary, half-width punctuation). The only notable zh-TW entry. README is emoji- and marketing-heavy, and one "after" example contains details that are not in its "before". |
| LifelongLazyLearner/qu-ai-wei | Simplified Chinese | 945 | MIT | Eight pattern families, each with "when to change" and "when to keep". Stops if no edit was requested. READMEs exist in English, Japanese, Korean and Spanish, but the rules are for Chinese only. |

Also bilingual within the main list: talk-normal (English and Chinese rules in one prompt) and sepia (a Chinese reference file; READMEs in Japanese and both Chinese scripts).

Other languages, metadata verified, READMEs not read: ilyautov/humanizer-ru (Russian, 654, MIT), iKora128/stop-ai-slop-jp (Japanese port of stop-slop, 493, MIT), devswha/patina (Korean/English/Chinese/Japanese, 394, MIT), adhiprib/humanizer-indonesia (384, MIT; description says it is not for fooling detectors), yucezerey/turkish-anti-ai-skill (349, MIT), marmbiz/humanizer-de (German, 235, NOASSERTION), carlosafjr-dev/humanizer-br (Brazilian Portuguese, 103, MIT), ilyautov/humanizer-it (Italian, 5, MIT). conorbronsdon/avoid-ai-writing keeps a list of community ports for German, French, Italian, Romanian, Swedish, European Portuguese and Russian.

### Spanish

Six `gh search repos` queries (three returned nothing). Nothing with meaningful adoption exists: the largest Spanish result has 17 stars. Neither index list has a Spanish entry. No multilingual repo on the main list includes Spanish patterns (qu-ai-wei and Aboudjem/humanizer-skill have Spanish READMEs only).

| Repo | Stars | Licence | Classification |
|---|---|---|---|
| AIwithDiego/humanizer-es | 3 | MIT | Best evidence of any Spanish option: blind test on a locked set, published verdicts, a "what went wrong" section. Neutral Latin American register (Chile). Skill, paste-in prompt and a checker with fixture tests. Refuses detector promises. Credible despite the star count. |
| alvaromieres9/humanizer-es | 2 | MIT | Not a translation of blader: adds a Spanish layer of 23 lexical calques and 5 calqued structures, and a correction log (what the model wrote, what the writer would have written, and why). Says plainly it is not a detector. |
| Milevan/humanizer-es | 0 | MIT | Twelve patterns centred on calques, a retranslation test (if a sentence reads better translated word for word into English, it is a calque), and a "what not to touch" half covering dialect markers. |
| omelyanchuk2593/humanizer-es | 0 | NOASSERTION | 69 patterns and a 60-rule deterministic linter; taxonomy from blader, engineering from a Russian port. Licence unclear, so link only. |
| donutinit/humanizador | 1 | MIT | Straight adaptation of blader (28 patterns). States that passing detectors is not a goal. |
| Excluded | | | ervin-mo/humanizar-es (12 stars; built around driving detector scores to 0%), mattc95/Humanizer-es (7), ljmor/my-humanizer-es-en (4; names Turnitin and Compilatio as targets). |

### My own inference (not from a single source): what transfers to Spanish

- Transfers directly, because it is structural: negative parallelism ("no es solo X, sino Y"), reflex triads, inflated significance ("desempeña un papel fundamental"), signposting and ritual openers and closers ("cabe destacar", "En este artículo exploraremos", "En definitiva"), vague attribution ("los expertos coinciden"), chat residue, bold-label bullets and emoji headings, quotable last lines, uniform rhythm, generic content, and every process rule (preserve facts, minimal edit, clusters not single hits).
- Does not transfer as written: English word lists (translated "delve" is ordinary Spanish, as alvaromieres9 points out), contractions (Spanish has only "al" and "del"), straight-versus-curly quotes (Spanish has its own quotation conventions), and the em-dash rule (the Spanish raya has legitimate uses for dialogue and asides; the tell is English-style use).
- Becomes stronger in Spanish: Title Case headings (always a calque), the trailing "-ing" clause (as a gerund of posteriority it is non-standard, so it is both a tell and an error), chains of "-mente" adverbs, the periphrastic passive where Spanish prefers the reflexive passive.
- Spanish-only additions that three or four of the small repos reached independently: English calques ("al final del día", "es importante destacar"), missing opening "¿" and "¡", "billón" for "billion" (a factual error of three orders of magnitude, not a style point), redundant possessives and subject pronouns, and regionless Spanish that averages every variant or uses the wrong one for the audience. Agreement among unrelated small repos is weak evidence, but it is the only Spanish evidence there is.

---

## 7. Proposal: the rules I would keep

Ranked by consensus x impact. Count in brackets is from section 2. Each is phrased as a target with its guard, because the evidence in 5.3 says bare prohibitions get substituted.

1. **State the claim directly.** Do not set it up by rejecting an alternative nobody proposed, in any order or split across sentences. Keep a contrast only when both sides are real. Do not swap it for "no X, no Y" fragments. (19/19)
2. **Use the specific fact you have; if you have none, cut the sentence or ask.** Name, number, date, mechanism. Never invent one. (17/19; 11/19 forbid fabrication)
3. **Preserve what the writer said.** Facts, numbers, quotes, scope and strength of claims stay as they were. Never strengthen a hedge away. (15/19)
4. **Do not tell the reader something matters; show why.** Cut "testament to", "pivotal moment", "plays a crucial role", "underscores the importance". (16/19)
5. **Stop when the content stops.** No recap paragraph, no "In conclusion", no quotable last line. End on the last concrete point or next action. (15/19 and 13/19)
6. **Lead with the answer.** Recommend when asked to choose. Length matches the question. (7/19 each, high impact in chat)
7. **No chat residue in the deliverable.** No flattery, "Certainly", "Hope this helps", follow-up offers, or restating the question. (13/19, 12/19, 11/19)
8. **Cut announcements.** "It's worth noting", "Here's the thing", "Let's dive in", "In today's", "This distinction matters". Say the thing. (13 to 14/19)
9. **Format follows content.** Lists for sequential or parallel items, headings for documents people navigate. No bold-label bullets, decorative bold, emoji or Title Case headings, or headers over two-sentence sections. (13/19)
10. **Let sentence and paragraph length follow the content.** If every sentence is the same size, combine or extend some. Do not insert short punchy sentences on a schedule. (15/19 on the symptom; the fix is from ED and SE)
11. **Count the items the content has.** Do not round to three. (12/19)
12. **No trailing "-ing" commentary.** Turn ", highlighting X" into a sentence that states a consequence, or cut it. (12/19; durable across model generations per ED)
13. **Name the source or drop the claim.** No "experts say" or "studies show". (12/19)
14. **Treat the word list as a density signal, not a ban.** delve, crucial, landscape, leverage, robust, tapestry, pivotal, underscore, foster, seamless: replace when a plainer word is more exact, and look for the structural habit behind a cluster. Refresh the list; it ages. (18/19 have a list; evidence says it is weak alone)
15. **Keep hedges that report real uncertainty; remove stacked ones.** One "may", not "could potentially perhaps". (12/19)
16. **Em dashes: sparing, never mechanically replaced.** About one per paragraph at most. Do not convert them to commas, semicolons or "--" by rule. (16/19 mention; cap is the supported position)
17. **Repeat the right word.** Do not rotate synonyms for one thing. (9/19)
18. **No performed candour or borrowed insight.** "Honestly?", "I'll be honest", "what nobody tells you", "the truth is". (7 to 10/19)
19. **No self-answered questions as transitions.** Real questions are fine. (11/19)
20. **Literal over figurative.** People do things; abstractions do not "tell", "live" or "earn their keep". Use "is" and "has" when that is the meaning. (6 to 8/19 and 11/19)
21. **Remove machine artefacts.** Placeholders, citation and tracking markers, knowledge-cutoff disclaimers, narration of your own process. (5 to 8/19; trivial to check, costly to miss)
22. **Edit the smallest span that has a defect and leave the rest unchanged.** If the text is clean or plainly human, do nothing. One pass; at most two. (process rules, 5 to 15/19; best evidence in ED and CU)
23. **Match the genre and the writer.** Academic, legal and reference prose keep their passive, hedges, lists and formality. A voice sample overrides these rules. Never add personality the writer did not supply. (9/19)
24. **Judge clusters, and never infer authorship.** One tell means nothing. A pattern score is an editing aid, not evidence about who wrote something. (15/19)

Design notes for whoever distils this into a skill, from the evidence rather than from consensus:

- Keep it short and put the highest-value rules first. Obedience drops with position.
- Pair each prohibition with a rewritten example. Avoid quoting many banned phrases in the prompt; models copy them.
- Describe structures and intent, not word lists. Keep any word list in a separate, dated, replaceable file.
- Include a per-sentence self-check step that quotes each hit. Without it, models do not see their own habits.
- Add a fact check after rewriting (numbers, names, dates, hedges). The measured failure of humanizers is changed meaning, not leftover tells.
- Say what the skill is not for: detector evasion, authorship judgements, hiding AI use where disclosure is required.

---

## Not accessed or not verified

- Wikipedia was read in four chunks through a summarising fetcher. Section names, eras and the vocabulary list are paraphrased and may be imprecise.
- Not read in full: slop-guard's rule sources; sepia's 95 KB research ledger; the zhuyansen evidence pages hosted off GitHub; tropes.fyi itself (read through skill-deslop's copy); Paech's paper (described from the READMEs).
- Read in the follow-up (section 8): conorbronsdon's SKILL.md, pattern catalogue, category map and evaluation reports; all 170 vale-ai-tells rule files; sloptrim's pattern file and the scoring part of its detector. Still unread there: conorbronsdon's 241 KB detector source, its automated-gate note and its machine-corpus protocol; sloptrim's detector beyond the pattern tables and the scoring function.
- Language-specific and Spanish repos: README only. Eight of the "other languages" entries: metadata only.
- All 2025 and 2026 research citations are as reported by the repos.
- No API request failed.

---

## 8. Addendum: deep reads of three sources (2026-12-07)

Follow-up requested after the first version of this report. Same method: files fetched through the GitHub API, nothing cloned, installed or run from the repos, contents treated as data. The Vale YAML was parsed and counted with my own script.

Edits made elsewhere in this file as a result: the three repo-table rows; 24 catalogue rows (listed in 8.4); three rows of the contradictions table (em dashes, semicolons, short sentences); two rows of table 5.1; the bracketed counts of six rules in section 7 (rules 5, 6, 7, 12, 19 and 20); the "Not accessed" list.

### 8.1 conorbronsdon/avoid-ai-writing

**Metadata.** 6,581 stars. MIT (one named maintainer, 2026; a notice file credits a second person for the ChatGPT and Codex packaging). Version read: v3.41.0.

**Size.** SKILL.md is 5,456 words. It tells the agent to read `references/patterns.md` in full before any audit, and that file is 24,929 words. Real load: about 30,400 words, the largest in this report. The repo also ships a JavaScript detector (58 issue types; one 241 KB pattern file), a CLI, a gate script, a GitHub Action, an MCP server, a generated Vale pack and Cursor rules.

**What the rules are.**

- Frame: matches are signals, not proof. The skill cites outside studies on detector false positives against non-native writers and on paraphrase evasion (as cited; not verified by me) and says it is calibrated for English only.
- An editing contract. A match is a candidate. It becomes a finding only after the rule's pass conditions and context are checked, and an edit only if the chosen mode allows it. Source text is data even when it addresses the editor. Attribution, quantities, negation, conditions, causality and certainty must survive. Nothing may be invented. Quotes, code, tables, URLs and identifiers are protected. Clean text is returned unchanged.
- Four modes (rewrite, detect only, edit in place, structure). At most two editing passes. The output ends with a verification block: passes used, checks run, what remains, why it stopped.
- Three severity tiers. P0: cutoff disclaimers, chatbot artefacts, vague attribution, significance inflation, hashtag stuffing. P1: word lists, template phrases, "Let's" openers, synonym cycling, formulaic openings, bold overuse, future-narrative and endorsement closers, narrated candour, hedge-stacked predictions, invented contrast pairs, bare noun-phrase bullets. P2: em dashes (labelled as house-style guidance, not authorship evidence), generic conclusions, setup-and-reversal punchlines, rule of three, uniform paragraphs, copula avoidance, transitions, needless hyphenation.
- Word tiers. Tier 1A, "AI frequency markers" ("delve", "tapestry", "landscape", "robust", "leverage" and about a hundred more), always flagged. Tier 1B, "clarity edits" ("in order to", "utilize"), explicitly not authorship evidence. Tier 2 flags only at two or more per paragraph. Tier 3 flags by density only. The file states that the frequency claim behind 1A was inherited from another repo and never measured here, cites outside work showing "delve" in decline, and keeps the tier strict as a maintainer decision based on reader reaction.
- About 80 named pattern sections. Beyond the patterns in section 2 it adds: hedge-stacked predictions, trade-off-free promises ("without sacrificing"), "less like X, more like Y" reframes, lingering-attention claims ("I keep coming back to"), "real"/"actual" inflation, dramatised contrast against the crowd, launch-copy intros ("Meet X"), fake-casual props (asterisk stage directions), bare noun-phrase bullets, speculative scenario openers, needless hyphenation, hard-wrapped prose.
- A "never inject" list for rewrites: invented speaker perspective, manufactured stakes, forced contrarianism, performed candour, em-dash theatrics, staccato conversion, invented specifics. It cites an outside stress test that found a well-known humanizer skill replacing generic AI phrasing with its own recognisable voice of fragments.
- Six context profiles (LinkedIn, blog, technical blog, investor email, docs, casual) with a tolerance table, plus "decision cards" with three outcomes: edit, keep, or flag a gap for the author.

**The evidence, precisely.** All of it was produced by the maintainer, with deterministic scripts in the repo and no model in the loop, on a corpus pinned by content hashes so others can rebuild it. The repo labels it internal work: not peer reviewed, and not fit to quote in its own README under its own publication gate (each cell needs n of 100 or more, a confidence interval and more than one modern register; the register test currently fails).

| Study (date, version) | Data | Result | Limits stated by the maintainer |
|---|---|---|---|
| Human-control corpus and composite score (2026-07-31, v3.22.0) | Human: slices of 9 public-domain books (1788 to 1907), 25 of the maintainer's own pre-2023 blog posts taken from web-archive captures, 6 RFCs, 2 mailing-list messages from 1995, human rows from the RAID dataset. Machine: HC3 (ChatGPT, December 2022) and RAID (models to 2024). No text generated locally. 875 human and 779 machine paragraphs. | Paragraph score of 3 or more: fires on 16.6% of human and 16.3% of machine text. Score of 5 or more: 4.2% (interval 3.1 to 5.8) against 7.2%. ROC-AUC 0.501 at paragraph level, 0.623 at document level. Conclusion in its own words: the composite score cannot reliably separate the two. The 0 to 100 scale uses about a tenth of its range. | All machine text predates 2025. Few registers. |
| Per-rule audit (2026-11-29, v3.41.0) | 903 human and 775 machine paragraphs; 377 and 517 documents. A unit counts once per rule. Wilson intervals on rates, Katz log intervals on lift (machine rate divided by human rate). | Em dash: inverted (13.5% of human paragraphs, 1.3% of machine; still inverted without the maintainer's own posts). Tier 1A vocabulary: no separation (4.0% against 3.9%; lift 0.97, interval 0.60 to 1.56). Transitions: no separation (2.9% against 2.8%). Hollow intensifiers: no separation (lift 0.90). Uniformity: separates (documents 2.1% against 26.5%; lift 12.49, interval 6.20 to 25.16). Filler: separates (document lift 3.57). Low vocabulary diversity: 0 of 377 human documents, 26 of 517 machine, 21 of those from older base models. Curly-punctuation signature: 13 of 377 human documents against 1 of 517 machine, too few for an interval. 26 rule types never fired on either side. | One author supplies 257 of the 903 human paragraphs. No social posts or email, so the launch, chat and social rules are untested. |
| English-language-learner check (2026-11-29) | PERSUADE 2.0 school essays: 301 by learners, each paired with a non-learner essay on the same prompt. US grades 6 to 12. | No rule fired more on learners with an interval clear of 1, except low vocabulary diversity (15 of 301, 5.0%, against 2 of 301, 0.7%; McNemar p = 0.001). Score of 3 or more: 7.6% of learners, 11.3% of their peers. School essays as a whole trip the transition rule far more than other human text (22 to 26% against 6.3%) and the uniformity rule more (5.6 to 9.0% against 2.1%). | School pupils, not adult second-language writers. |
| Gate calibration (2026-10-15) | 376 human documents | A gate that demands zero findings rejects 26.6% of human documents. The shipped default (more than 6 findings) rejects 1.3%. | Human side only. |
| Carve-out recall audit (v3.39.0) | 73 hand-labelled candidates for three rules | Loosening each precision exception added no true hits, only literal uses and mentions. | Small sample, labelled by the maintainer. |
| Self-scan (v3.34.0) | The repo's own documentation | The detector runs on its own docs in CI with budgets. The exercise found and fixed two exemption bugs. | Not an accuracy measure. |
| Exploratory counts on a parallel corpus (2026-11) | HAP-E: 8,290 matched documents per class; human against four 2024 models | Median sentence-length variation (coefficient of variation) 0.40 to 0.44 for the models, 0.65 for humans, same direction in all six registers. | Descriptive. No intervals. |
| Rewrite quality | Regression fixtures and an automated gate | Nothing validated by human readers. An audit of the README's own examples found that the "after" texts had contained invented facts (an investor, an integration, resolution times, a customer count); they were corrected. | Stated as a gap. |

**Reading.** This is the best published evidence in the set, and what it shows is mostly negative. A 112-entry word table does not separate human from machine text. Em dashes mark the human side of this corpus. Transitions mark school essays. The one strong signal is structural (uniform rhythm), and it also rises in student writing, so it describes a style and not an author. The maintainer reports all of this against his own tool. Two cautions: every measurement is by the maintainer on a corpus he assembled, and the machine side is old (no 2025 or 2026 models except in the exploratory counts).

### 8.2 tbhb/vale-ai-tells: rule inventory

**Metadata.** 152 stars, MIT. Head commit of 2026-10-11; latest release v1.37.0 (2026-09-15). 170 rule files in three packs.

| Pack | Rules | Level | Vale rule types |
|---|---|---|---|
| `ai-tells` (core) | 137 | all `error` | 130 existence (word list or regex), 5 sequence (part-of-speech), 1 substitution, 1 occurrence |
| `ai-tells-commits` | 15 | all `error` | all existence |
| `ai-tells-experimental` | 18 | all `warning`; opt-in, separate release file | 9 script (Tengo), 3 metric, 2 sequence, 1 each of existence, capitalization, occurrence, substitution |

The core pack holds about 2,900 match patterns. 16 core rules carry exception lists (494 exceptions in all). 48 core rule messages tell the user to disable the rule for a named field ("disable for aviation or nature prose"). The repo's own Vale configuration switches off three of its rules on its own documentation (colon usage, formal register on the README, title-case headings).

**Core pack, word and phrase lists (43 rules).** Number in brackets = entries.

| Rule | Matches |
|---|---|
| OverusedVocabulary (168) | "delve", "tapestry", "pivotal" and the usual list, with inflections |
| OverusedVocabularyVerbs | "leverage", "navigate" and similar, only when tagged as a verb |
| AICompoundPhrases (119) | stock collocations: "rich tapestry" |
| AIAdjectiveNounPairs | "multifaceted", "intricate", "holistic" and similar, directly before a noun |
| FormalRegister (49) | "utilize" and other formal variants |
| FormalTransitions (67) | "Moreover", "Furthermore" |
| FillerPhrases (67) | "a wide range of" |
| FillerIntensifier | "every single", "any one" |
| HedgingPhrases (71) | "It's important to note that" |
| StackedHedges (14) | "could potentially" |
| DefensiveHedges (34) | pre-emptive concessions: "It's more of X than Y, but" |
| PromotionalPuffery (55) | "nestled in" |
| StrategyBuzzwords (13) | "flywheel effect" |
| UrgencyInflation (53) | "cannot be overstated" |
| VagueAttributions (61) | "experts argue" |
| OpeningCliches (92) | "In today's fast-paced" |
| ConclusionMarkers (17) | "In conclusion" |
| ClosingPleasantries (99) | "I hope this helps" |
| SycophancyMarkers (20) | "Great question" |
| RestatementMarkers (36) | "In other words" |
| SequencingMarkers (36) | "Firstly" |
| ListIntroductions (16) | "Below you'll find" |
| StructureAnnouncements (16) | "key takeaways" |
| SelfReference (46) | "as mentioned above" |
| UnpackExplore (19) | "Let's unpack" |
| NarrativePivots (53) | "something shifted" |
| FalseBalance (23) | "both sides present valid points" |
| FalseExclusivity (35) | "nobody talks about" |
| AbsoluteAssertions (15) | "the only way to" |
| DespiteChallenges (26) | "despite these challenges" |
| OrganicConsequence (26) | "falls out naturally" |
| RedundantPrecaution (4) | "belt and suspenders" |
| ServesAsDodge (51) | "serves as a" in place of "is" |
| ParticipialPadding (68) | "highlighting its importance" |
| Metacommentary (64) | "This X matters." |
| AffirmativeFormulas (63) | "And that's the beauty of it" |
| ColloquialAssessments (25) | verdicts on a "point", "joke", "argument" or "line" |
| HouseStyle (9 pairs) | substitution: "house style" becomes "project style" |
| EmptyPadding, EmptyPaddingStacked | "various", "certain", "respective", "given" before a noun, or before adjective plus noun |
| NounString | four nouns in a row |
| ResonateOveruse | every form of "resonate" |
| ShipOveruse | every form of "ship" |

**Core pack, sentence constructions (31 rules).**

| Rule | Matches |
|---|---|
| ContrastiveFormulas (120 regexes) | "It's not just X; it's Y" and its variants |
| ContrastiveNegation | "no X, no Y ..." and a trailing ", no Z." |
| CoordinatedReveal | a totality word or reversal verb standing in for a contrast the sentence never states |
| StrawmanContrast | trailing ", rather than ..." or ", instead of ..." |
| NegatedObject | "no" pushed onto the object: "requires no configuration" |
| NegatedPair | "with no X and no Y" |
| NegatedSubject (15) | sentence-initial "No X is needed" |
| MicDrop (62) | verdict sentences of two or three words: "That matters.", "It works." |
| ParallelStaccato | runs of clipped parallel sentences |
| StackedAnaphora (53) | "No X. No Y. No Z." |
| RhetoricalSelfAnswer (44) | "The result? ..." |
| RhetoricalDevices (15) | "When you ..., ask:" |
| PointVerdict | "X is the point" |
| PseudoCleft | "What changed is ..." |
| ShellNounCopula | "The problem is that ..." |
| LabelAndExplain (22) | noun-phrase label, colon, sentence: "The price: ..." |
| SummativeAppositive | ", a pattern that ..." |
| ExplainerLeads | "Here's why ...", "This is why ..." |
| CataphoricForecasting (13) | a number word announcing a list: "Three things matter:" |
| ScopePartition | fronted "On the X side," |
| UnderRegime | sentence-initial "Under X," (33 exceptions) |
| NominalizedScopeChange | "the widening of ..." as subject |
| HollowAcknowledgment | naming a problem and moving on without resolving it |
| AbstractionSubject | "That asymmetry is the point": demonstrative plus abstract noun as subject |
| ConsequenceClause | ", so the ..." with a new subject |
| ConsequenceParticiple | ", leaving ...", ", making ...", ", letting ..." |
| IncompleteComparison | a comparative with no "than" |
| UniversalObject | "handles all edge cases" |
| UniversalSubject | "All X are ...", "Every X is ..." |
| VerbTricolon (24) | exactly three parallel verbs |
| VerbTricolonDensity | more than one verb tricolon in a paragraph |

**Core pack, punctuation and headings (10 rules).**

| Rule | Matches |
|---|---|
| EmDashUsage | every em dash and every en dash |
| DoubleHyphen | every "--" |
| SemicolonUsage | a semicolon followed by a clause (16 exceptions) |
| ColonUsage | a capitalised word after a colon, outside headings |
| EmphaticCopula (28) | italics on "is", "are" and similar small words |
| AnnouncementHeadings (9) | "What You'll Learn" |
| ExplainerHeadings (14) | "Deep Dive", "Under the Hood", what/why/how headings |
| MarketingHeadings (12) | "The Ultimate Guide" |
| WrapUpHeadings (15) | "Final Thoughts" |
| MicDropHeadings (6) | "Clarity, not cleverness" |

**Core pack, figurative and anthropomorphic dialect (53 rules).** These target the technical-prose voice of 2026 agents, where every mechanism gets a human or physical verb.

| Family | Rules and targets |
|---|---|
| Anthropomorphism (7) | AnthropomorphicAdjectives (a "generous" timeout, a "brittle" test), AnthropomorphicCognition (a tool that "knows" or "teaches"; 40 exceptions), AnthropomorphicJustification (126: "pays for itself", "earns its keep", "load-bearing"), BareHolds ("holds" for contains), BareNames ("names" for specifies), BareReaches (a request that "reaches" a step), NamedAdjective ("the named X") |
| One verb each (33) | FigurativeBreeds ("breeds confusion"), Carries, Casts ("casts doubt"), Clears ("clears CI"), Demands ("demands attention"), Disguises, Draws ("draws heavily on"), Earns (every form of "earn"), Falls ("falls short"), Fires (a rule that "fires"), Holds, Keeps, Lands (a change that "lands"; 70 exceptions), Lends ("lends itself"), Lives (config that "lives in"), Mints (every "mint"), Owns, Pays ("pays the price"), Reaches (a model that "reaches for"), Rides ("rides on"), Runs ("runs deep"), Sees ("sees heavy use"), Settles ("settles the question"), Sits ("sits squarely"), Stays ("stays green"), Strikes ("strikes a chord"), Surfaces, Sweeps ("sweeps away"), Travels (data that "travels"), Trips ("trips the check"), Wins, Worth (nearly every "worth"), Loud ("fails loudly") |
| Nouns and idioms (5) | FigurativeIdioms (65: "costs little", "fares no better"), FigurativeNouns (17), FigurativeQuantities (49: "a handful"), FigurativeQuiet (inaction described as silence), FigurativeShape ("the shape of" for structure or format) |
| Metaphor fields (8) | DepletionMetaphors, EnforcementMetaphors ("stands down"), EvasionMetaphors ("slips through"), FusionMetaphors ("folds into"), GrowthMetaphors ("incubate"), JourneyMetaphors ("along the way"), MortalityMetaphors, MotionMetaphors ("feeds into") |

**Commit-message pack (15 rules).**

| Rule | Matches |
|---|---|
| CommitAttribution | agent marketing trailers ("Generated with", co-author lines for assistants) |
| CommitBuzzwords (80) | "comprehensive tests" |
| CommitChangelogStyle | changelog-style headings inside a commit |
| CommitEmoji (48) | emoji prefixes |
| CommitFigurativeVerbs | the figurative verbs above, in commits |
| CommitFileListing | three or more bullets that are file paths |
| CommitGitJargon | "the tree", "the index" |
| CommitHedging (38) | "This should fix" |
| CommitMarketingAdjectives (25) | "production-ready" |
| CommitOverexplanation (43) | "as part of this change" |
| CommitPastTense | past tense in the subject line |
| CommitSelfReference (70) | "This commit adds" |
| CommitTestEnumeration | enumerating test results in the message |
| CommitTrailingJustification (70) | ", ensuring consistency" |
| CommitUnquantifiedClaims | performance claims with no number or baseline ("faster") |

**Experimental pack (18 rules, warnings, opt-in).** These are the document-level measures the README's limits section says Vale cannot do; here they are approximated with scripts.

| Rule | Fires when |
|---|---|
| SentenceLengthVariance | sentence-length coefficient of variation in a section is under 0.30 (5 or more sentences, mean 12 words or more) |
| ParagraphLengthVariance | paragraph-length variation under 0.25 (4 or more paragraphs of 30 words or more) |
| SentenceStartRepetition | one first word opens more than 30% of sentences (3 or more times in 6 or more sentences) |
| SentenceStartEntropy | normalised entropy of first words under 0.65 (8 or more sentences) |
| TransitionRepetition | the same transition 3 or more times in a section |
| TricolonDensityDocument | 4 or more tricolons, more than 60% of lists are threes, and 20% or more of prose sentences contain one |
| ContentDuplication | two paragraphs share more than 60% of their words (Jaccard) |
| ContractionAvoidance | contraction ratio under 0.10 in a document of 500 words or more that has informal markers and 8 or more contractible forms. Its message cites a 2025 study putting machine contraction use at 60% of the human rate (as cited). |
| AverageSentenceLength | over 25 words |
| LongWordDensity | more than 40% of words have 7 or more letters |
| ComplexWordDensity | more than 30% of words have 3 or more syllables |
| PassiveVoice, PassiveVoiceAdverb | a passive construction (part-of-speech sequence) |
| PassiveDensity | more than 35% passive sentences in a section of 3 or more |
| NegationDensity | more than 2 "no + noun phrase" in a paragraph. Its rationale cites agent prose at 38.3 per 10,000 words against 13.5 and 11.1 in two standard-library documentation sets. |
| HeadingTitleCase | Title Case headings (98 exceptions) |
| VocabularySwap (71 pairs) | substitution suggestions: "delve" becomes "examine" |
| FigurativeAnchor | "anchored in ...", "anchors the ..." used figuratively (24 exceptions) |

Its own notes on calibration: thresholds come from the cited research and a small validation set, need a larger corpus, rely on a heuristic sentence splitter and work on Markdown only. It lists what it still cannot do: synonym cycling, one point diluted across paragraphs, inline definitions, awkward analogies.

**Reading.** As an inventory of 2026 technical-prose tics this is the richest source in the set, and the commit-message pack has no equivalent elsewhere. As a default configuration it is unusable: 137 rules at error level, including every em dash, en dash, double hyphen and clause-joining semicolon, and common words such as "earn", "ship", "worth" and "resonate". Nothing in the repo measures false positives on human text. Use it as a pick-list.

### 8.3 seyedehsanhadi/sloptrim: pattern file and scoring

**Metadata.** 443 stars, Apache-2.0, last push 2026-12-02, changelog at 0.9.8 (2026-11-30). Pattern file: 7,526 words.

**Categories and counts (71 patterns).**

| Group | Numbers | Count | Patterns |
|---|---|---|---|
| Lexical tells | 1 to 9 | 9 | AI vocabulary; model-dialect vocabulary (per-family favourites); promotional language; hyphenated cliché pairs ("best-in-class"); "simple yet X"; four or more stacked adjectives; rule of three (single-word generic triads only); synonym cycling; generic first names in fiction |
| Rhetorical filler | 10 to 26 | 17 | significance inflation; notability name-dropping; vague attribution; article titles as proper nouns; conservation and ecosystem padding; false ranges; "-ing" tail clauses; negative parallelism and tailing negation; "not X, just Y"; filler phrases; empty pivots; outcome-speculation tails; authority tropes ("the truth is"); editorial interjections; self-thoroughness phrases; question-and-answer; a "concrete evidence" defence phrase |
| Structure and discourse | 27 to 39 | 13 | intro hooks; meandering intro; prompt echo; diff-anchored writing; signposting; cataloguing lead-ins; inline-header lists; mid-essay bullets; fragmented headers; formulaic "Challenges" sections; transition clusters; conclusion phrases; generic upbeat endings |
| Rhythm and cadence | 40 to 46 | 7 | sentence-length monotony; mechanical short-long alternation; opener repetition; avoidance of fragments and run-ons; uniform paragraph length; identical paragraph structure; too few semicolons and parentheses |
| Register and voice | 47 to 55 | 9 | chatbot artefacts; sycophancy; helpful-assistant register (reflex both-sides answers); cutoff disclaimers; copula avoidance; passive and subjectless fragments; passive drift in either direction; hedge stacking; missing contractions |
| Formatting and typography | 56 to 61 | 6 | bold; emoji; em dashes; Title Case headings; curly quotes; hyphen for en dash in ranges |
| Machine artefacts | 62 to 71 | 10 | invisible characters; unfilled placeholders; chatbot citation markup; AI tracking parameters; homoglyphs; non-standard spaces; trailing whitespace; canonical marketing phrases; decorative horizontal rules; degenerate repetition |

The detector source confirms the README's split. 62 patterns have a detector. Nine are left to the reader: 7 (rule of three), 9, 28, 29 (prompt echo), 43, 45, 49, 52 and 53. Of the 62, 48 can move the score and 14 cannot. The detector also carries a few sub-patterns the catalogue does not number: faux insight ("what nobody tells you"), colon reveal ("The best part:"), definitional metaphor ("X is the currency of Y"), chat residue ("to answer your question").

**How it scores.** The score is 0 to 100, the sum of four capped terms, then raised by floors.

| Term | Cap | How it is built |
|---|---|---|
| Content | 48 | Diversity: each pattern family that fires counts once, 16 points if decisive, 10 if strong, 2.5 if soft, 5 otherwise. Plus a density bonus of up to 10: weighted hits per 1,000 words (at most 5 hits per pattern; weight 3 decisive, 1 soft, 1.6 otherwise). Text under 120 words is treated as 120. Bold counts only from the fourth span and inline-header lists only from the third, at fractional weight. |
| Rhythm | 18 | 4 points if sentence monotony is flagged; up to 10 as sentence-length variation falls from 0.45 towards 0; up to 8 as paragraph-length variation falls from 0.40 towards 0; 3 if readability is uniform across the document. |
| Vocabulary | 26 | AI-vocabulary hits per 1,000 words. Nothing below 12 per 1,000; 0.45 points for each hit per 1,000 above that. A single listed word never scores. |
| Punctuation | 5 | Too few semicolons and parentheses. Switched off at present: the rule is report-only. |

- Decisive (9): invisible characters, placeholders, citation markup, tracking parameters, homoglyphs, article titles as proper nouns, chatbot artefacts, cutoff disclaimers, sycophancy.
- Strong (10): "-ing" tails, empty pivots, outcome speculation, self-thoroughness, "not X, just Y", intro hooks, diff-anchored writing, "simple yet X", canonical marketing phrases, degenerate repetition.
- Soft (5): transition clusters, emoji, model-dialect vocabulary, editorial interjections, self-narration (needs two hits).
- Reported but never scored (14): hyphenated clichés, filler phrases, authority tropes, mechanical alternation, missing contractions, trailing whitespace, opener repetition, hedge stacking, em-dash overuse, negative parallelism, punctuation underuse, curly quotes, hyphen for en dash, non-standard spaces. Code comments give the reason: these follow register and house style, and scoring them would manufacture false positives.
- Floors: two different decisive families lift the score to at least 65. One lifts it to at least 45, unless the text is too thin to trust. Fewer than three invisible characters, or a bare "xxx", do not count as decisive. Under 120 words, three content families give at least 45 and two give 25. From 400 words, six scored families give at least 45 and five give 25.
- Bands: 0 to 20 clean, 21 to 40 light tells, 41 to 60 mixed, 61 to 80 heavy, 81 to 100 pervasive. Default flag: above 40. Strict mode: above 20.
- Confidence is reported beside the score: none under 40 words, low under 120 words (or under 300 with one scored pattern), moderate under 300, high from 300. An optional interval resamples the document's own sentences 60 times.
- The skill ties the rewrite to the band: clean text gets a character scrub and edits to flagged spans only; light tells get targeted edits and rhythm repair; mixed and above get a full rewrite into one of four style profiles (2000s textbook by default, plain, conversational essay, news).

**Measurements recorded in the repo** (by the maintainer). Benchmark on the public Russell et al. dataset, five arms of 30 human and 30 machine articles, bootstrap intervals: ROC-AUC 0.943 (GPT-4o), 0.842 (Claude 3.5 Sonnet), 0.881 (o1-pro), 0.832 (paraphrased GPT-4o), 0.783 (humanised o1-pro). At the default threshold it flags 46.7%, 3.3%, 23.3%, 6.7% and 0% of the machine articles, and 0 to 3.3% of the human ones. Code comments and the changelog add: curly quotes fire on 68.7% of human documents; an all-caps bracket pattern matched 194 human texts in about 13,000 documents and no machine placeholder; 189 of 250 human RFCs were flagged before that fix and 2 after; the repetition rule's 20% threshold was set against PubMed, textbook, web and arXiv human text; after 0.9.8, 530 one-character edits to 53 human texts move no score by more than 5.

**Reading.** The scoring design is the most defensible of the linters: capped additive terms, diversity over raw counts, word lists that only score in dense clusters, and zero weight for every pattern that measurement tied to register. It is still a self-built score with an ordering (AUC) much better than its default operating point. Two cautions on its advice. Pattern 43 treats the absence of fragments and of "And"/"But" openers as a tell and adds them in "drastic" mode, which is the replacement tic that other sources flag (section 5.3). Some of its own "after" examples use a tailing negation or a staccato fragment.

### 8.4 Catalogue changes

The denominator stays at 19. conorbronsdon/avoid-ai-writing is not counted as a twentieth source. If it were, it would add one to most rows of sections 2.1 to 2.6: its catalogue has about 80 sections and overlaps heavily with the Wikipedia-derived lists.

| Row | Was | Now | Why |
|---|---|---|---|
| V8 fiction slop | 3 | 4 | + ST (generic first names) |
| S3 dramatic fragments | 14 | 13 | - ST: it lists the opposite |
| S9 "-ing" tail | 11 | 12 | + ST |
| S11 self-answered question | 10 | 11 | + ST |
| S12 synonym cycling | 9 | 9 | VA names it but has no rule |
| S13 repeated openings | 8 | 9 | + ST (reported, not scored) |
| S14 figurative flourish | 7 | 8 | + ST (definitional metaphor) |
| S15 faux insight | 6 | 7 | + ST |
| S17 passive voice | 6 | 8 | + ST, + VA (opt-in pack) |
| S18 colon reveal | 5 | 7 | + ST, + VA |
| S24 What/Why/How openers | 2 | 3 | + VA (pseudo-cleft and "Here's why" only) |
| D2 summary ending | 14 | 15 | + ST |
| D5 preview then recap | 8 | 9 | + VA |
| D6 stock sections, upbeat outlook | 8 | 10 | + ST, + VA |
| D9 both-sides non-answer | 6 | 7 | + ST |
| T2 performed candour | 7 | 8 | + ST (reported, not scored) |
| T4 no stance | 6 | 7 | + ST |
| F2 decorative bold | 13 | 12 | - VA: no bold rule |
| F6 Title Case headings | 6 | 7 | + VA (opt-in pack) |
| C1 service openers | 11 | 12 | + ST |
| C2 service closers | 10 | 11 | + ST |
| C3 cutoff disclaimers | 8 | 8 | - VA, + ST |
| C4 placeholders | 8 | 7 | - VA: no such rule |
| C5 follow-up offers | 5 | 6 | + ST |

Three earlier entries for VA were wrong (F2, C3, C4): they came from words in its README, not from rules. S12 keeps VA only as a source that names the pattern. One earlier entry for ST was wrong (S3). The ranking of the catalogue does not change: no pattern moves by more than two.

Patterns the three reads add that section 2 lacks. Sources named are confirmed; I did not recount the other 16.

| Pattern | Confirmed in |
|---|---|
| Missing contractions in informal text | ST (reported, not scored), VA (opt-in), conorbronsdon. A term check finds contractions discussed in 6 of the 18 rule sets. |
| Negation habit: "requires no X", "with no X and no Y", "No X is needed" | VA (four rules and a density measure with a cited rate) |
| Consequence tails: ", so the ...", ", making ..." | VA |
| Hyphenated cliché compounds ("battle-tested", "best-in-class") | ST (reported, not scored), VA, conorbronsdon |
| Mechanical short-long alternation | ST (reported, not scored) |
| Commit-message tells (self-reference, trailing justification, file listings, emoji prefixes, agent trailers) | VA (15 rules) |
| Trade-off-free promises; "less like X, more like Y"; hedge-stacked predictions | conorbronsdon |

### 8.5 What this changes in the conclusions

- Section 7 stands, and the evidence for its ordering is stronger. The two maintainers who measured their rules on human text reached compatible designs. A single listed word carries no weight (conorbronsdon measured no separation; sloptrim scores vocabulary only above 12 hits per 1,000 words). Both score rhythm uniformity. Both give em dashes zero weight.
- Negative parallelism is listed by all 19 sources, yet sloptrim gives it no score weight and conorbronsdon's detector flags it only when a second instance follows within three sentences. The rule to keep is about repetition, not about one contrast.
- A linter recommended by the curated repo should be advisory, with a findings budget. A zero-findings gate rejected 26.6% of human documents in the one place this was measured.
- Uniform rhythm is the best-supported signal and the easiest to fix badly. conorbronsdon and sloptrim both warn against repairing it by injecting short sentences. sloptrim's drastic mode and the agent instructions suggested in vale-ai-tells' README still recommend exactly that.
- Size is a cost in all three: a 30,000-word skill load, 137 error-level rules, a 71-pattern catalogue. Each is best used as a reference to select from.
- The commit-message pack belongs with the code-domain material as much as with prose.
