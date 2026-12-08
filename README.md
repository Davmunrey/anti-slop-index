<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img src="assets/banner-light.svg" alt="A paragraph on a galley proof with three phrases struck out by a proofreader" width="100%">
</picture>

# Anti-Slop Index

A curated index of the repositories that help you avoid generic AI output, a set of short skills distilled from them, and a scorer that tells you whether any of it works.

It covers writing, code, interface design, charts, slides, images, video, agent reply style, and tools that measure slop or defend against it.

[Use the skills](#use-the-skills) · [Score your work](#score-your-work) · [Does it work](#does-it-work) · [The index](#the-index) · [How this was made](#how-this-was-made) · [Contribute](#contribute) · [License and credit](#license-and-credit)

## Why an index and not one big merge

The obvious project is to copy every anti-slop prompt on GitHub into one repository. We read the sources first, and four findings argued against merging them.

Long rule sets are followed less closely and cost more. The two most-starred coding rules files are both under 600 words, and one cleanup skill measured 38% to 63% more tokens per call with its rules loaded.

The sources contradict each other. One bans comments and another asks for more. One wants a test for every change and another wants none during cleanup. A merge keeps both sides of every argument.

Much of it is copies. A dozen repositories restate the same 358-word file, and popular skills are re-uploaded under new names.

Licenses differ, and some repositories have none. Linking is always allowed. Copying is not.

So the project does three things:

1. It links to the sources, with a one-line verdict on each and the evidence behind it.
2. It distils one short skill per area from the rules that several independent sources agree on. Each skill has a word budget that CI enforces.
3. It measures. A scorer counts the tells a script can detect, and an eval runner compares output with and without a skill.

## Use the skills

<!-- skills:start -->

| Skill | Use it when you are | Words |
|---|---|---|
| [`anti-slop-chat-style`](skills/anti-slop-chat-style/SKILL.md) | replying in a chat or agent session | 547 |
| [`anti-slop-code`](skills/anti-slop-code/SKILL.md) | writing, editing or reviewing code | 660 |
| [`anti-slop-dataviz`](skills/anti-slop-dataviz/SKILL.md) | making or reviewing a chart, plot, dashboard figure or diagram | 797 |
| [`anti-slop-design`](skills/anti-slop-design/SKILL.md) | designing or building a web page, app screen or component | 798 |
| [`anti-slop-shipping`](skills/anti-slop-shipping/SKILL.md) | building an app or feature that real users will reach, or when asked whether one is ready to launch | 752 |
| [`anti-slop-slides`](skills/anti-slop-slides/SKILL.md) | writing or building a slide deck or presentation in any format | 696 |
| [`anti-slop-writing`](skills/anti-slop-writing/SKILL.md) | writing or editing prose that people will read, such as documents, emails, posts, READMEs and reports | 793 |

<!-- skills:end -->

Each skill is a single Markdown file under 800 words. The sources behind every rule are credited in the `SOURCES.md` next to it, with the places where those sources disagree and which side we took.

The skills put process before prohibition. Several of the projects we read measured their own rules, and a list of banned patterns on its own moved the model to its next default: cream and serif where purple gradients were banned, comma splices where dashes were. So each skill starts with what to do, lists the common defaults as things to justify, and ends with guards against over-correcting.

There is no skill for images or video yet. Too few sources agree on the rules, and none publishes a measurement. The index lists what exists.

In Claude Code, install all of them as a plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Or copy one skill by hand:

```bash
git clone https://github.com/Davmunrey/anti-slop-index
cp -r anti-slop-index/skills/anti-slop-writing ~/.claude/skills/
```

In any other agent, paste the body of a `SKILL.md` into the rules file your agent reads, and keep the credit line at the end.

A skill is text that an agent will obey, so read one before you install it, ours included. Ours contain no commands and no links outside this repository, and CI rejects a change that adds either. For skills from elsewhere, [NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector) scans skill files for injected instructions.

## Score your work

The scorer needs Python 3.9 or newer and nothing else.

```bash
python3 scorer/slop_score.py draft.md
python3 scorer/slop_score.py src/ site/index.html
python3 scorer/slop_score.py docs/ --max-score 8
```

The last form exits with an error when any file scores above 8, so it can gate a CI job. Output looks like this:

```
draft.md  [writing]  99 words  score 135.0 per 1,000 words
  W019  x7   AI vocabulary, as a cluster: L3 "game-changer"; L5 "tapestry"; L5 "fostering"
  W004  x1   Assistant residue: L13 "I hope this helps"
  W013  x3   Bold label on every list item: L7 "- **Flexibility:**"; L8 "- **Savings:**"; L9 "- **Reach:**"
  W001  x1   Not X, but Y: L3 "It's not just about flexibility, it's"
  W002  x1   Inflated significance: L13 "stands as a testament"
  W003  x1   Trailing clause that comments on the fact: L5 ", highlighting"
```

### In CI, before each commit, or as a command

As a GitHub Action, in a workflow of your own:

```yaml
on: pull_request
jobs:
  slop:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: Davmunrey/anti-slop-index@v0.2.0
        with:
          paths: docs/ README.md
          max-score: "8"
```

The report goes to the job summary. Leave out `max-score` to report without failing. Pin a release tag or a commit SHA, as here, so that a new rule cannot fail your build overnight.

As a [pre-commit](https://pre-commit.com) hook, in `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/Davmunrey/anti-slop-index
    rev: v0.2.0
    hooks:
      - id: slop-score
        files: ^docs/
        args: [--max-score, "8"]
```

As a command, installed with pip:

```bash
pip install git+https://github.com/Davmunrey/anti-slop-index@v0.2.0
slop-score draft.md
```

All three run the same scorer, with the same options as `scorer/slop_score.py`.

It has rules for seven areas: writing, code, interface markup, chart scripts, slides, chat replies, and gaps that leave a shipped app exposed, such as a key in the browser bundle. Writing also has a first set of rules for Spanish, `writing-es`. The area is guessed from the file type, prose in Spanish gets the Spanish rules, and `--domain` sets the area by hand.

The score is weighted hits per 1,000 words for prose and per 100 lines for code, markup and chart scripts. It sees surface patterns only. A low score does not mean the work is good, and a page can avoid every rule and still say nothing. A high score means a reader will probably notice.

Three limits are worth stating plainly:

- It is an editing aid for your own work. It says nothing about who wrote a text, and people write every one of these patterns. Do not use it to grade, hire or accuse.
- Rules for things that are fine in moderation, such as dashes and fashionable words, have an allowance and count only the excess. One maintainer measured a zero-findings gate on human documents and it rejected about a quarter of them.
- It cannot see an invented fact, a generic paragraph or a layout nobody chose. Those need a reader, and the skills cover them.

Every rule carries its sources and at least two test cases each way, with one for every alternative in its pattern. We also ran every rule over work that people wrote before 2022: 1.3 million words of manuals and 449,000 lines of library code, the example gallery of matplotlib and 21 slide decks. The Spanish rules ran over 890,000 words of licences and help pages and over 60 Wikipedia articles. Each run found rules that matched things their titles do not describe, and the notes list each one and its fix: [manuals and code](evals/results/2026-12-08-human-text/README.md), [charts and decks](evals/results/2026-12-08-human-charts-decks/README.md), [Spanish help text](evals/results/2026-12-08-human-text-es/README.md) and [Spanish Wikipedia](evals/results/2026-12-08-wikipedia-es/README.md). Run `python3 scorer/slop_score.py --list-rules` to see the rules, and report a [false positive](../../issues/new?template=false-positive.yml) when one flags ordinary human work.

## Does it work

<!-- evals:start -->

| Area | Prompts | Score without the skill | Score with it | Size of the replies |
|---|---|---|---|---|
| Writing | 6 | 10.2 (4.8 to 13.4) | 0.0 (0.0 to 0.0) | 282 to 290 words |
| Code | 6 | 1.7 (1.7 to 1.7) | 0.0 (0.0 to 0.0) | 27 to 12 lines |
| Interface design | 6 | 6.5 (5.2 to 7.5) | 0.1 (0.0 to 0.2) | 133 to 147 lines |
| Shipping and launch | 6 | 0.0 (0.0 to 0.0) | 0.0 (0.0 to 0.0) | 119 to 135 lines |
| Charts and diagrams | 6 | 7.0 (6.4 to 7.4) | 0.1 (0.0 to 0.1) | 34 to 72 lines |
| Slides | 4 | 1.6 (1.2 to 2.4) | 0.0 (0.0 to 0.0) | 45 to 65 lines |
| Agent reply style | 6 | 0.4 (0.0 to 1.3) | 0.0 (0.0 to 0.0) | 149 to 82 words |

Run [`2026-12-08-sonnet-3runs`](evals/results/2026-12-08-sonnet-3runs/), 3 runs per prompt. Shipping and launch: run [`2026-12-08-shipping`](evals/results/2026-12-08-shipping/), 3 runs per prompt. Each score is the mean of the runs, and the bracket gives the lowest and highest run. Lower scores are better. Every reply is in the run's folder, with the table for each prompt.

<!-- evals:end -->

We answered each eval prompt six times with Claude Sonnet 5.5, three times with a neutral instruction and three times with the skill added, and scored all 204 replies with the scorer above. Averaged over the three runs, the score with the skill was lower for 21 of the 34 prompts and equal for 13. No prompt scored higher. In all 13 ties every reply scored zero.

Read the table with five cautions:

- The scorer counts some of the same patterns the skills warn about. A lower score shows that the model followed the skill. It does not show that readers prefer the result, and we have not run a blind comparison by people. `evals/blind_sheet.py` builds the sheet for one, and an [issue](https://github.com/Davmunrey/anti-slop-index/issues/9) asks for raters.
- It is one model, and runs differ. Without the skill the writing score was 12.2 and 13.4 in two runs and 4.8 in the third, and one prompt explains most of the gap.
- We fixed four rules after reading the replies and scored them again. The fixes took six hits from replies with the skill and four from replies without it. The notes give both scorings.
- The scorer cannot see an invented fact or a missing error handler. On two prompts that supplied no facts, the model without the skill made them up every time, and the invented product descriptions score zero. In one code prompt, two of the three shorter scripts written with the skill crash at the first unreadable file, and they score zero too.
- A skill can swap one default for another. With the slides skill, 10 of 12 decks chose the same serif face and 8 the same kind of rust accent. Without it, none did. The slides skill has changed since, as the next paragraph says, and the table shows the version before the change.

The [notes on the run](evals/results/2026-12-08-sonnet-3runs/README.md) give the score of every run, what we saw when we read the replies, and the four rules we fixed. The [first run](evals/results/2026-12-07-sonnet/README.md), with one run per prompt, is kept for comparison. After this run we changed one item in the code skill, and a [rerun](evals/results/2026-12-08-skill-rerun/README.md) shows all three word-count scripts reporting the unreadable file and exiting with a failure status. A first change to the slides skill moved its default look without removing it, so we did not adopt it. A [second change](evals/results/2026-12-08-slides-plain/README.md) takes fonts and colours from the brief, and keeps the tool's plain theme when the brief gives none. In three runs no deck used the serif face or the rust accent. One criterion set before that run failed, a slogan title in one deck, and the change was adopted anyway. The notes give the reasons. Every problem named here has an [issue](https://github.com/Davmunrey/anti-slop-index/issues).

The reply-style prompts in that run invited no opener or offer, and both arms scored close to zero. A [second reply-style run](evals/results/2026-12-08-chat-style-habits/README.md) added six prompts that invite them: a user who is upset, one who is wrong and sure of it, and a follow-up after a wrong answer, among others. Without the skill, all three replies to the wrong answer opened with an apology and all three replies to a first SQL query opened with praise. With the skill, none did.

The shipping skill had its [own run](evals/results/2026-12-08-shipping/README.md). Every reply scored zero in both arms, so the table shows no difference there. A rubric written in advance and graded blind did. With the skill, all three summary routes capped the model's tokens and set a timeout, against none without it, and all 18 replies kept what was verified apart from what was missing or not checked, against none without it. Without the skill the model already checked ownership on every query and kept keys out of the browser. The replies with the skill were 41% longer.

Run it yourself, on your own account and model:

```bash
python3 evals/run_evals.py --domain writing --runs 3
```

To test another model or agent, export the prompts with `--dump-jobs`, save the replies, and score them with `--score`. Details are in [evals/run_evals.py](evals/run_evals.py).

## The index

Each entry was read before it was listed. The verdicts are ours and can be blunt. If one is wrong, [open an issue](../../issues/new/choose).

<!-- index:start -->

153 entries in 11 areas. Star counts last refreshed 2026-12-08. Bold entries are the ones to read first.

[Writing](#writing) (38) · [Code](#code) (19) · [Interface design](#interface-design) (34) · [Shipping and launch](#shipping-and-launch) (12) · [Charts and diagrams](#charts-and-diagrams) (7) · [Slides](#slides) (9) · [Images](#images) (4) · [Video and motion](#video-and-motion) (4) · [Agent reply style](#agent-reply-style) (9) · [Measurement](#measurement) (7) · [Defences](#defences) (10)

### Best known

The 20 most-starred repositories in the index, with our verdict on each. Stars measure reach. In our reading they did not track how well the rules work, so read the verdict before the number.

| Repository | Area | Stars | Our verdict |
|---|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) | Code | 334.6k | Not an anti-slop project as a whole. Listed for that one 580-word skill, the clearest statement of the rule. |
| **[multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills)** | Code | 239.3k | The most copied text in this area. Unmeasured, has no license file, and its error-handling line has no exception for trust boundaries. |
| **[DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail)** | Code | 206.8k | Short, and the only rules file here with an A/B benchmark: about half the code at the same correctness, by the author's own runs. |
| **[anthropics/skills](https://github.com/anthropics/skills)** | Interface design, Slides | 205.6k | The leanest baseline. Names five default looks to avoid, its own vendor's cream and terracotta among them. No detector and no evals. (one folder) |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Interface design | 160.7k | Good accessibility checklist. As an anti-slop source it works against the goal: it picks a look by category, and its data returns glass for SaaS and purple for AI products. |
| [garrytan/gstack](https://github.com/garrytan/gstack) | Code | 142.9k | Huge and opinionated as a whole. The gate-integrity file is the best catalogue of its kind we read, and its notes warn against gaming the scanner's score. (one folder) |
| **[Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill)** | Interface design | 126.9k | Best mechanism for variety and the best file on copy tells. Also the heaviest load here, with about 65,000 words of references and house rules that form their own template. |
| **[JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman)** | Agent reply style | 125.5k | Good core rules and candid numbers: 3% less output than a plain request to be concise, and about no change in total cost. Only the 740-word skill matters here. |
| **[pbakaus/impeccable](https://github.com/pbakaus/impeccable)** | Interface design | 123.7k | The most engineered source, and the only one that enforces a size budget on its own context. Its launcher fetches a binary on first run. |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | Code, Shipping and launch | 123.4k | Listed for this file and two siblings that target agent shortcuts directly. Behavioural eval cases are defined, with no published results. (one folder) |
| [nexu-io/open-design](https://github.com/nexu-io/open-design) | Interface design | 111.5k | A product first. This one file is relevant, and it is adapted from referodesign/refero_skill. Several bundled skills come from repositories listed elsewhere here. (one folder) |
| [tt-a1i/archify](https://github.com/tt-a1i/archify) | Charts and diagrams | 105.7k | Strong validation. Its default look, dark with cyan and one monospace font throughout, is what two other entries list as the main tell of a generated diagram. |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Video and motion | 97.2k | A generator first. Sharp on two points others miss: a ban only moves the model to its next default, and a score out of 10 finds nothing to fix. (one folder) |
| **[cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design)** | Charts and diagrams | 80.5k | The only source we read that names the tells of generated diagrams and checks connectors by script. No blind evals. |
| **[blader/humanizer](https://github.com/blader/humanizer)** | Writing | 78.1k | The reference list, at about 5,400 words. No evals of its own, and in two third-party tests it changed facts more often than rivals built to preserve them. |
| [thedaviddias/Front-End-Checklist](https://github.com/thedaviddias/Front-End-Checklist) | Shipping and launch | 75.0k | Broad and ranked by priority, from security headers to privacy notices and share images. Some rules overlap, such as four on compressing images, and the MCP server is hosted by the author. |
| **[Nutlope/hallmark](https://github.com/Nutlope/hallmark)** | Interface design | 68.4k | The best-evidenced design skill. Its own eval shows a ban list alone doing far worse than bans plus process. Made by Together AI, which it promotes. |
| **[ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd)** | Agent reply style | 65.3k | Clear, short and widely adopted. Its results file is honest: a blind eval gain of about 0.4 points, a release gate that failed, and one rule that caused a regression. |
| [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | Writing | 65.1k | Among the most careful tell lists we read. Evals are defined, one requiring that clean copy be left alone, with no published results for the copy skills. (one folder) |
| **[emilkowalski/skills](https://github.com/emilkowalski/skills)** | Interface design | 63.6k | The best motion source: a frequency test before any animation, and a skill that only removes motion and knows what breaks. Each skill opens with a canned first reply. |

Where an entry is one folder of a larger repository, the count is for the whole repository and the verdict is for the folder.

### Writing

Prose that reads as machine-written: stock vocabulary, formula sentences, inflated significance, chat filler.

Distilled skill: [`anti-slop-writing`](skills/anti-slop-writing/SKILL.md) · Scorer rules: [`writing.json`](scorer/rules/writing.json)

| Repository | What it does | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|
| **[blader/humanizer](https://github.com/blader/humanizer)** | The most used de-AI writing skill: 26 patterns ranked strongest first, with notes on which mean little alone and when to leave text as it is. _The reference list, at about 5,400 words. No evals of its own, and in two third-party tests it changed facts more often than rivals built to preserve them._ | skill | examples | MIT | 78.1k |
| **[petergyang/no-ai-slop](https://github.com/petergyang/no-ai-slop)** | Compact editing skill built on minimum effective edits: keep the writer's voice, protect specific facts, and name each pattern with a quote. _The best short skill we read. Balanced where others are absolute, and its detect mode refuses to guess who wrote a text._ | skill | examples | MIT | 14.1k |
| **[conorbronsdon/avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing)** | Audit and rewrite skill with a detector, published with a per-rule test on 903 human and 775 machine paragraphs. _The only project we found that tests each rule against human text and publishes the failures. Its em dash rule fired more on people than on models._ | skill | benchmark | MIT | 6.6k |
| **[Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing)** | The guide Wikipedia editors keep for spotting generated text. Most lists on GitHub descend from it. _The root source. It now also lists signs of human writing and tells that have stopped working, which several popular repositories still ban._ | field-guide | examples | CC-BY-SA-4.0 | n/a |
| [coreyhaines31/marketingskills: copywriting](https://github.com/coreyhaines31/marketingskills/tree/HEAD/skills/copywriting) | From a pack of about 40 marketing skills: a 3,400-word file on AI tells that separates bans from caps and lists the tells that appear after a clean-up. _Among the most careful tell lists we read. Evals are defined, one requiring that clean copy be left alone, with no published results for the copy skills._ | skill | evals | MIT | 65.1k |
| [hardikpandya/stop-slop](https://github.com/hardikpandya/stop-slop) | A 360-word skill with reference lists: cut filler, drop adverbs, avoid passive voice, no em dashes, no lists of three. _Short and easy to remember, but absolute. Several of its bans go against the published measurements, so treat them as house style._ | skill |  | MIT | 19.5k |
| [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer) | Academic layer on the humanizer list: over-claiming verbs, novelty padding, citation dumping, and a list of what to keep, such as real hedges and the passive. _The one to use for papers and grant text. Says plainly that it is not for hiding AI use where disclosure is required._ | skill | examples | MIT, modified | 7.3k |
| [Nanako0129/sepia](https://github.com/Nanako0129/sepia) | Research-led writing skill covering calibration, what to add back, deletion tests and a list of false positives. Tuned to pass no detector. _The deepest source on overcorrection. Heavy: about 2,700 words plus references several times that size, and many citations we could not verify._ | skill | evals | MIT | 4.1k |
| [ItsssssJack/SlopMonster](https://github.com/ItsssssJack/SlopMonster) | A 915-word editing skill with a five-point regex score and a second pass by a different model family. _Forbids added personality and invented evidence. The second pass sends your draft to another vendor's command line tool._ | skill | tests | MIT | 1.4k |
| [Dodaios/ste80-humanizer](https://github.com/Dodaios/ste80-humanizer) | Two passes for technical prose: a tell list, then controlled technical English, with a checker. _Strong rules on keeping facts intact. The output is a recognisable short-sentence register, and the evidence is four small eval cases._ | skill | evals | MIT | 1.4k |
| [theclaymethod/unslop](https://github.com/theclaymethod/unslop) | Minimal-edit skill with a scanner, adversarial evals in CI and a published critique of its own output. _The most self-critical project here: it found its output had become a recognisable clipped style. No license file, so link to it and copy nothing._ | skill | evals | none | 1.3k |
| [mshumer/unslop](https://github.com/mshumer/unslop) | Generates an avoid-list for one model and one domain by sampling about a hundred outputs and finding what repeats. _The contribution is the method: measure your own model's habits in place of borrowing a list. You have to run code to use it._ | tool |  | MIT | 577 |
| [seyedehsanhadi/sloptrim](https://github.com/seyedehsanhadi/sloptrim) | Local linter, editor hooks and skill with 71 patterns, benchmarked on a published human and machine dataset. _Honest about its limits: at the default threshold it catches little, and it says it is no authorship classifier. A cleaning flag strips invisible characters._ | linter | benchmark | Apache-2.0 | 444 |
| [manavmishra/ZeroSlop](https://github.com/manavmishra/ZeroSlop) | Writing skill with a local scorer and a large bench folder of saved comparisons against three rival skills. _Sound hard rules and the most evidence in its batch. Rivals are scored with its own metric, about 10,000 words load before work starts, and the plugin registers a hosted service._ | skill | benchmark | MIT | 188 |
| [tbhb/vale-ai-tells](https://github.com/tbhb/vale-ai-tells) | Rule pack for the Vale prose linter, with 137 rule files aimed at docs and commit messages. _Best record of substitution chains, the tic that replaces a banned tic. Overreaches on single common words, and every rule defaults to error._ | linter | tests | MIT | 152 |
| [phuryn/work-humanizer](https://github.com/phuryn/work-humanizer) | Skill for work writing that builds from the writer's own notes and asks for missing facts. Tested blind with four AI judges and a meaning-change audit. _Its test shows the trade-off most tools hide: the rewrite that read most human also changed the meaning most often._ | skill | evals | MIT | 147 |
| [etodanik/deslop](https://github.com/etodanik/deslop) | Skill, scanner and blind A/B tests of its own passes, with the numbers published. _Small audience, strong evidence. Shows that a second pass makes text worse and that a model misses its own tells without a sentence-by-sentence check._ | skill | evals | MIT | 56 |
| [wshobson/agents: avoid-ai-writing](https://github.com/wshobson/agents/tree/HEAD/plugins/avoid-ai-writing) | From a marketplace of 91 plugins: a 1,205-word edition of avoid-ai-writing, submitted by that skill's own maintainer. _A lighter load than the original, which remains the source. We found nothing else in the marketplace about generic output._ | skill |  | MIT | 43.3k |
| [sergebulaev/linkedin-skills: linkedin-humanizer](https://github.com/sergebulaev/linkedin-skills/tree/HEAD/skills/linkedin-humanizer) | From a pack of 12 LinkedIn skills: tiered rules against tells, with a guard against overcorrection. _Platform-specific. Says plainly that it does not beat detectors. Its reach claims rest on the author's own posts and cannot be checked._ | skill | evals | MIT | 6.5k |
| [MrGeDiao/shuorenhua](https://github.com/MrGeDiao/shuorenhua) | Rewrite rules with a plain mode, an audit-only mode and a numbered change list the user can undo item by item. Chinese first, with English. _The numbered, reversible change list is worth copying. States that it neither detects AI nor passes detectors._ | skill |  | MIT | 3.0k |
| [Kiterlin/anti-defensive-writing](https://github.com/Kiterlin/anti-defensive-writing) | Removes stacked hedges and reflex disclaimers from academic prose. _Keeps unfavourable results and real limitations by rule. Some of its own examples replace a caveat with a stronger claim._ | skill | examples | MIT | 2.6k |
| [JensHeitmann/humanizer-stack](https://github.com/JensHeitmann/humanizer-stack) | An older copy of the blader tell list, paired with a skill that audits the outline of a piece before its sentences. _The structural audit is the one original part. It has no tests, and the README promotes the author's community._ | skill-pack |  | MIT, modified | 391 |
| [eric-tramel/slop-guard](https://github.com/eric-tramel/slop-guard) | Rule-based prose scorer with 24 rules at word, sentence, paragraph and passage level, as a command line tool and MCP server. _Clean and small. Ships tools for fitting weights against a human baseline, with no published accuracy figures._ | linter | tests | MIT | 173 |
| [FeedHive/ai-slop-detector](https://github.com/FeedHive/ai-slop-detector) | Skill and pattern file with 120 patterns, from a social media scheduling company. _Overlaps heavily with the lists above. Worth it for the social post and LinkedIn category, which the others lack._ | skill |  | MIT | 121 |
| [zhuyansen/awesome-humanizer-skills](https://github.com/zhuyansen/awesome-humanizer-skills) | List of 316 repositories with an end-to-end test of 41 tools on three texts, judged by one model. _The cross-tool test is the useful part: no tool rewrote structure. Selection is done by a model, and tools built to defeat detectors sit beside writing aids._ | list | evals | CC0-1.0 | 24 |
| [s04/awesome-anti-slop](https://github.com/s04/awesome-anti-slop) | Neutral alphabetical list of 191 resources with pinned revisions, licenses and a similarity analysis of 70 skill files. _New and careful. It ranks nothing, which makes it a good complement to an index that does._ | list |  | CC0-1.0 | 0 |

Other languages:

| Repository | What it does | Language | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|---|
| [op7418/Humanizer-zh](https://github.com/op7418/Humanizer-zh) | Chinese port of the humanizer skill, rewritten to stop editing ordinary parallelism, dashes and connectives by default. _The reference entry for Simplified Chinese. States that it proves nothing about authorship and promises nothing about detectors._ | zh | skill | examples | MIT | 24.6k |
| [epoko77-ai/im-not-ai](https://github.com/epoko77-ai/im-not-ai) | Korean taxonomy of 10 categories and 86 patterns, strong on translationese, with a vocabulary layer chosen by blind rating against older human text. _The most rigorous language-specific source we found. It added false-positive rules after an outside test on 532 human texts._ | ko | skill | evals | MIT | 7.0k |
| [KKKKhazix/human-writing](https://github.com/KKKKhazix/human-writing) | Chinese drafting and revision skill for non-fiction and fiction, with a regex prose checker. _Will not draft long non-fiction without five sourced materials. Its total bans on em dashes and most colons are house style, and nothing measures its effect._ | zh | skill | tests | MIT | 4.9k |
| [Fenng/Tech-Doc-Style-Chinese](https://github.com/Fenng/Tech-Doc-Style-Chinese) | House style for Chinese technical documents and interface copy, with a small linter. _Useful against marketing jargon and added claims. It never mentions AI text._ | zh | skill | tests | MIT | 1.6k |
| [Raymondhou0917/speak-human-tw](https://github.com/Raymondhou0917/speak-human-tw) | About 38 patterns for Traditional Chinese as used in Taiwan, plus localisation rules for vocabulary and punctuation. _The only notable Taiwan entry. One of its own after examples contains details that are not in the before text._ | zh-TW | skill | examples | MIT | 1.2k |
| [orange2ai/renwei-writing](https://github.com/orange2ai/renwei-writing) | Chinese skill that edits a person's own draft with as few changes as possible. _Runs its tell checklist only on sentences the agent itself changed. A two-day repository with one case study, and its licence restricts commercial use._ | zh | skill | examples | Custom | 1.1k |
| [LifelongLazyLearner/qu-ai-wei](https://github.com/LifelongLazyLearner/qu-ai-wei) | Eight pattern families for Chinese, each with a column for when to change and one for when to keep. _The clearest presentation format we saw. Stops when no edit was requested. Other-language READMEs exist, but the rules are for Chinese._ | zh | skill | examples | MIT | 961 |
| [AIwithDiego/humanizer-es](https://github.com/AIwithDiego/humanizer-es) | Spanish skill, paste-in prompt and checker, tested blind on a locked set with the verdicts published. _A handful of stars and the best evidence of any Spanish option: its rewrites changed no facts across 180 verdicts, by its authors' own test._ | es | skill | evals | MIT | 3 |
| [alvaromieres9/humanizer-es](https://github.com/alvaromieres9/humanizer-es) | Spanish skill with a layer of 23 lexical calques and 5 calqued structures from English, plus a correction log. _Written for Spanish and no translation of the English list. Tiny audience. Says plainly that it is no detector._ | es | skill | examples | MIT | 2 |
| [Milevan/humanizer-es](https://github.com/Milevan/humanizer-es) | Spanish skill built around the calque: twelve patterns, among them the gerund that narrates what came next, missing ¿ and ¡, and Title Case, with a list of Spanish forms it must not flag. _Its list of what to leave alone protects regional and formal Spanish, and it adapts Orwell's six rules for a Romance language. Before and after examples only, and no tests._ | es | skill | examples | MIT | 0 |
| [madebydiego/humanizador](https://github.com/madebydiego/humanizador) | Spanish skill that picks its patterns by text type, country and trade, with packs for Bolivia, Mexico and real-estate listings. _Leaves legal text, interface lists and dialogue dashes alone, and marks a missing fact instead of inventing one. It labels its Mexican pack as researched rather than native. No tests._ | es | skill | examples | MIT | 0 |
| [omelyanchuk2593/humanizer-es](https://github.com/omelyanchuk2593/humanizer-es) | Spanish skill with 69 patterns, an audit-then-repair process and a linter that needs no model, built on blader/humanizer and smixs/humanizer-ru. _The widest Spanish catalogue in the index, with a note per pattern on what not to flag. The linter has a self-test, but the 19 eval cases have no published results and the CI file is not installed._ | es | skill | tests | MIT | 0 |

### Code

Agent-written code that is larger than the task: speculative abstractions, swallowed errors, comments that restate the line, tests that assert nothing.

Distilled skill: [`anti-slop-code`](skills/anti-slop-code/SKILL.md) · Scorer rules: [`code.json`](scorer/rules/code.json)

| Repository | What it does | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|
| **[multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills)** | A 358-word CLAUDE.md with four principles: think before coding, keep it simple, change only what the task needs, verify against a goal. _The most copied text in this area. Unmeasured, has no license file, and its error-handling line has no exception for trust boundaries._ | rules-file |  | none | 239.3k |
| **[DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail)** | Rules file built on a six-step ladder for the smallest complete change, with a list of things an agent must never cut. _Short, and the only rules file here with an A/B benchmark: about half the code at the same correctness, by the author's own runs._ | rules-file | benchmark | MIT | 206.8k |
| **[MrZoyo/deslop-GPT](https://github.com/MrZoyo/deslop-GPT)** | Deletion-first cleanup skill for test bloat, verification theatre and speculative fallbacks, with paired delete and preserve eval cases. _Small audience, highest rigour. Its published results also show the risk: behaviour preservation fell as deletion recall rose._ | skill | evals | MIT | 145 |
| [garrytan/gstack: review](https://github.com/garrytan/gstack/tree/HEAD/review) | From a very large skill pack: a tagged catalogue of the ways a change can fake progress, from disabled tests to relaxed thresholds. _Huge and opinionated as a whole. The gate-integrity file is the best catalogue of its kind we read, and its notes warn against gaming the scanner's score._ | skill | tests | MIT | 142.9k |
| [addyosmani/agent-skills: constraint-driven-development](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/constraint-driven-development) | From a general engineering pack of about 26 skills: a fixed floor for every change, and five moves an agent makes to reach green cheaply. _Listed for this file and two siblings that target agent shortcuts directly. Behavioural eval cases are defined, with no published results._ | skill | tests | MIT | 123.4k |
| [alibaba/open-code-review](https://github.com/alibaba/open-code-review) | A code review command from Alibaba that runs an agent over each changed file, then drops the comments that the diff proves wrong. _A general reviewer, not aimed at AI-written code. Its prompts make the agent review every file and stay quiet when unsure. Its benchmark is its own, with results shown only as a picture._ | tool | benchmark | Apache-2.0 | 58.9k |
| [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | Anthropic's plugin collection, including a code simplifier and review agents for comments, silent failures, tests and type design. _Useful as checklists. Two of the agents assume one project's style preferences and logging helpers, so adapt before use._ | skill-pack |  | Apache-2.0 | 49.4k |
| [dmmulroy/anti-slop](https://github.com/dmmulroy/anti-slop) | Eighteen Oxlint rules for TypeScript and JavaScript that reject escape hatches such as double casts, module mocks and loose signatures. _Well tested and deliberately strict. Its own README points readers to cloudflare/oxlint-config as the maintained option._ | linter | tests | MIT | 6.7k |
| [lennney/stop-that-shit](https://github.com/lennney/stop-that-shit) | Skill plus enforcing hooks against unrequested hardening, scope creep and editing during a read-only review. _The only source with task modes (review, answer, change) that hooks can enforce. The guard machinery around it is large._ | skill | tests | MIT | 4.2k |
| [peteromallet/desloppify](https://github.com/peteromallet/desloppify) | Command line harness that scans, scores, reviews and fixes a codebase in a loop, with skill files for each agent. _The most complete cleanup loop, but three quarters of the score is model opinion and the license is custom. Run it on a branch._ | harness | tests | custom | 4.2k |
| [deterministic-machines/deslop-please](https://github.com/deterministic-machines/deslop-please) | Rust linter with seven structural checks based on deep modules and narrow interfaces, covering six languages. _Nothing else here checks module structure. Very new when reviewed, and its default install pipes a script into a shell._ | linter | tests | MIT | 1.8k |
| [rafal-qa/slopo](https://github.com/rafal-qa/slopo) | Command line tool that uses code embeddings to find functions and blocks that duplicate each other in meaning, in 15 languages. _Catches the one tell a rules file cannot: a helper that already exists elsewhere in the codebase. With a hosted embedding provider your code is sent to it._ | tool | tests | AGPL-3.0 | 835 |
| [scanaislop/aislop](https://github.com/scanaislop/aislop) | Scanner that wraps existing formatters and linters and adds its own rules for AI-specific patterns across eleven languages. _The broadest list of checkable patterns. Its own rules are mostly regex, and telemetry is on unless you switch it off._ | scanner | tests | MIT | 815 |
| [modem-dev/slop-scan](https://github.com/modem-dev/slop-scan) | Scanner for JavaScript and TypeScript that flags catch-block behaviour, pass-through wrappers and generic casts, with a delta mode for CI. _Small and evidence-minded: compared on nine AI-built repositories against nine mature ones, all chosen by its author._ | scanner | benchmark | MIT | 343 |
| [LeonardNJU/code-humanizer](https://github.com/LeonardNJU/code-humanizer) | Sixteen code patterns in five tiers, with a scan mode and a guard mode. _Good rules for a safe clean-up: report before rewriting, and report only when there are no tests. Python examples only, and one anecdote as evidence._ | skill |  | MIT | 114 |
| [obra/superpowers](https://github.com/obra/superpowers) | General agent workflow library. Its verification skill forbids any claim of completion without fresh output from a command. _Not an anti-slop project as a whole. Listed for that one 580-word skill, the clearest statement of the rule._ | skill-pack |  | MIT | 334.6k |
| [flamehaven01/AI-SLOP-Detector](https://github.com/flamehaven01/AI-SLOP-Detector) | Python-first scanner for hollow code: constant-return stubs, ignored parameters, failure reported as success, imports that do not exist. _Worth it for the hollow-code rules. Expect a very large volume of documentation around a small core._ | scanner | tests | MIT | 130 |
| [millionco/deslop-js](https://github.com/millionco/deslop-js) | Analyzer for JavaScript and TypeScript: unused files and exports, cycles, duplicate blocks, identity wrappers and type escape hatches. _Solid and deterministic. It overlaps heavily with knip, so it matters most where knip is not already in use._ | scanner | tests | MIT | 60 |
| [tarek-zy/anti-slopware](https://github.com/tarek-zy/anti-slopware) | Ten cleanup skills. The test skill proves a test is weak by breaking the code and showing that the test still passes. _Almost no adoption, but its test and error-handling skills are the most careful rule texts we read in this area._ | skill-pack | examples | MIT | 8 |

### Interface design

Sites and apps with the default generated look: the same gradients, fonts, card grids and motion on every page.

Distilled skill: [`anti-slop-design`](skills/anti-slop-design/SKILL.md) · Scorer rules: [`design.json`](scorer/rules/design.json)

| Repository | What it does | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|
| **[anthropics/skills: frontend-design](https://github.com/anthropics/skills/tree/HEAD/skills/frontend-design)** | Anthropic's frontend skill in one 1,500-word file: plan, review the plan against generic defaults, build, then screenshot and critique. _The leanest baseline. Names five default looks to avoid, its own vendor's cream and terracotta among them. No detector and no evals._ | skill |  | Apache-2.0 | 205.6k |
| **[Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill)** | Skill, starter kit and headless-browser checks. A script deals the visual direction against a log of past builds, so pages differ. _Best mechanism for variety and the best file on copy tells. Also the heaviest load here, with about 65,000 words of references and house rules that form their own template._ | skill | tests | MIT | 126.9k |
| **[pbakaus/impeccable](https://github.com/pbakaus/impeccable)** | One skill with 24 sub-commands and a deterministic detector of 62 rules that runs as a command line tool, an edit hook and a browser extension. _The most engineered source, and the only one that enforces a size budget on its own context. Its launcher fetches a binary on first run._ | skill | tests | Apache-2.0 | 123.7k |
| **[Nutlope/hallmark](https://github.com/Nutlope/hallmark)** | Skill with 50 themes, a linter that checks both source and rendered pages, and an eval harness with published findings. _The best-evidenced design skill. Its own eval shows a ban list alone doing far worse than bans plus process. Made by Together AI, which it promotes._ | skill | evals | MIT | 68.4k |
| **[emilkowalski/skills](https://github.com/emilkowalski/skills)** | Pack of 20 skills for interface motion and polish, each loaded on its own, with concrete curves and durations. _The best motion source: a frequency test before any animation, and a skill that only removes motion and knows what breaks. Each skill opens with a canned first reply._ | skill-pack |  | MIT | 63.6k |
| **[yetone/kill-ai-slop](https://github.com/yetone/kill-ai-slop)** | Skill, a taxonomy of 35 tells with search patterns and false-positive notes, and a scanner with no dependencies. _Best signal per word. It also covers the looks models adopt when told to avoid the first set, such as the tasteful terminal._ | skill | tests | Apache-2.0 | 1.5k |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | The most starred design skill: a searchable database that maps a product category to a page pattern, style, palette and font pair. _Good accessibility checklist. As an anti-slop source it works against the goal: it picks a look by category, and its data returns glass for SaaS and purple for AI products._ | skill | tests | MIT | 160.7k |
| [heydamir/unslop](https://github.com/heydamir/unslop) | Redline pass for existing screens: audit, decide between heavy, light or no change, then nine passes in a fixed order. _Best discipline on how much to change, and the only source with right-to-left and CJK tells. Opinionated house style. Attribution required._ | skill | tests | CC-BY-4.0 | 27.5k |
| [ConardLi/garden-skills: web-design-engineer](https://github.com/ConardLi/garden-skills/tree/HEAD/skills/web-design-engineer) | From a pack of six production skills: a 5,300-word design skill that gives each rule against a cliché a reason and an exception. _Forbids fabricated statistics and logos. It also bans a font list and tells the agent to aim to stun, and the README opens with an advert._ | skill |  | MIT | 16.4k |
| [miqdadbadjuber/anti-slop](https://github.com/miqdadbadjuber/anti-slop) | Rule packs for interface, copy, code and mobile work, with each tell written as tell, why and fix. _Clearest statement that a filter without a direction gives a sterile default. Large, and it ships an always-on rule that makes the agent announce itself._ | skill-pack | examples | MIT | 11.0k |
| [dickwu/apple-design-skill](https://github.com/dickwu/apple-design-skill) | Reviews app interfaces against 123 bundled Apple guideline pages, citing each by file and heading. _The only entry for native platforms, with a short craft section naming three dominant generated looks. It redistributes Apple's guideline text and has no tests._ | skill |  | MIT | 7.1k |
| [erkamyaman/unslop-anything](https://github.com/erkamyaman/unslop-anything) | Skill and detector that put user friction and truthfulness ahead of looks, backed by a study of 5 million app store reviews. _The only source that ranks priorities with data: people leave over crashes, paywalls and login, rarely over a gradient. Builds on three other entries, with credit._ | skill | tests | MIT | 3.4k |
| [plugin87/ux-ui-agent-skills](https://github.com/plugin87/ux-ui-agent-skills) | Design-system kit with 26 skills, hooks, and 52 scripted gates for contrast, states, target size and hard-coded values. _The gates are its strength, and its eval log says plainly that taste is unproven. Its Stop hook holds a turn open until edited pages are measured._ | skill-pack | evals | MIT | 3.3k |
| [kylezantos/design-motion-principles](https://github.com/kylezantos/design-motion-principles) | Skill with create and audit modes for interface motion, with count thresholds for motion that has become a habit. _A compact list of motion tells, second to emilkowalski/skills. Its audit emits a branded HTML report._ | skill |  | MIT | 1.7k |
| [felipebasurto/unslop-ui](https://github.com/felipebasurto/unslop-ui) | Single skill for interface copy, decorative chrome and charts, with fixture evals that require a clean screen to come back unchanged. _Narrow and careful, and the only interface source with real chart rules. Its test for badges and status dots, whether real state sits behind them, is worth learning._ | skill | evals | MIT | 1.1k |
| [AThevon/genjutsu](https://github.com/AThevon/genjutsu) | Skill pack for interface motion with evals, graders and published results that include its failures. _Best statement of why a list should name no replacements: the replacement becomes the next default._ | skill-pack | evals | MIT | 968 |
| [codeswithroh/tastemaker](https://github.com/codeswithroh/tastemaker) | Generates a palette per project against a computed contrast matrix, and keeps a style lock and a log of past layouts. _Frank that only contrast is verified. The rules file runs to about 9,600 words, and a page without scroll animation counts as a skipped step._ | skill | tests | MIT | 650 |
| [educlopez/ui-craft](https://github.com/educlopez/ui-craft) | Design skill with a detector hook, a local MCP server and build evals that include a no-skill arm and known-bad fixtures. _The most carefully measured design skill we read. Four wordings of one layout rule gave the same layout in 10 of 10 runs, and a tool that draws the composition changed it._ | skill | evals | MIT | 506 |
| [funboy322/avoid-ai-design](https://github.com/funboy322/avoid-ai-design) | Skill, detector and a cited catalogue of tells graded by who would notice them, with a section on what gets blamed too often. _The best-cited catalogue, and candid: it records that its own demo overcorrected twice. The catalogue runs to about 10,000 words._ | skill | tests | MIT | 189 |
| [nexu-io/open-design: craft](https://github.com/nexu-io/open-design/tree/HEAD/craft) | From a design workspace app: a 570-word list of checkable bans that an in-app linter enforces. _A product first. This one file is relevant, and it is adapted from referodesign/refero_skill. Several bundled skills come from repositories listed elsewhere here._ | rules-file |  | Apache-2.0 | 111.5k |
| [hesreallyhim/awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code) | Annotated list of about 280 Claude Code resources, with sections on design and on prose quality. _The most selective of the general lists we checked, with 19 entries on these two topics. Its licence forbids derivatives, so we link to it and copy nothing._ | list |  | CC-BY-NC-ND-4.0 | 59.6k |
| [alirezarezvani/claude-skills: design-qa](https://github.com/alirezarezvani/claude-skills/tree/HEAD/product-team/design-qa) | From a collection of several hundred skills: a design check that blocks unfinished work and only warns on template defaults. _Link this folder only. The same collection has a content humanizer that tells the agent to add anecdotes, opinions and fragments._ | skill |  | MIT | 31.0k |
| [elayadesign/ai-design-skills](https://github.com/elayadesign/ai-design-skills) | Two skills from one designer: a fixed landing-page skeleton with its own visual system, and a Figma workflow. _Replaces the model's default with another template: prescribed fonts, a required scroll-reveal section and slow entrances, applied to any web work._ | skill-pack |  | MIT | 17.4k |
| [google-labs-code/stitch-skills: taste-design](https://github.com/google-labs-code/stitch-skills/tree/HEAD/plugins/stitch-utilities/skills/taste-design) | From a skill pack for Google's Stitch design service: a skill that writes a design file meant to steer output away from the generic. _Needs an API key. It bans Inter, prescribes four replacement fonts and gives every active component an endless animation, which other entries list as tells._ | skill | tests | Apache-2.0 | 17.2k |
| [ibelick/ui-skills](https://github.com/ibelick/ui-skills) | Source of a directory site that indexes several hundred interface skills from other publishers, with a CLI and a remote MCP server. _A directory more than a rule set, and its tools fetch skill text at run time. The author's own 508-word baseline rules live in ibelick/skills._ | list |  | MIT | 11.9k |
| [kaankiziltug/logo-design-skill](https://github.com/kaankiziltug/logo-design-skill) | Logo skill with a pass for where marks drawn by a model fall short, and a script that audits the SVG. _The only logo skill we found. Three evals are defined, with no results published._ | skill | tests | MIT | 8.8k |
| [dominikmartn/nothing-design-skill](https://github.com/dominikmartn/nothing-design-skill) | One industrial monochrome style with fixed fonts and tokens, inspired by the Nothing brand. _A look to apply on request. It tells the agent never to trigger on its own, which is the right behaviour for a style preset._ | skill |  | MIT | 2.9k |
| [bitjaru/styleseed](https://github.com/bitjaru/styleseed) | Engine that locks an agent to a design system, with a router skill and 22 workflows. _Heavy for most uses. Listed for its reported finding that rules alone made one agent worse while a render, score and revise loop helped. We did not read the raw data._ | harness | benchmark | MIT | 1.1k |
| [Wholiver/swiftui-design-skill](https://github.com/Wholiver/swiftui-design-skill) | Ban list and design directions for SwiftUI apps. _The only native Swift entry. Its suggested replacements, warm white with a serif display face, are a default look in their own right._ | skill |  | MIT | 220 |
| [kosta4a/tactile-design](https://github.com/kosta4a/tactile-design) | One house style for product interfaces, written as roles and ratios, with a decision order that starts from the single next action. _Read it for the decision order. Its defaults, such as a 13 px body and half-pixel lines, are one look and can fail legibility checks._ | skill |  | MIT | 113 |
| [febbhav/signs-of-ai-design](https://github.com/febbhav/signs-of-ai-design) | Field guide to signs of generated design, with a reliability grade and a decay status for each sign. _Written like an encyclopaedia entry, and it tracks which signs have stopped working. Share-alike license._ | field-guide |  | CC-BY-SA-4.0 | 41 |
| [dani-z/frontend-design-skill-benchmark](https://github.com/dani-z/frontend-design-skill-benchmark) | Three prompts run once each with and without an older Anthropic frontend skill, graded by a model. _Cautionary evidence. The headline of 100% against 28% rests on circular checks, and the winning pages show looks that current skills flag._ | benchmark | benchmark | none | 24 |

Other languages:

| Repository | What it does | Language | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|---|
| [alchaincyf/huashu-design](https://github.com/alchaincyf/huashu-design) | Chinese design skill with a lint script and a ledger of past looks that manages repetition without bans. _Names the model's own cream, serif and terracotta look as a tell, and argues for adding options over banning them. No evals found._ | zh | skill | tests | MIT | 31.9k |
| [oil-oil/oil-ui](https://github.com/oil-oil/oil-ui) | Mostly Chinese design skill centred on review: an isolated reviewer, a thumbnail test and score caps that force a redo. _Worth reading for the review loop. Its tests cover the screenshot scripts only._ | zh | skill |  | MIT | 4.4k |

### Shipping and launch

Apps an agent calls finished before they are: routes that never check who is asking, keys in the browser bundle, screens with no error state, backups nobody restored, and readiness claimed without proof.

Distilled skill: [`anti-slop-shipping`](skills/anti-slop-shipping/SKILL.md) · Scorer rules: [`shipping.json`](scorer/rules/shipping.json)

| Repository | What it does | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|
| [addyosmani/agent-skills: shipping-and-launch](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/shipping-and-launch) | From a general engineering pack: a launch checklist, a staged rollout with thresholds for rolling back, and a rollback plan written before the deploy. _Written for teams with dashboards and feature flags, so heavy for a small app. Eval cases test a go decision under pressure from a sponsor, with no published results._ | skill | tests | MIT | 123.5k |
| [thedaviddias/Front-End-Checklist](https://github.com/thedaviddias/Front-End-Checklist) | A long-running checklist for web front ends, now 386 rules in 11 areas, with an MCP server and skills so an agent can review code or a live page against it. _Broad and ranked by priority, from security headers to privacy notices and share images. Some rules overlap, such as four on compressing images, and the MCP server is hosted by the author._ | list |  | MIT | 75.0k |
| [shieldfy/API-Security-Checklist](https://github.com/shieldfy/API-Security-Checklist) | A one-page checklist of API security measures: authentication, throttling, input and output handling, CI and monitoring. _Widely translated and still maintained. Each item is one line with no reason and no test, so an agent can tick it without checking anything._ | list |  | MIT | 23.4k |
| [mercari/production-readiness-checklist](https://github.com/mercari/production-readiness-checklist) | The production readiness checklist Mercari used for its Go microservices on Kubernetes, with the checks each service level must pass. _Made for services with an on-call team, not a first app. Worth reading for one standard: a backup counts only once a restore has been defined and tested. Last changed in 2021._ | list |  | MIT | 948 |
| [cyesuta/Code-Guardian-Aegis](https://github.com/cyesuta/Code-Guardian-Aegis) | A security audit prompt for vibe-coded projects, in 15 languages, that asks a model for an OWASP review and an attacker's story for each serious flaw. _Good on the leaks beginners make. It casts the model as an expert with 30 years of experience and asks for file and line, but gives no way to report a check it could not make._ | prompt |  | none | 210 |
| [PinoyFreeCoder/deployment-checklist](https://github.com/PinoyFreeCoder/deployment-checklist) | A pre-deployment checklist for web and mobile apps, graded blocker, should or nice, with a prompt that has an agent audit a repository against it. _Short and practical. An item passes only with a file and line, a config value or command output, and not applicable needs a reason. That rule makes an agent's audit worth reading._ | list |  | none | 50 |
| [Taimoorkhan1122/prod-readiness](https://github.com/Taimoorkhan1122/prod-readiness) | A Claude Code plugin that audits a whole repository before launch: one evidence pass, eight read-only reviewer agents, and a verdict of ship, fix then ship, or hold. _The best handling of evidence we read: each control is confirmed, searched for and not found, or out of sight from the code. Heavy to run, and it starts a local dashboard._ | harness | tests | none | 33 |
| [oskar-makarov/pipeline-md](https://github.com/oskar-makarov/pipeline-md) | A file an agent keeps in the repository as the release checklist of a vibe-coded app, in 16 stages, with blocking stages it must refuse to skip. _No stage closes without a check you can repeat, and every screen needs loading, empty and error states. In English and Russian. The README sells a Pro version._ | rules-file |  | MIT | 14 |
| [fractal-nyc/software-engineering-go-launch-checklist](https://github.com/fractal-nyc/software-engineering-go-launch-checklist) | A launch review written for an agent: 62 numbered checks from data and identity to billing and AI features, each marked pass, fail, unknown or not applicable. _The most complete of the agent checklists. A test file, a comment or a vendor's claim does not count as evidence, and nothing gets built just to tick a box. New, with few users._ | prompt |  | none | 6 |
| [kgoralski/microservice-production-readiness-checklist](https://github.com/kgoralski/microservice-production-readiness-checklist) | One engineer's readiness checklist for microservices: documentation, tests, observability, resilience, databases, security and cost. _Sound, and written for teams that run many services on cloud infrastructure. It credits the Mercari list among its sources._ | list |  | Apache-2.0 | 218 |
| [datamade/site-launch-checklist](https://github.com/datamade/site-launch-checklist) | A launch checklist for public websites from a civic tech studio: load testing, DNS, search indexing, analytics, accessibility, share cards and error pages. _Plain and practical for a content site. It says nothing about accounts, payments or secrets, so an app needs more than this._ | list |  | MIT | 127 |
| [boxed-dev/vibe-coding-security](https://github.com/boxed-dev/vibe-coding-security) | 69 pre-launch checks for apps made with AI app builders, strongest on Supabase row-level security, leaked keys and model features. _Specific, and many items say how to test them. The README sells a paid kit, and its incident figures come from third parties we did not verify._ | list |  | none | 17 |

### Charts and diagrams

Charts left on library defaults or crowded with decoration, and diagrams that are identical boxes joined by glowing arrows.

Distilled skill: [`anti-slop-dataviz`](skills/anti-slop-dataviz/SKILL.md) · Scorer rules: [`dataviz.json`](scorer/rules/dataviz.json)

| Repository | What it does | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|
| **[cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design)** | Diagram skill with hard budgets for nodes, arrows and accents, connector rules, and a script that verifies the geometry. _The only source we read that names the tells of generated diagrams and checks connectors by script. No blind evals._ | skill | tests | MIT | 80.5k |
| **[holtzy/dataviz-skills](https://github.com/holtzy/dataviz-skills)** | Skills for d3, ggplot2 and matplotlib, plus a chart review built on 61 caveats, each with what to look for, why, a fix and when it is fine. _The best chart source, written by known practitioners. The caveat list alone is non-commercial (CC BY-NC) inside an MIT repository._ | skill-pack |  | MIT | 214 |
| **[skthewimp/karthik-data-visualization-skill](https://github.com/skthewimp/karthik-data-visualization-skill)** | Pack of 18 chart and slide skills with a fixed eval page and a public post-mortem of six weeks spent adding a rule per failing chart. _Strong rules, and the most honest account of overcorrection in any area: the rule set nearly doubled, 16% of commits were reverts, and it was rolled back._ | skill-pack | evals | MIT | 54 |
| [tt-a1i/archify](https://github.com/tt-a1i/archify) | Skill and command line tool that turns a plan or a codebase into a diagram, with validation, source-evidence gates and a check in a real browser. _Strong validation. Its default look, dark with cyan and one monospace font throughout, is what two other entries list as the main tell of a generated diagram._ | tool | tests | Apache-2.0 | 105.7k |
| [z3tt/dataviz-skills](https://github.com/z3tt/dataviz-skills) | Compact chart principles, a review skill, typography and ggplot2 guidance from a known practitioner. _Short and sound. Its caveat list is a credited condensation of holtzy's, and the pack ships its author's own palette and fonts._ | skill-pack |  | MIT | 19 |
| [SNL-UCSB/data-visualization-skill](https://github.com/SNL-UCSB/data-visualization-skill) | Skill for research-paper figures, with a presentation gate of runnable checks on fonts and rendered output. _Thorough for LaTeX papers and heavy elsewhere at about 7,000 words. Source of the rule that a paper figure carries no title inside it._ | skill |  | MIT | 5 |

Other languages:

| Repository | What it does | Language | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|---|
| [larashero3-dotcom/lieflat-charts](https://github.com/larashero3-dotcom/lieflat-charts) | Chinese chart skill with HTML template galleries and a validator that rejects random demo data and colours outside the palette. _Good taste rules. Non-commercial, and the public set is a subset of a paid collection that the skill tells the agent to mention._ | zh | skill | tests | PolyForm-Noncommercial-1.0.0 | 7.1k |

### Slides

Decks made of bullet walls, topic titles and stock layouts.

Distilled skill: [`anti-slop-slides`](skills/anti-slop-slides/SKILL.md) · Scorer rules: [`slides.json`](scorer/rules/slides.json)

| Repository | What it does | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|
| **[anthropics/skills: pptx](https://github.com/anthropics/skills/tree/HEAD/skills/pptx)** | Anthropic's PowerPoint skill, with scripts that render thumbnails and search for placeholder text. _The clearest list of generated-slide tells in English: accent lines under titles, colour bars, default blue. It also suggests icons in coloured circles, which others flag._ | skill | tests | Apache-2.0 | 205.6k |
| **[zarazhangrui/frontend-slides](https://github.com/zarazhangrui/frontend-slides)** | Skill for HTML decks with style presets, density modes, a rule to split a slide before shrinking its text, and screenshot checks. _The most used slide skill, with an explicit paragraph on avoiding generic output. No tests or evals, and its presets push decorative gradients._ | skill |  | MIT | 34.0k |
| [tw93/Kami: kami](https://github.com/tw93/Kami/tree/HEAD/plugins/kami/skills/kami) | Skill for documents, decks and landing pages. Its anti-patterns file numbers 57 patterns, among them empty content, invented metrics and decorative charts. _The best document-level list of tells in its batch, with checks a script can run and eval cases with score gates._ | skill | evals | MIT | 12.8k |
| [Gabberflast/academic-pptx-skill](https://github.com/Gabberflast/academic-pptx-skill) | Skill for academic talks: action titles, the ghost-deck test, one exhibit per slide and minimum font sizes. _Solid rules for research talks. No tests or evals._ | skill |  | MIT | 1.8k |
| [LearnPrompt/humanize-ppt](https://github.com/LearnPrompt/humanize-ppt) | Outline director and deck check-up, with static checks for HTML and PowerPoint files and a cap of three repair rounds. _Useful as an outline and review layer on top of a renderer, and it says what its scan cannot catch. Depends on other skills._ | skill | tests | MIT | 1.0k |
| [eduardo-de-bastiani/slideshow-skill](https://github.com/eduardo-de-bastiani/slideshow-skill) | Skill for single-file HTML decks, phrased almost entirely as what to do, with a separate file on visual direction. _The best-written small slide skill. Created days before we read it, so untested by time._ | skill |  | MIT | 43 |
| [patrick-fu/frontend-harness-slides](https://github.com/patrick-fu/frontend-harness-slides) | Small engineering harness for HTML decks with a final copy check and 16 written evals. _Small and new. Its evals are checklists of expected output, with no published results._ | skill | examples | MIT | 47 |

Other languages:

| Repository | What it does | Language | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|---|
| [op7418/guizang-ppt-skill](https://github.com/op7418/guizang-ppt-skill) | Chinese slide skill with a long checklist and a validator that measures overflow and whitespace after rendering. _Strong checklist tied to two house templates. AGPL, and the README carries sponsor links._ | zh | skill | tests | AGPL-3.0 | 31.0k |
| [carnot-tech/jinba-consulting-pptx-skill](https://github.com/carnot-tech/jinba-consulting-pptx-skill) | Japanese consulting-slide skill with deck and layout linters and a large test suite. _The most rigorous slide source and the only one with a tested linter. Commercial use, internal business decks included, needs a paid license._ | ja | skill | tests | PolyForm-Noncommercial-1.0.0 | 1.7k |

### Images

Generated images with the familiar sheen, and field guides for spotting them.

| Repository | What it does | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|
| [Emily2040/nano-banana-image-skill](https://github.com/Emily2040/nano-banana-image-skill) | Modular prompt skill with a machine-readable list of prestige keywords, a rewrite for each and rules for styles that collide. _The only checkable list of prompt slop we found. Its validator checks the structure of the repository and never looks at an image._ | skill-pack |  | Apache-2.0 | 37 |
| [AgriciDaniel/banana-claude](https://github.com/AgriciDaniel/banana-claude) | Claude Code plugin for image generation that includes a read-only critic agent. _Mostly a generation tool. Listed for the critic: required facts first, craft second, then a verdict, with the image treated as untrusted data._ | tool |  | MIT | 1.3k |

Other languages:

| Repository | What it does | Language | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|---|
| [threerocks/sweety-image-art-direction](https://github.com/threerocks/sweety-image-art-direction) | Chinese art-direction skill for image prompts that names the usual failures: fragmented detail, plastic surfaces, fake lighting, the template look. _The best art-direction source we found, and it keeps the user's named style above its own defaults. No tests._ | zh | skill |  | MIT | 102 |
| [Jimmy-ai-studio/cinematic-image-prompt-skill](https://github.com/Jimmy-ai-studio/cinematic-image-prompt-skill) | Chinese prompt skill with a catalogue of default image failures and the practice of locking only the failures a given image risks. _Small, and a credited derivative of another prompt skill. The failure catalogue is the useful part._ | zh | skill |  | custom | 15 |

### Video and motion

Generated video and motion graphics, and skills that give them direction.

| Repository | What it does | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|
| **[Tejashmakwana/motionmaxxing](https://github.com/Tejashmakwana/motionmaxxing)** | Skill for brand and launch films with render, look and lint scripts, gates computed from the render, and a long catalogue of tells. _The top source for film-style motion and for overcorrection: each tell comes with the condition under which it works. Very new, and tied to a product by a notice line._ | skill | tests | Apache-2.0 | 2.0k |
| [heygen-com/hyperframes: hyperframes](https://github.com/heygen-com/hyperframes/tree/HEAD/skills/hyperframes) | From an HTML-to-video tool: short look and review rules against default looks, backed by a check command that reports measurable faults. _A generator first. Sharp on two points others miss: a ban only moves the model to its next default, and a score out of 10 finds nothing to fix._ | skill | tests | Apache-2.0 | 97.2k |
| [LottieFiles/motion-design-skill](https://github.com/LottieFiles/motion-design-skill) | Motion fundamentals for agents: timing, easing and choreography, with a severity checklist. _Sound basics with no anti-slop aim. Some of its advice, such as always building an ambient layer, is what other entries flag._ | skill |  | MIT | 4.3k |

Other languages:

| Repository | What it does | Language | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|---|
| [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) | Chinese skill that generates product promos, with a long rule file on rhythm, camera, sound and on-screen copy. _A generator, but its rule file reads like case law and defines an independent review step. No tests or evals found._ | zh | skill |  | Apache-2.0 | 25.7k |

### Agent reply style

Prompts and output styles that make an agent's replies short and direct.

Distilled skill: [`anti-slop-chat-style`](skills/anti-slop-chat-style/SKILL.md) · Scorer rules: [`chat-style.json`](scorer/rules/chat-style.json)

| Repository | What it does | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|
| **[JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman)** | Terse-reply skill inside a larger token-saving toolset, with a list of the cases where full prose is required. _Good core rules and candid numbers: 3% less output than a plain request to be concise, and about no change in total cost. Only the 740-word skill matters here._ | skill | benchmark | Apache-2.0 | 125.5k |
| **[ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd)** | Ten rules for replies that lead with the answer, each with a bad and a good example, and a check to run before sending. _Clear, short and widely adopted. Its results file is honest: a blind eval gain of about 0.4 points, a release gate that failed, and one rule that caused a regression._ | skill | evals | MIT | 65.3k |
| **[alexgreensh/attention-span](https://github.com/alexgreensh/attention-span)** | Three output styles and a summary skill, benchmarked on 12 coding tasks with hidden tests and no model as judge. _The best-evidenced style source: same pass rate, replies about 43% shorter, the answer in the first line 75% of the time against 3%. AGPL, and heavy on bold and emoji._ | skill-pack | benchmark | AGPL-3.0 | 1.6k |
| [hexiecs/talk-normal](https://github.com/hexiecs/talk-normal) | A 545-word system prompt in English and Chinese for direct chat answers, with a log of how one rule fared across versions. _The best public evidence on phrasing a rule so a model obeys it: move it up the prompt, show a bad and a good pair, describe the structure._ | prompt | evals | MIT | 1.9k |
| [NB-Corp/gpt-with-taste](https://github.com/NB-Corp/gpt-with-taste) | Standing prompts and turn reminders for GPT coding agents, packaged for 12 tools. _Distinctive reply rules: disclose only what changes the reader's next action, and drop the list of what was left alone. Tuned for GPT models._ | prompt | examples | MIT | 1.1k |
| [ehmo/slopkit](https://github.com/ehmo/slopkit) | Two skills, one for writing that ships and one for the agent's own replies, each with benchmark notes. _Candid about its own results: on real output from five tools, 23 of 25 cases tied and its own skill came last on the mean. The headline table in its README is a coverage rubric._ | skill-pack | benchmark | MIT | 118 |
| [aaddrick/attention-control](https://github.com/aaddrick/attention-control) | Reply-style skill that adds a controlled-English layer with numeric limits on top of the i-have-adhd rules. _The most checkable reply rules we read, with two eval runs and a ledger that criticises its own rubric. Very few stars._ | skill | evals | MIT | 168 |
| [smixs/awesome-claude-output-styles](https://github.com/smixs/awesome-claude-output-styles) | 17 output styles for Claude Code, a benchmark harness and a field guide to the model's verbal habits. _Mostly novelty styles. Two are well made, and it explains why its list of tells stays out of the prompt: a model repeats what a ban mentions._ | skill-pack | examples | MIT | 156 |
| [talhapythoneer/anti-sycophancy-prompt](https://github.com/talhapythoneer/anti-sycophancy-prompt) | A 760-word system prompt against flattery and agreement by default, with 42 cited sources. _Clear and small: judge the content, hold a position unless given new evidence, never open with praise. States its own limit._ | prompt |  | MIT | 29 |

### Measurement

Tools that count slop: over-represented phrases, scores, samplers and benchmarks. Use them to check whether a rule changes anything.

| Repository | What it does | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|
| **[sam-paech/slop-forensics](https://github.com/sam-paech/slop-forensics)** | Toolkit that finds the words and phrases a model overuses against a human baseline, and builds slop lists and model family trees. _The standard way to derive a word list from data in place of opinion. The default lists lean on fiction and are noisy._ | tool | examples | MIT | 373 |
| **[SprocketLab/slop-code-bench](https://github.com/SprocketLab/slop-code-bench)** | Benchmark that scores how code erodes as an agent extends its own work across checkpoints, with a judge rubric of about 45 named patterns. _The only benchmark we found that measures slop in code over time. It needs Docker and API keys. We did not read its results or the paper._ | benchmark | benchmark | MIT | 368 |
| [sam-paech/antislop-sampler](https://github.com/sam-paech/antislop-sampler) | Sampler that backtracks during generation when a banned phrase starts to appear, described in a paper. _Prevention at generation time. It needs token probabilities, so it works with local models and not with hosted APIs._ | sampler | evals | Apache-2.0 | 361 |
| [sam-paech/slop-score](https://github.com/sam-paech/slop-score) | In-browser metric and model leaderboard: 60% slop words, 25% not-X-but-Y patterns, 15% slop trigrams. _Simple and inspectable. It measures wording and is silent on structure, where the durable tells are._ | benchmark | benchmark | custom | 44 |
| [microsoft/SkillOpt](https://github.com/microsoft/SkillOpt) | Research code that tunes a skill file through scored runs and accepts an edit only when a held-out score improves. _A method for testing a skill, with no rules of its own. Its evidence is the paper and benchmarks its README describes, which we did not check._ | tool | benchmark | MIT | 19.7k |
| [labarba/sciwrite](https://github.com/labarba/sciwrite) | Audit skill for scientific prose, published with an eval that runs each test with and without the skill. _Says nothing about AI text. Listed for its eval notes: 0.74 against 0.56 mean pass rate on single runs, and the skill failed to load in three of seven tests._ | skill | evals | CC-BY-4.0 and BSD-3-Clause | 1.2k |

Other languages:

| Repository | What it does | Language | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|---|
| [alchaincyf/darwin-skill](https://github.com/alchaincyf/darwin-skill) | Chinese skill that keeps an edit to another skill only if blind-judged outputs improve against a bare-model baseline. _The most relevant of the skill-tuning tools: it judges what a skill produces and ignores how the file reads. We did not verify the papers it cites._ | zh | skill | examples | MIT | 7.2k |

### Defences

For people on the receiving end: triage for low-effort pull requests, blocklists and filters.

| Repository | What it does | Kind | Evidence | License | Stars |
|---|---|---|---|---|---|
| **[peakoss/anti-slop](https://github.com/peakoss/anti-slop)** | GitHub Action with 33 rule-based checks for low-effort pull requests: account history, shape of the change, description quality. No model involved. _The established option. It can close and lock, its account checks penalise real newcomers, and it needs the pull_request_target trigger. AGPL._ | github-action | tests | AGPL-3.0 | 897 |
| **[alvi-se/ai-ublock-blacklist](https://github.com/alvi-se/ai-ublock-blacklist)** | Blocklists of AI content farms for uBlock Origin and uBlacklist, generated from JSON with a reason and references for each site. _The best-kept list. It documents how to recognise a farm and blocks the offending blog, leaving the platform that hosts it alone._ | blocklist | tests | GPL-3.0 | 737 |
| [laylavish/uBlockOrigin-HUGE-AI-Blocklist](https://github.com/laylavish/uBlockOrigin-HUGE-AI-Blocklist) | More than 1,000 sites with AI imagery, for cleaning image search results, with an opt-in list for sites that mix human and generated work. _The most popular list, last updated in October 2025. Broader than its name: the main list also hides legitimate AI tools._ | blocklist |  | CC0-1.0 | 5.9k |
| [pablocaeg/sloptotal](https://github.com/pablocaeg/sloptotal) | Self-hosted ensemble of 23 text detectors with its own benchmark of 1,626 human and 1,626 machine texts. _The most honest detector we found: it reports false positives by population, among them 15% of English-learner essays, and says where it fails._ | detector | benchmark | MIT | 202 |
| [43081j/ai-policy](https://github.com/43081j/ai-policy) | Four versioned AI contribution policies that a project can copy, with a site that helps pick one. _The clean reference for maintainers who want a written policy and no bot. Each policy runs between 128 and 402 words._ | policy |  | MIT | 73 |
| [NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector) | Static scanner for agent skill files, with 71 vulnerability patterns such as prompt injection and data exfiltration. _About the security of skills, with nothing on output quality. Listed because every skill in this index is text that an agent will obey._ | scanner |  | Apache-2.0 | 29.1k |
| [google-deepmind/detectorscope](https://github.com/google-deepmind/detectorscope) | Research code that turns a detector's decision into a sum of named, validated features with positions in the text. _No ready product, but the best answer we found to the question of why a text was flagged._ | detector | benchmark | Apache-2.0 | 507 |
| [Phineas1500/sieve-ai-image-detector](https://github.com/Phineas1500/sieve-ai-image-detector) | Chrome extension that runs a local model and labels images with a probability, benchmarked on 36,384 held-out images. _The best-evidenced image detector for browsing, and it documents a regression its own benchmark missed. Treat the label as one piece of evidence._ | extension | benchmark | MIT | 50 |
| [Abdalkaderdev/effortgate](https://github.com/Abdalkaderdev/effortgate) | GitHub Action for pull requests and issues that checks evidence of effort and ignores writing style. _The clearest statement of the evidence-over-style approach, with dry-run as the default. No adoption yet._ | github-action | tests | MIT | 0 |
| [fairpr/fairpr](https://github.com/fairpr/fairpr) | GitHub Action and local command that put a doubtful pull request on hold with one comment. Contributors can run the same check first. _The best design on paper: it never closes, has a dry-run mode and publishes a benchmark on 972 real pull requests. No adoption yet, and we did not read the report._ | github-action | benchmark | MIT | 0 |

<!-- index:end -->

## How this was made

Claude agents did the reading, directed by the maintainer, in December 2026. They read each repository through the GitHub API and cloned and ran nothing. The notes they wrote are in [research/](research/), with a list at the end of each file of what was not read or could not be verified. The skills, the rules and the verdicts were written from those notes.

A project about generic AI output that was written with an AI model owes its readers that disclosure, and a way to check the work. The scorer runs on every document here in CI, the eval replies are published, and a wrong verdict is a bug: [report it](../../issues/new?template=dispute-verdict.yml).

## What is left out

Tools built to get past AI detectors, plagiarism checkers or watermarks are not listed. Writing well and hiding authorship are different goals.

Copies and re-uploads are not listed while the original exists. The reading notes in [research/](research/) name the ones we found and say why each was dropped.

Large general collections and feature guides with nothing on output quality are not listed, however many stars they have. The reading notes name the ones we checked.

General-purpose linters are not listed either, although they catch a large share of code slop. Before reaching for anything here, turn on the linter and type checker your language already has.

## Contribute

Add a repository, propose a scorer rule, or improve a skill. Each has a template and an automated check, and [CONTRIBUTING.md](CONTRIBUTING.md) walks through all three. In short:

```bash
python3 scripts/new_entry.py owner/name --domain writing --kind skill
python3 scripts/build_index.py
python3 scripts/validate.py
```

Skill changes need eval numbers, and rule changes need examples that should and should not match. That keeps the project from turning into the thing it lists.

## License and credit

Content (the index, skills, rule sets, prompts and notes) is licensed under [CC BY 4.0](LICENSE). Code is licensed under [Apache 2.0](LICENSE-CODE). Both require credit.

If you copy, republish, translate, bundle or adapt anything here, show this where your readers will see it:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Say so if you changed the material, and keep the credit line at the end of each skill. [NOTICE](NOTICE) has the details. You owe no credit for text, code or designs you produce while using the skills or the scorer.

The repositories in the index belong to their authors and keep their own licenses. This project links to them and does not redistribute them.
