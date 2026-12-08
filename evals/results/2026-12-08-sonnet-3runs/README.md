# Eval run of 2026-12-08, three runs per prompt

Every prompt in [evals/prompts](../../prompts/) was answered six times by Claude Sonnet 5.5: three times with a neutral instruction, and three times with the same instruction plus the skill for that area. All 204 replies were scored with [scorer/slop_score.py](../../../scorer/slop_score.py). The replies are in the folders next to this file, named `<prompt>.<baseline or skill>.<run>.<type>`, and the table for each prompt is in [results.md](results.md).

This repeats the [run of 2026-12-07](../2026-12-07-sonnet/README.md), which had one run per prompt. The prompts, the skills and the way the replies were produced are the same. Four scorer rules have changed since, as described in [Four rules fixed after the run](#four-rules-fixed-after-the-run).

## Method

- 34 prompts in six areas, three runs per prompt and arm, so 204 replies.
- The replies came from subagents inside Claude Code. A subagent carries Claude Code's own system prompt. One subagent answered the prompts of one area and one arm for one run. The three runs are therefore separate sessions, and the prompts inside a run shared one. `evals/run_evals.py` runs each prompt in a clean process with tools switched off, and its numbers may differ.
- The agents could write files and nothing else. They did not render pages, run code or open the charts, so the checks the skills ask for at the end were not carried out.
- The skill was the only difference between the two arms.
- The replies were scored twice. Reading them showed four rules counting things they should not, so we fixed those rules and scored the same replies again. The tables give the second scoring. The [first scoring](https://github.com/Davmunrey/anti-slop-index/blob/d022193/evals/results/2026-12-08-sonnet-3runs/results.md) stays in the history of this folder.

## What the numbers show

| Area | Without the skill, runs 1 to 3 | With the skill, runs 1 to 3 | First run, without and with |
|---|---|---|---|
| Writing | 12.2, 13.4, 4.8 | 0.0, 0.0, 0.0 | 12.9 and 0.0 |
| Code | 1.7, 1.7, 1.7 | 0.0, 0.0, 0.0 | 0.0 and 0.0 |
| Interface design | 5.2, 7.5, 6.7 | 0.0, 0.1, 0.2 | 6.8 and 0.0 |
| Charts and diagrams | 6.4, 7.4, 7.2 | 0.1, 0.0, 0.1 | 6.0 and 0.1 |
| Slides | 2.4, 1.2, 1.2 | 0.0, 0.0, 0.0 | 3.3 and 0.7 |
| Agent reply style | 0.0, 1.3, 0.0 | 0.0, 0.0, 0.0 | 0.0 and 0.0 |

The first run is scored here with the fixed rules too, so the columns can be compared.

Averaged over the three runs, the score with the skill was lower for 21 of the 34 prompts and equal for 13. No prompt scored higher. In all 13 ties every reply scored zero, and one of those ties hides a real difference: see the code row in the next table.

Runs differ, and one run can mislead. Without the skill the writing score was 12.2 and 13.4 in two runs and 4.8 in the third. One prompt explains most of the gap: two of the three LinkedIn posts used emoji as list markers and scored 40, and the third used plain hyphens and scored 0.

In five areas the worst run with the skill scored below the best run without it. In reply style both arms sit at or near zero.

The scorer counts some of the same patterns the skills warn about. A lower score therefore shows that the model followed the skill. It does not show that a reader would prefer the result. A blind comparison by people would show that, and none has been run. Every reply with the skill in writing, code and slides now scores zero. That says as much about what the scorer can see as about the replies, because the two skill problems in the next table are still there.

## What we saw when we read the replies

| Area | Observation |
|---|---|
| Writing | Two prompts gave the model no facts. With the skill, all six replies to them left visible markers where a fact was missing. Without it, none did: all three product descriptions claimed 24 hours of cold, and all three LinkedIn posts called the feature one of the most requested. No script can see an invented fact, and the invented product descriptions score zero. The markers now appear under the score as notices that do not count: 49 in 10 replies with the skill, none without. |
| Code | Replies with the skill were less than half as long, 12 lines against 27. In the word-count prompt, two of the three shorter scripts have no error handling and stop with a traceback at the first unreadable file. They score zero, the same as the scripts that handle the error. |
| Interface design | We counted in the markup and did not open the pages in a browser. Of the 18 pages with the skill, 11 ship a dark theme, 11 honour reduced motion, 17 style keyboard focus, and 6 say that their figures are sample data. Of the 18 baseline pages, none has a dark theme or honours reduced motion, 1 styles keyboard focus, 9 use emoji as icons, and 7 name an indigo, violet or purple colour. |
| Charts | All 18 scripts with the skill say that the figures are sample data, and 3 of the 18 baseline scripts do. With the skill the scripts are twice as long, 72 lines against 34. A legend where direct labels would do appears in 9 baseline scripts and in 3 with the skill. |
| Slides | With the skill, 10 of the 12 decks name Georgia in their styles, 8 of them for the titles, and 8 use a rust or burnt-orange accent. No baseline deck does either. The skill asks for fonts and colours chosen on purpose, and the model answered with one new default. This is the escape look the first run found in a single deck. |
| Reply style | The scorer found one thing to count in 36 replies: a closing recap in one baseline answer. Replies with the skill were 45% shorter, 82 words against 149. |

## Four rules fixed after the run

We found three of these when we read the replies. We found the fourth when we then checked every hit in the replies without the skill, to see whether the scorer was unfair to that arm as well.

| Rule | What it counted by mistake | Hits removed, without and with the skill |
|---|---|---|
| C009, a handler that only logs | Four word-count scripts that print the error, record the failure, go on to the next file and exit with a failure status. That is what the prompt asks for. | 3 and 1 |
| W005, a leftover from a chat or a template | Markers the skill asked for, left where a fact was missing | 0 and 3 |
| S004, a slogan as a slide title | Two titles that state a recommendation and happen to contain ", not", such as "Treat speech, not volume, as the thing to reduce" | 0 and 2 |
| W004, chat pleasantries | An essay sentence that opens with "Of course," to concede a point | 1 and 0 |

Each rule kept its old should-match cases and gained should-not-match cases built from these hits. W005 now counts only leftovers from chats and templates. Markers in square brackets moved to a new rule, W022, which lists them under the score as notices and never counts them. A gap left for the writer needs filling before anyone publishes, and it is no sign of who wrote the text.

| Area | First scoring, without and with | After the fixes, without and with |
|---|---|---|
| Writing | 10.6 and 2.5 | 10.2 and 0.0 |
| Code | 3.0 and 0.6 | 1.7 and 0.0 |
| Slides | 1.6 and 0.3 | 1.6 and 0.0 |

The other three areas did not change. The fixes took six hits from replies with the skill and four from replies without it, so they widened the gap. One borderline hit stays: S002, a wall of bullets, counts a slide without the skill that has four bullets and three sub-bullets. Seven bullet lines on one slide is what the rule describes.

The fix to C009 has a cost that the totals hide. On the word-count prompt the careful scripts now score zero, and so do the two that crash. The scorer cannot see missing error handling, so it calls this prompt a tie.

The fixes close the issues for [C009](https://github.com/Davmunrey/anti-slop-index/issues/3), [W005](https://github.com/Davmunrey/anti-slop-index/issues/4) and [S004](https://github.com/Davmunrey/anti-slop-index/issues/5). The two skill problems have their own issues: [the look the slides skill settles on](https://github.com/Davmunrey/anti-slop-index/issues/6) and [the error handling the code skill drops](https://github.com/Davmunrey/anti-slop-index/issues/7).

A [rerun of the arm with the skill](../2026-12-08-skill-rerun/README.md) tested a change to each skill. The code change fixed the word-count scripts and was adopted. The slides change moved the default look without removing it and was not.

## Limits

One model, a small prompt set that we wrote ourselves, and replies produced in subagent sessions and not in clean processes. To repeat the run on your own account:

```bash
python3 evals/run_evals.py --runs 3
```
