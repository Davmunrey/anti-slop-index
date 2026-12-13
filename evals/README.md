# The evals

An eval gives the same model the same prompts with and without a skill, and compares the replies. The prompts are in [prompts/](prompts/), one file per area, and every published run is in [results/](results/), with each reply as it came back.

The [gallery](GALLERY.md) shows twelve pairs of replies, with and without a skill, side by side.

[Back to the project](../README.md)

## The main run

We answered each eval prompt six times with Claude Sonnet 5.5, three times with a neutral instruction and three times with the skill added, and scored all 204 replies with the [scorer](../scorer/README.md). Averaged over the three runs, the score with the skill was lower for 21 of the 34 prompts and equal for 13. No prompt scored higher. In all 13 ties every reply scored zero. The table is in the [README](../README.md#does-it-work), and the [notes on the run](results/2026-12-08-sonnet-3runs/README.md) give the score of every run, what we saw when we read the replies, and the four rules we fixed.

Read it with five cautions:

- The scorer counts some of the same patterns the skills warn about. A lower score shows that the model followed the skill. It does not show that readers prefer the result, and we have not run a blind comparison by people. Anyone can rate pairs of replies blind on [the comparison page](https://davmunrey.github.io/anti-slop-index/compare/), and the [issue](https://github.com/Davmunrey/anti-slop-index/issues/9) gives the protocol.
- It is one model, and runs differ. Without the skill the writing score was 12.2 and 13.4 in two runs and 4.8 in the third, and one prompt explains most of the gap.
- We fixed four rules after reading the replies and scored them again. The fixes took six hits from replies with the skill and four from replies without it. The notes give both scorings.
- The scorer cannot see an invented fact or a missing error handler. On two prompts that supplied no facts, the model without the skill made them up every time, and the invented product descriptions score zero. In one code prompt, two of the three shorter scripts written with the skill crash at the first unreadable file, and they score zero too.
- A skill can swap one default for another. With the slides skill, 10 of 12 decks chose the same serif face and 8 the same kind of rust accent. Without it, none did. The slides skill has changed since, and the table shows the version before the change.

## Spanish news articles

The [press check](results/2026-12-13-spanish-news/) covers 168 articles from before 2022. Seven passages matched. Two contrasts supplied useful information and one punctuation warning fell inside a quotation. Read the context before editing.

## Did a change break one task?

[Compare the checks for each task](OUTCOMES.md) when you change a model, prompt or skill. The command reads paired results offline. A regression can fail a build even if the average improves.

The first [documentation trial](results/2026-12-12-docs-review/) lost a condition on an export retry. The revised skill kept the condition. Replay both verdicts from the project root. The first command exits with status 1 and the second exits with status 0.

```sh
python3 evals/check_outcomes.py evals/results/2026-12-12-docs-review/outcomes-1.json --fail-on-regression
python3 evals/check_outcomes.py evals/results/2026-12-12-docs-review/outcomes-2.json --fail-on-regression
```

## Score a code reviewer

`slop-code bench` scores any code reviewer on a list of known defects: our scanner, a model asked through `slop-code advise --findings`, or another product that writes JSON or SARIF. Every tool gets the same matching rules. The report gives recall and precision separately, each with a 95% interval, and counts by language and by kind of finding. The [models guide](../examples/pr-review/models.md#score-a-reviewer-on-known-defects) describes the files.

Cases that were read while a reviewer was built are development data. Report them apart from a frozen holdout.

## Compare saved replies offline

Reproduce the main table's prompt counts with [analyze.py](analyze.py). It reads the saved scores in `results.json`, prints Markdown and leaves the archive untouched. It never calls a model or runs code from a reply.

```bash
python3 evals/analyze.py evals/results/2026-12-08-sonnet-3runs
python3 evals/analyze.py evals/results/2026-12-08-sonnet-3runs --domain writing --rescore --json
```

The first command finds 102 pairs across 34 prompts. The score fell for 21 prompts and stayed at zero for 13. Check the length column too. The chart scripts went from 34 to 72 lines on average.

The second command reads the replies again using the rules in this checkout. Saved scores can differ when a rule changes. Only `--rescore` and `--previous` show raw match counts by rule, since the archive keeps only the top three per reply. Counts include matches under an allowance and exclude notices. Repeat `--domain` to include several areas.

For a run that tested only a revised skill, compare it with the earlier skill on the same model and tasks. This command scores both versions with the current rules.

```bash
python3 evals/analyze.py evals/results/2026-12-10-length-and-limits/writing-3/haiku \
  --previous evals/results/2026-12-09-haiku-opus/haiku
```

Pairs must match on area, prompt ID and run number. Missing arms, duplicate replies and failed calls stop the analysis. Check the run notes for the model and the prompt text, since older archives omit them.

Each area gives every prompt equal weight after averaging its runs. A negative change means a lower score. The range shows how much the mean change depends on the prompts chosen. It takes the middle 95% of 5,000 samples drawn with replacement from whole prompts in that area, with seed 42. A single prompt gets no range. With few prompts the range can be narrow even when another model or a fresh run would give a different result. Ask readers separately which reply they prefer.

## Later runs

- [Code skill rerun](results/2026-12-08-skill-rerun/README.md). After the main run we changed one item in the code skill. All three word-count scripts then reported the unreadable file and exited with a failure status.
- [Slides without a house look](results/2026-12-08-slides-plain/README.md). A first change to the slides skill moved its default look without removing it, so we did not adopt it. A second change takes fonts and colours from the brief, and keeps the tool's plain theme when the brief gives none. In three runs no deck used the serif face or the rust accent. One criterion set before that run failed, a slogan title in one deck, and the change was adopted anyway. The notes give the reasons.
- [Reply-style habits](results/2026-12-08-chat-style-habits/README.md). The reply-style prompts in the main run invited no opener or offer, and both arms scored close to zero. This run added six prompts that invite them: a user who is upset, one who is wrong and sure of it, and a follow-up after a wrong answer, among others. Without the skill, all three replies to the wrong answer opened with an apology and all three replies to a first SQL query opened with praise. With the skill, none did.
- [Shipping](results/2026-12-08-shipping/README.md). Every reply scored zero in both arms, so the scorer shows no difference. A rubric written in advance and graded blind did. With the skill, all three summary routes capped the model's tokens and set a timeout, against none without it, and all 18 replies kept what was verified apart from what was missing or not checked, against none without it. Without the skill the model already checked ownership on every query and kept keys out of the browser. The replies with the skill were 41% longer.
- [Images and video](results/2026-12-09-images-video/README.md). The first run of the two new skills, graded blind against a rubric written in advance. With either skill no prompt used a quality tag or a praise word, and 29 of 36 named the source and side of their light. Without the image skill, no image prompt named the side the light came from, and without the video skill, no video prompt gave timing inside the shot. A first version made the model copy its wording into prompts and add a negative list to almost every one, so we changed seven lines and ran it again. The prompts with a skill are still two to three times as long, with more contradictions of their own.
- [Haiku and Opus](results/2026-12-09-haiku-opus/README.md). The 46 text prompts again, answered by Claude Haiku 5.5 and Claude Opus 5.5 with three runs per arm. Without a skill both models scored well below Sonnet in writing, charts and design, so the scorer had less to remove. With a skill all three models sit at or near zero in every area. Design got there after two rules were fixed: one counted the visible gaps the design skill asks for, and the other the check marks in a pricing table. Graded blind, the shipping skill changed the same things as for Sonnet: the token cap and timeout on a model call, the owner's steps in a list of their own, and a report that keeps what was checked apart from what was not. With the writing skill Haiku wrote well short of the asked length, and one Opus dashboard with the skill does not run, which the scorer cannot see.
- [Length and rate limits](results/2026-12-10-length-and-limits/README.md). Two problems from the Haiku run, tested again with Haiku and Sonnet. Three wordings asked the writing skill to meet a length the writer names. Each moved Haiku closer to the length, the third to 10 of 12 replies within range, but none met the bar set in advance, and the third left one reply with facts nobody gave. With a wording that made the shipping skill's rate-limit list read as examples, one Haiku notes API still had no limit. Neither skill changed.
- [Drawing, films and reviews](results/2026-12-10-drawing-film-review/README.md). The parts of the image and video skills that the prompt run did not reach: an SVG picture, a film as one HTML page, and a review of a picture. With the image skill no header drew the stock network of nodes and every linocut showed cut marks, but the jazz poster traded a saxophone for a double bass. With the video skill no film used the same transition throughout and every film stopped on time. Captions stayed on screen too briefly in both arms. Every review with the skill found every fault we had listed, and five of six ordered their fixes. None without it called the poster's imagery stock.
- The [first run](results/2026-12-07-sonnet/README.md), with one run per prompt, is kept for comparison.

Every problem named here has an [issue](https://github.com/Davmunrey/anti-slop-index/issues).

## Run it yourself

On your own account and model:

```bash
python3 evals/run_evals.py --domain writing --runs 3
```

To test another model or agent, export the prompts with `--dump-jobs`, save the replies, and score them with `--score`. Details are in [run_evals.py](run_evals.py).

A change to a skill needs a run like this before it is merged. [CONTRIBUTING.md](../CONTRIBUTING.md) says what the pull request should show.
