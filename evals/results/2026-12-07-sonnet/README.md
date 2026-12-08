# Eval run of 2026-12-07

Every prompt in [evals/prompts](../../prompts/) was answered twice by Claude Sonnet 5.5: once with a neutral instruction, and once with the same instruction plus the skill for that area. Both replies were scored with [scorer/slop_score.py](../../../scorer/slop_score.py). The replies are in the folders next to this file, named `<prompt>.<baseline or skill>.1.<type>`, and the table for each prompt is in [results.md](results.md).

Four scorer rules were fixed on 2026-12-08, after the [run with three runs per prompt](../2026-12-08-sonnet-3runs/README.md#four-rules-fixed-after-the-run). With the fixed rules, writing with the skill scores 0.0 here instead of 5.0, and code without the skill 0.0 instead of 1.3. The other areas do not change. The tables below keep the scores of 2026-12-07.

## Method

- 34 prompts in six areas, one run per prompt and arm, so 68 replies.
- The replies came from subagents inside Claude Code. A subagent carries Claude Code's own system prompt, and the prompts of one area and arm shared one session. `evals/run_evals.py` runs each prompt in a clean process with tools switched off, and its numbers may differ.
- The agents could write files and nothing else. They did not render pages, run code or open the charts, so the checks the skills ask for at the end were not carried out.
- The skill was the only difference between the two arms.

## What the numbers show

With the skill the score was lower in 19 of the 34 pairs, equal in 14 and higher in 1. In all 14 ties both replies scored zero.

The scorer counts some of the same patterns the skills warn about. A lower score therefore shows that the model followed the skill. It does not show that a reader would prefer the result. A blind comparison by people would show that, and none has been run.

## What we saw when we read the replies

| Area | Observation |
|---|---|
| Writing | Two prompts gave the model no facts to work from. With the skill it left visible markers where a fact was missing, and the scorer counts a marker as a leftover, so one of those replies scored worse. Without the skill the model invented a 24-hour insulation claim and "one of our most requested features". No script can see that. |
| Code | Replies with the skill were about 60% shorter. Shorter was not always better: the word-count script lost its per-file error message and now stops at the first unreadable file. |
| Interface design | We viewed two pairs in a browser. The two baseline pages use an indigo accent, a pill above a centred headline and emoji as product icons. The two pages with the skill each have a direction drawn from the subject, and both say on the page that their figures are sample data. Across all six, five pages with the skill ship a dark theme for readers who ask for one and three honour reduced motion. No baseline page does either. |
| Charts | The baseline scripts kept library defaults. With the skill the scripts are about twice as long: they set a theme, label marks directly, and say on the chart that the figures are sample data. |
| Slides | One deck with the skill uses a serif title face and a burnt-orange accent, close to one of the two escape looks the design skill names. A rule set moves a default more easily than it removes one. |
| Reply style | The scorer found nothing to count in either arm: this model, in this harness, already answers without openers or closing offers. Replies with the skill were 43% shorter and kept their warnings in the two pairs we read. |

## One rule changed after the run

Reading the replies showed that rule W012 missed a line that begins with an emoji and has no list marker, which is how the baseline LinkedIn post was written. We widened the rule and scored both arms again with the final rules. Before that change the writing means were 6.2 without the skill and 5.0 with it.

## Limits

One model, one run per prompt, and a small prompt set that we wrote ourselves. Treat the table as a first reading. To repeat it on your own account:

```bash
python3 evals/run_evals.py --runs 3
```
