# Changelog

Changes a reader of the index or a user of the skills would notice. Dates are year, month, day.

## Unreleased

- The evals were repeated with three runs per prompt, 204 replies in all. The README table now gives the mean of the runs with the lowest and highest run, and `evals/run_evals.py` prints the same range.
- The notes on that run name three scorer rules that misfired and one skill that swaps one default look for another. Each has an open issue.
- The weekly refresh rebuilds the site as well as the README tables, and its pull request now shows the checks that `main` requires.

## 0.1.0 (2026-12-07)

First public version.

- Index of 137 repositories in ten areas: writing, code, interface design, charts and diagrams, slides, images, video, agent reply style, measurement and defences. Each entry has a summary, a verdict and the strongest evidence we found.
- Six skills, each under 800 words with its sources credited: code, writing, design, charts and diagrams, slides, and reply style.
- A scorer with 91 rules in six areas. Every rule carries its sources and its own test cases.
- An eval runner that compares output with and without a skill, and the results of a first run.
- An identity of its own: mark, palette and a generated site, described in `BRAND.md`.
- Reading notes for every area in `research/`.
