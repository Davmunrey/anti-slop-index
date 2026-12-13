# The scorer

`slop_score.py` reads a file and counts the tells of generic AI output that a script can detect. It needs Python 3.9 or newer and nothing else.

[Back to the project](../README.md) · [Install agent instructions and run local code checks](../examples/project-guides/) · [Review pull requests](../examples/pr-review/)

## Run it

```bash
python3 scorer/slop_score.py draft.md
python3 scorer/slop_score.py src/ site/index.html
python3 scorer/slop_score.py docs/ --max-score 8
```

The last command exits with an error when any file scores above 8. The interactive report puts each excerpt under its rule and shows whether the file exceeded the limit.

### Terminal themes

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/terminal-dark.svg">
  <img src="../assets/terminal-light.svg" alt="The draft scores 20 and exceeds 6. The revision scores zero. Each rule has a line number and an excerpt.">
</picture>

The example uses [these two files](../examples/readme-review/). To try it from the project root, run either command below.

```sh
python3 scorer/slop_score.py examples/readme-review/draft.md --theme dark
python3 scorer/slop_score.py --explain W007 --theme light
```

The default, `--theme auto`, uses your terminal's palette. On a true-color terminal, choose `light` or `dark` to match the background. Red marks a matched rule. Blue marks a notice, a command to inspect a rule, or a label. Counts and threshold messages stay readable without color.

Use `--theme plain` for the compact report. Pipes, redirected files, a nonempty `NO_COLOR` or `TERM=dumb` also select plain text. JSON and SARIF always keep their machine format.

### Plain output

```
draft.md  [writing]  99 words  score 135.0 per 1,000 words
  W019  x7   AI vocabulary, as a cluster: L3 "game-changer"; L5 "tapestry"; L5 "fostering"
  W004  x1   Assistant residue: L13 "I hope this helps"
  W013  x3   Bold label on every list item: L7 "- **Flexibility:**"; L8 "- **Savings:**"; L9 "- **Reach:**"
  W001  x1   Not X, but Y: L3 "It's not just about flexibility, it's"
  W002  x1   Inflated significance: L13 "stands as a testament"
  W003  x1   Trailing clause that comments on the fact: L5 ", highlighting"
```

`--list-rules` prints every rule, and `--domain` sets the area by hand.

### Review a finding

These commands use the current checkout. If your editor has unsaved changes, pipe the buffer to the scorer and give it a filename. It uses the extension and the text to pick the same rules as for a file on disk.

```bash
printf '%s\n' '# Loop through the rows' | python3 scorer/slop_score.py - --stdin-filename import.py
python3 scorer/slop_score.py --explain C001
python3 scorer/slop_score.py --explain E001 --json
```

The first command flags the comment on line 1. The second shows why, how the rule counts, examples that pass and fail, and the sources. The third gives the same detail for a Spanish rule as JSON. Use `--list-rules --json` to export the full catalogue.

With just `-`, the scorer treats input as prose. Use `--domain writing-es` for a short Spanish message when there are too few words to guess the language.

If a rule does not fit the file, skip it for one run. Each ID must exist. Skipped rules leave both the report and the score.

```bash
python3 scorer/slop_score.py draft.md --ignore-rule W001 --ignore-rule W019 --max-score 8
```

### Export line annotations

```bash
python3 scorer/slop_score.py src/ --sarif > review.sarif
python3 scorer/slop_score.py src/ --json > scores.json
```

The SARIF 2.1.0 report groups hits by rule and line range, even beyond the three examples shown in the text report. It includes file paths and rule explanations but omits source excerpts. A warning means the rule added to the score for the file. A note marks a notice or a rule within its allowance. Run from the checkout root to get relative paths. For stdin, supply `--stdin-filename` so the result has a path.

Use `--json` for file scores, counts and example excerpts. The live-key rule P003 hides its own matches in text and JSON. Other examples may contain private data. Both formats work with `--changed-since` on files and write the report even if `--max-score` makes the command exit 1.

## In CI, before each commit, or as a command

As a GitHub Action, in a workflow of your own:

```yaml
on: pull_request
jobs:
  slop:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: Davmunrey/anti-slop-index@v0.11.0
        with:
          paths: docs/ README.md
          max-score: "8"
```

The report goes to the job summary. Leave out `max-score` to report without failing. Pin a release tag or a commit SHA, as here, so that a new rule cannot fail your build overnight.

Version 0.7.0 added JSON paths, rule exclusions and SARIF. To use these options in your workflow, put this step after checkout.

```yaml
      - id: review
        uses: Davmunrey/anti-slop-index@v0.11.0
        with:
          paths: '["docs/Release notes.md", "src/"]'
          ignore-rules: "W001,W019"
          sarif: "true"
```

The JSON array keeps spaces in filenames. The job summary lists rule IDs and line numbers without matched text. A later step can read the temporary report at `${{ steps.review.outputs.sarif-file }}`. The Action leaves any upload to that step. It sets `files-scored` and `worst-score` even with SARIF off.

As a [pre-commit](https://pre-commit.com) hook, in `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/Davmunrey/anti-slop-index
    rev: v0.11.0
    hooks:
      - id: slop-score
        files: ^docs/
        args: [--max-score, "8"]
```

As a command, installed with pip:

```bash
pip install git+https://github.com/Davmunrey/anti-slop-index@v0.11.0
slop-score draft.md
```

All three run the same scorer, with the same options as `scorer/slop_score.py`.

### Only the lines a pull request changes

`--changed-since REF` scores only the lines a branch adds or changes after it leaves REF, so a pull request is judged on what it adds and not on tells already in the file. Lines changed but not yet committed count, and so do files git does not track yet. Changes made on REF after the branch left it do not.

The changed lines are scored as if they were the whole text. Words on other lines do not count toward the size, so each rule's allowance shrinks with the change. A tell that spans lines, such as a run of bullets or an `except` block, counts when any of its lines changed. The area and the language are still guessed from the whole file.

In the Action, pass the pull request's base. The scorer needs the history to find where the branch began, so check out with `fetch-depth: 0`:

```yaml
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
          fetch-depth: 0
      - uses: Davmunrey/anti-slop-index@v0.11.0
        with:
          paths: docs/ README.md
          changed-since: ${{ github.event.pull_request.base.sha }}
          max-score: "8"
```

On a push, that expression is empty and whole files are scored. In a shallow clone, the scorer stops with exit code 2 and says to fetch the history. As a pre-commit hook, `args: [--changed-since, HEAD, --max-score, "8"]` scores only the lines being committed, so `pre-commit run --all-files` has nothing to score.

### A badge for your README

If your CI runs the scorer, this badge says so and links here. It claims only that the scorer runs on your text, not that the text is good or that a person wrote it.

[![Scored with Anti-Slop Index](https://img.shields.io/badge/anti--slop-scored-474C54?style=flat-square&labelColor=6B7078)](https://github.com/Davmunrey/anti-slop-index)

```markdown
[![Scored with Anti-Slop Index](https://img.shields.io/badge/anti--slop-scored-474C54?style=flat-square&labelColor=6B7078)](https://github.com/Davmunrey/anti-slop-index)
```

## What it checks

It has rules for nine areas: writing, code, interface markup, chart scripts, slides, chat replies, gaps that leave a shipped app exposed, such as a key in the browser bundle, and prompts written for an image model or a video model. A prompt file looks like any other text, so those two are never guessed: pass `--domain images` or `--domain video`. Writing has rules for English and 32 other languages, including `writing-ca` for Catalan, `writing-es` for Spanish and `writing-ja` for Japanese. The area is guessed from the file type, and the language from the text: from the script for Russian, Greek, Arabic, Chinese and the others not written in the Latin alphabet, and from common short words for the rest. Prose in a language with its own file gets those rules. Prose in any other language gets `writing-any`, which holds only the two checks that look the same in every language: emoji used as headings or list markers, and a bold label on every list item. A language gets rules about wording only when two sources written in it name the same tells. Code files get the code rules and the shipping rules together.

Chinese, Japanese and Thai have no spaces between words, so each character counts as one word, as word processors count Chinese and Japanese. Scores in these languages run lower than in English for the same number of tells. The rules are in [rules/](rules/), one file per area.

The score is weighted hits per 1,000 words for prose and per 100 lines for code, markup and chart scripts. It sees surface patterns only. A low score does not mean the work is good, and a page can avoid every rule and still say nothing. A high score means a reader will probably notice.

## Limits

- It is an editing aid for your own work. It says nothing about who wrote a text, and people write every one of these patterns. Do not use it to grade, hire or accuse.
- Rules for things that are fine in moderation, such as dashes and fashionable words, have an allowance and count only the excess. One maintainer measured a zero-findings gate on human documents and it rejected about a quarter of them.
- It cannot see an invented fact, a generic paragraph or a layout nobody chose. Those need a reader, and the skills cover them.

## How the rules are tested

Every rule carries its sources and at least two test cases each way, with one for every alternative in its pattern. CI rejects a rule without them.

We also ran every rule except the two in `writing-any` over work that people wrote before 2022: 1.3 million words of manuals and 449,000 lines of library code, the example gallery of matplotlib and 21 slide decks. The Spanish rules ran over 890,000 words of licences and help pages and 60 Wikipedia articles, and the rules for the 30 other languages over 635 Wikipedia articles. Each run found rules that matched things their titles do not describe, and the notes list each one and its fix:

- [Manuals and code](../evals/results/2026-12-08-human-text/README.md)
- [Charts and decks](../evals/results/2026-12-08-human-charts-decks/README.md)
- [Spanish help text](../evals/results/2026-12-08-human-text-es/README.md)
- [Spanish Wikipedia](../evals/results/2026-12-08-wikipedia-es/README.md)
- [30 more languages on Wikipedia](../evals/results/2026-12-09-wikipedia-languages/README.md)

The shipping rules have only been run over library code so far, which says little about them. `scripts/false_positives.py` repeats the check on any folder.

Report a [false positive](https://github.com/Davmunrey/anti-slop-index/issues/new?template=false-positive.yml) when a rule flags ordinary human work, or [propose a rule](https://github.com/Davmunrey/anti-slop-index/issues/new?template=propose-rule.yml).
