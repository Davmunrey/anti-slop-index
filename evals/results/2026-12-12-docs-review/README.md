# Do instructions help developers follow the docs?

In the first trial the skill missed one condition that the baseline kept. A reply told the reader to retry an export if it had stopped, without requiring the status panel to say **Ready** first. We changed rule 10 to name the state that permits a retry and when to stop.

In a fresh trial both arms passed all four original prompts. Two additional tasks distinguished them. All three baseline rollout notes gave an irreversible step before warning what it would do. All three baseline API examples left an unknown client interface implicit. The revised skill passed those checks in this sample.

| Trial | Tasks | Replies | Passed checks without the skill | Passed checks with the skill |
| --- | ---: | ---: | ---: | ---: |
| First draft | 4 | 24 | 48/48 | 47/48 |
| Revision, original tasks | 4 | 24 | 48/48 | 48/48 |
| Revision, two added tasks | 2 | 12 | 18/24 | 24/24 |
| Revision, all tasks | 6 | 36 | 66/72 | 72/72 |

## What got worse

The English writing score rose from 0.0 without the skill to 1.2 with it in the first trial and from 0.0 to 2.6 in the second. Lower is better on that measure. The scorer caught repeated bold labels, dashes and a title. In the revised trial the average answer grew from 84 to 90 whitespace-separated words. A useful next test would compare how often developers complete the procedure, including whether the formatting helps them find each branch.

## How we ran it

Each trial used six fresh Codex agent sessions with the same model, three per arm. Each session answered all tasks for its arm in one batch. The baseline received the same neutral instruction as the candidate. The candidate also received the skill body as writing guidance. The agents read the inputs from local files and saved Markdown replies. They did not execute the fictional commands. The session interface supplied no pinned model snapshot, decoding settings or token counts.

We wrote four checks for each prompt before collecting its replies. We shuffled the replies and gave a separate agent the prompts, rubric and anonymous replies, with no arm labels. It graded each check pass or fail. The first reviewer accepted one conditional retry instruction without requiring the word “once”. The second accepted an instruction to confirm a job's status before resubmitting. We kept both calls. The files include the English prose score as a separate diagnostic.

The first trial influenced the revision. The second trial tested two additional prompts, so compare the arms within a trial. The observations share one model family, three sessions per arm and a model grader. They do not measure developer success, task time, production reliability or savings.

## Inspect the evidence

| Trial | Checks | Instructions, answers and grades | Paired checks |
| --- | --- | --- | --- |
| First | [Rubric](rubric-1.md) | [24 replies](trial-1.json) | [Outcomes](outcomes-1.json) |
| Revised | [Rubric](rubric-2.md) | [36 replies](trial-2.json) | [Outcomes](outcomes-2.json) |

Each outcomes file pairs the two arms by task and repetition. The repetitions are independent samples. A pair does not share a random seed. Each check name follows the column order in the rubric. To audit a failure, look up its task and repetition in the trial file and read the complete reply alongside the reviewer's reason. The second trial records the exact body of the [documentation skill](../../../skills/anti-slop-docs/SKILL.md) as tested.
