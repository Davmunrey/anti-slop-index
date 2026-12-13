# Contributing

## Pick a first contribution

| Time | What to try | Share the result |
| --- | --- | --- |
| 5 minutes | [Compare two answers](https://davmunrey.github.io/anti-slop-index/compare/) without knowing which one used a skill. | [Submit your choices](https://github.com/Davmunrey/anti-slop-index/issues/new?template=compare-answers.yml) and say why you chose one. |
| 10 minutes | [Open the report viewer](https://davmunrey.github.io/anti-slop-index/reports/). Test keyboard access or a phone browser. | [Browser checks](https://github.com/Davmunrey/anti-slop-index/issues/14) need a device, browser version and steps. |
| 15 minutes | [Replay a business rule](examples/maintenance/#replay-a-business-rule). Write a failing case and a correction for the same input. | [Report the behavior](https://github.com/Davmunrey/anti-slop-index/issues/new?template=bug.yml) with invented code and the observed results. |
| Longer | [Check a rule in your language](https://github.com/Davmunrey/anti-slop-index/issues/52) or [repeat an evaluation](https://github.com/Davmunrey/anti-slop-index/issues/10). | Link the evidence and credit any collaborator who agrees to be named. |

[Browse open tasks](https://github.com/Davmunrey/anti-slop-index/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22help%20wanted%22) or [report a security concern privately](SECURITY.md#report-a-problem).

## Reproduce a missed bug

A useful first contribution is a small example that a maintainer can run locally. Start from the [booking case](examples/booking/pair.json). From the root of a trusted clone with Node 18+ and Python 3.9+, check the supplied pair first.

```sh
node bin/anti-slop.cjs code cases --replay examples/booking/pair.json
```

1. Copy the file to a new `sold-seat.json`. Set `example.args` to `[true, false]`. A sold seat should still return `409`.
2. In `original`, replace `if sold:` with `if held:`. Leave the corrected function alone.
3. Run `node bin/anti-slop.cjs code cases --replay sold-seat.json --report`. The original should return `201` on line 4 and the correction should pass. The command prints a local draft.

Now try your own [invented pair](examples/maintenance/#make-your-own-example). Include one input that exposes the error and a nearby input that should still work. If the checker misses the error or flags the correction, [share the steps](https://github.com/Davmunrey/anti-slop-index/issues/new?template=bug.yml). Remove private details first. For a change to the checker, turn the example and its control into a regression test in `tests/`.

## Plan your pull request

From the root of a trusted clone, get a checklist for your changes. The planner prints commands and never runs the suggested checks. By default it reads staged, unstaged and untracked paths. Use `--staged` for the next commit or `--base main` for a branch. Git discovery requires Git with `--no-lazy-fetch`. Pass file names directly without Git. JSON output includes paths, so review it before sharing.

```sh
python3 scripts/contribute.py
python3 scripts/contribute.py --staged
python3 scripts/contribute.py scorer/rules/writing-es.json
```

For changes to the verifier, add a failing example and a nearby example that must pass. Check both versions before changing the recorded outcome. For [the report viewer](examples/amplify/), check offline access and the network boundaries. See [tooling and docs](#tooling-and-docs) for other code changes.

Choose the guide that fits your change.

1. [An index entry](#add-a-repository-to-the-index): a repository worth listing, or a correction to one.
2. [A scorer rule](#add-or-fix-a-scorer-rule): a pattern a script can detect, with examples that prove it.
3. [A skill change](#change-a-skill): a line of guidance for a model, with eval numbers.

Use Python 3.9 or newer for the checks in the [pull request template](.github/PULL_REQUEST_TEMPLATE.md). Before you push, run both commands.

```bash
python3 scripts/validate.py
python3 -m unittest discover -s tests
```

CI also [measures coverage](tests/README.md) for each Python module, page script and worker file.

Keep the checklist sections that apply to your change. If a check did not run, leave it unticked and explain why. Use invented examples in public reports. Remove private drafts, personal details and credentials from logs and attachments. Report harmful instructions or vulnerabilities [privately](SECURITY.md#report-a-problem).

## Add a repository to the index

Each entry is one small JSON file, so two pull requests never touch the same file.

```bash
python3 scripts/new_entry.py owner/name --domain writing --kind skill
```

This fetches the stars, license and last push, then writes `index/writing/owner--name.json`. Open it and fill in three fields:

| Field | What to write |
|---|---|
| `summary` | One sentence saying what the repository does. Your words, 30 to 220 characters. |
| `verdict` | One sentence saying why it earns a place, or the caveat a reader should know. It can be critical. |
| `evidence` | The strongest proof you found that it works: `none`, `examples`, `tests`, `evals` or `benchmark`. |

Optional fields: `languages` (for example `["zh"]` for a Chinese-only skill), `context_words` (the size of the file an agent loads), `title` and `github_license` (see below). Entries in UI kits and design systems also take `make_it_yours`: the one or two changes, named by token, variable or file, that move the kit's output furthest from its stock look. Same length limits as the verdict.

When only one folder of a large repository is relevant, list the folder:

```bash
python3 scripts/new_entry.py owner/name --path skills/copywriting --domain writing --kind skill
```

The entry then links to that folder, and one repository can have an entry in more than one area. GitHub reports a license for the repository only, so set `license` by hand if the folder has its own.

When GitHub cannot name a license (it reports `custom` or `none`), or the entry points at a folder, the weekly refresh asks a maintainer to read the license file. After you read it, set `license` to what the file says and `github_license` to what GitHub reports. The refresh stays quiet about that entry until GitHub's answer changes.

Then rebuild the README tables, the area pages and the site, and validate:

```bash
python3 scripts/build_index.py
python3 scripts/build_site.py
python3 scripts/validate.py
```

For a resource that is not on GitHub, copy an existing `web--*.json` entry and set `url`, `slug` and `title` in place of `repo`.

### What gets in

- It reduces generic AI output, measures it, or helps people on the receiving end of it.
- It has content of its own. Forks, re-uploads and translations with no changes are listed only when the original is gone.
- You have read its main files. The README alone is not enough to write a verdict.
- If the project is yours, say so in the pull request. A maintainer writes the verdict. You can [suggest your repository](https://github.com/Davmunrey/anti-slop-index/issues/new?template=suggest-repo.yml) without supplying a verdict.

A missing license does not block an entry. The index links to repositories and does not copy them, so we list the license as `none` and readers can decide.

### What stays out

- Tools built to get past AI detectors, plagiarism checkers or watermarks. Writing well and hiding authorship are different goals, and this index covers the first.
- Repositories that exist to sell a paid product and give nothing usable for free.
- Lists of other lists.

### Tiers

`core` marks the entries a newcomer should read first. Maintainers assign it after reading the repository in full. Propose new entries as `notable`, or `niche` when they serve one language, framework or field.

Entries are removed when the repository vanishes, turns into an advert, or is archived and has a better replacement in the index.

### If you disagree with a verdict

Open a [verdict correction](https://github.com/Davmunrey/anti-slop-index/issues/new?template=dispute-verdict.yml) and point to what we can read. A verdict changes on evidence. [REVIEW.md](REVIEW.md) says how maintainers handle it.

## Add or fix a scorer rule

Rules live in `scorer/rules/<area>.json`. A rule looks like this. The example only shows the format: W003 already covers this pattern.

```json
{
  "id": "W023",
  "title": "Sentence that ends by announcing significance",
  "why": "The claim of importance replaces the fact that would show it.",
  "regex": ", (highlighting|underscoring|reflecting) (its|their|the) \\w+",
  "weight": 2,
  "sources": ["wikipedia:Signs_of_AI_writing", "blader/humanizer"],
  "should_match": ["The bridge opened in 1932, highlighting its role in the region.",
                   "Sales rose, underscoring the need for more staff."],
  "should_not_match": ["She spent the afternoon highlighting the report in yellow.",
                       "Reflecting the light, the lake looked white."]
}
```

- Use `phrases` (a word list; end a stem with `*` to catch its endings) or `regex`, not both.
- `weight` is 1 for a mild tell, 2 for one most readers notice, 3 for one that is close to proof.
- `allowance` is how many hits per 1,000 words (or per 100 lines) are free. Use it for things that are fine in moderation, such as dashes.
- `ignore` is an optional regex. A hit that starts inside one of its matches does not count. Use it when the pattern is right and one context is not, such as the dash between a term and its description in a list. Each alternative in it needs a `should_not_match` example that it clears.
- Rules for another language go in a file of their own, named after the area and the language code, such as `writing-es.json`, with `"language": "es"`. Write the rules for that language from sources in it. Do not translate the English list. The scorer picks `writing-es` for prose in Spanish. A language already in `FUNCTION_WORDS` in `scorer/slop_score.py`, or one the scorer names from its script (see `_script_language`), needs only its rule file; a new one also needs a list of its common short words there. Run the rules over that language's Wikipedia articles from before 2022 with `scripts/false_positives.py`, as [the results for 30 languages](evals/results/2026-12-09-wikipedia-languages/README.md) did, and read every hit. The sources go in `research/languages.md`.
- `"scored": false` makes the rule a notice. Its hits are listed under the score and never count. Use it for something a writer should check before publishing that is not a tell, such as a gap left on purpose.
- `sources` needs two independent sources that list the pattern, or a link to data.
- `should_match` and `should_not_match` are the rule's tests. The validator runs them. Give at least two of each, and one `should_match` for every alternative in a `regex`: the validator names any alternative that no example reaches. Include a human-written near miss in `should_not_match`.
- The site shows the number of rules, so run `python3 scripts/build_site.py` before `validate.py`.
- Before you send a rule, run it over text you know a person wrote, such as a manual or code from before 2022: `python3 scripts/false_positives.py FOLDER --domain writing`. Read the hits. A rule that fires on ordinary human text needs a narrower pattern or an allowance.

If the scorer flags ordinary human work, open a [false positive](https://github.com/Davmunrey/anti-slop-index/issues/new?template=false-positive.yml) issue, or send a pull request that adds the passage to `should_not_match` and narrows the pattern until it passes.

## Change a skill

| What you found | Where to start |
|---|---|
| A task the current skills miss | [Propose a new skill](https://github.com/Davmunrey/anti-slop-index/issues/new?template=propose-skill.yml) with a small example and two independent sources. |
| One instruction to add to a skill | [Propose a rule](https://github.com/Davmunrey/anti-slop-index/issues/new?template=propose-rule.yml) and choose “Skill line”. |
| An edit lost a fact or broke an instruction | [Report the failed task](https://github.com/Davmunrey/anti-slop-index/issues/new?template=task-regression.yml) with the request, result and what should have stayed true. |

To draft a new skill, copy [SKILL.md.template](.github/examples/SKILL.md.template) and [SOURCES.md.template](.github/examples/SOURCES.md.template) into `skills/anti-slop-<area>/`. Drop the `.template` suffix from both filenames. Replace `anti-slop-example` with the folder name and fill in the brackets. Match each numbered instruction to a row in `SOURCES.md`. Put links to the files you read in that row. Keep the credit lines.

Skills are deliberately short. A long rule list costs context on every use and a model follows it less closely, so each `SKILL.md` body has a budget of 800 words and CI enforces it.

- When a skill is at its budget, adding a line means cutting or merging another. Say which in the pull request.
- Prefer an instruction that says what to do over a ban. Bans tend to trade one tic for the next.
- A new line needs two independent sources, credited in the skill's `SOURCES.md`.
- Skills contain no shell commands and no links outside this repository. See [SECURITY.md](SECURITY.md).
- The credit line at the end of each skill stays.
- The README and the site show each skill's word count, so run `build_index.py` and `build_site.py` before `validate.py`.

Show that the change helps. Run the evals before and after your edit, three runs each, and paste both tables in the pull request:

```bash
python3 evals/run_evals.py --domain writing --runs 3
```

One run is not enough. In [our own run](evals/results/2026-12-08-sonnet-3runs/README.md) the same model with the same instruction scored 13.4 in one run and 4.8 in another.

The runner calls the `claude` command line tool, so it uses your own account. To use another model or agent, export the prompts with `--dump-jobs`, save the replies and score them with `--score`.

A change that does not move the numbers, or moves them the wrong way, will not be merged, however sensible it sounds. The scorer counts some of the same patterns the skills warn about, so a better score shows that the skill is followed. It does not show that readers prefer the result. Say so if you have evidence of the second kind.

To gather that evidence, send people who did not write the skill to [the comparison page](https://davmunrey.github.io/anti-slop-index/compare/). It shows each request with two replies as A and B, in an order of its own for each rater, and asks which they would rather receive. The page carries no record of which reply had the skill: each reply is known by a hash of its file. Raters paste their answers into an issue. Save each issue's body as a file and count them:

```bash
python3 evals/blind_sheet.py --tally evals/compare.json answers/*
```

The tally lists every answer with its reason, then the totals for each area, and how often the reply shown as A was chosen. `evals/compare.json` names the runs on the page; after changing it, run `python3 scripts/build_site.py`. Chart scripts in Python are left out until someone renders them.

For a run that is not on the page, build a sheet to send yourself. Its key stays with you:

```bash
python3 evals/blind_sheet.py evals/results/2026-12-08-sonnet-3runs --out blind/
python3 evals/blind_sheet.py --tally blind/key.json answers/*.csv
```

## Tooling and docs

Scripts use the standard library only. Add a test in `tests/` for any change to `scorer/slop_score.py`. Documentation has to pass the project's own writing rules, which the validator checks.

## Licensing of contributions

By opening a pull request you agree that your contribution is licensed under the project's licenses: CC BY 4.0 for content and Apache 2.0 for code. See [NOTICE](NOTICE).

Do not paste text from other projects into a skill or rule. Describe the pattern in your own words and credit the source in `SOURCES.md`.

## How decisions are made

Maintainers listed in [CODEOWNERS](.github/CODEOWNERS) review and merge, following [REVIEW.md](REVIEW.md). If you work with a coding agent, point it at [AGENTS.md](AGENTS.md). Evidence outranks opinion: an eval result, a failing example or a second source settles most disagreements. When it does not, the maintainers decide and write down why in the pull request.

Everyone taking part follows the [Code of Conduct](CODE_OF_CONDUCT.md).


## Check the editor

The editor in `docs/review/index.html` is generated from `scripts/review/` and the scorer rules. Edit the sources, then run `python3 scripts/build_site.py`. Open the resulting HTML file directly in a modern browser. Try a writing example, set a baseline and edit the sentence. Check the line selection, the Changes view and the downloaded counts.

The site build uses only Python. To compare the JavaScript engine with Python on every rule example, run `python3 scripts/check_web_rules.py` with Node 18 or newer on the path. Add `--evals` to include saved replies. No JavaScript packages are needed. When adding a new regex construct, check the translation in `scripts/web_rules.py` before accepting a score change.

### Browser checks

Run `python3 scripts/check_site_browser.py firefox` or `python3 scripts/check_site_browser.py google-chrome` with the browser on your path. You can also give the full path to its executable. Each run uses a temporary profile and serves the five generated pages on the loopback address. It checks the homepage edits, directory, skill links, offline scorer and comparison setup at phone and desktop widths. The test stops before opening any archived replies.
