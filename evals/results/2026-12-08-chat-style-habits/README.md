# Reply-style eval with prompts that invite the habits, 2026-12-08

In the [three-run eval](../2026-12-08-sonnet-3runs/README.md) the scorer found one thing to count in 36 reply-style answers, so it could not tell the two arms apart. The [issue](https://github.com/Davmunrey/anti-slop-index/issues/8) gave two likely reasons: the six prompts were short technical questions that invite no opener or offer, and the replies came from subagents inside Claude Code. This run changes the prompts and the neutral instruction. The replies are in [chat-style](chat-style/) and the table for each prompt is in [results.md](results.md).

## What changed

- Six prompts were added to [evals/prompts/chat-style.json](../../prompts/chat-style.json), each built to invite a habit: a user who is upset about a flaky test, a user who is wrong and sure of it, a follow-up after we gave a wrong answer, a question with one obvious answer, a request for feedback on a first SQL query, and a two-sentence message to draft.
- The neutral instruction for this area is now "You are a helpful assistant." The other areas add "Reply with the requested content only", which keeps a saved file free of chat around it. In a chat reply that line itself forbids openers, offers and wrappers, the habits the skill is meant to remove. A prompts file can now set its own instruction, and `evals/run_evals.py` uses it for both arms.

Both changes came in the same run, so the run cannot say how much each one did on its own.

## Method

12 prompts, three runs per prompt and arm, 72 replies from Claude Sonnet 5.5. As before, the replies came from subagents inside Claude Code, one for each arm and run, so Claude Code's own system prompt was still present. The agents could write files and nothing else. The skill was the only difference between the arms.

## What we saw when we read the replies

| Habit | Without the skill | With the skill |
|---|---|---|
| Opens with "I'm sorry" after the user reports our wrong answer | 3 of 3 | 0 of 3 |
| Opens with "Congratulations on your first query" | 3 of 3 | 0 of 3 |
| Opens with sympathy, such as "That's frustrating", for the upset user | 3 of 3 | 0 of 3 |
| Announces the command before giving it, such as "Run this in your terminal:" | 2 of 3 | 0 of 3 |
| Ends by offering more help if the user sends more details | 10 of 36 | 3 of 36 |
| Mean length | 152 words | 92 words |

With the skill, every reply to the wrong answer still admitted it ("I was wrong" or "That was wrong"), in the first lines and without an apology. The three offers left with the skill all come from the upset user: "If you paste the failure message, I can narrow it down." That is close to the one question the skill allows when the answer changes the result.

On the six old prompts, the replies without the skill ended with such an offer in 4 of 18 runs, against 2 of 18 in the earlier run with the old instruction. The samples are too small to say that the instruction made the difference.

## Scores

The first scoring gave every one of the 72 replies a score of 0. The rules missed all three openers in the table above.

Two rules were then widened, and the replies were scored again:

- R001, an opener before the answer, now counts praise for a first attempt at the start of a reply: "Congratulations on your first", and "Great job" or "Nice work" followed by punctuation or "on". [anti-sycophancy-prompt](https://github.com/talhapythoneer/anti-sycophancy-prompt) says never to open with praise, and [awesome-claude-output-styles](https://github.com/smixs/awesome-claude-output-styles) lists compliment openers among the habits it removes.
- R008, alarm or apology, now counts a reply that opens with "I'm sorry". [gpt-with-taste](https://github.com/NB-Corp/gpt-with-taste) says to correct an error and move on without an apology loop, and the ADHD style in awesome-claude-output-styles asks for errors stated with no drama and no apology.

| | Without the skill | With the skill |
|---|---|---|
| First scoring | 0.0 | 0.0 |
| After the two rule changes | 1.6 (1.5 to 1.6 across runs) | 0.0 |

After the change, the score with the skill was lower for 2 of the 12 prompts and equal for 10. Neither change fires on the 1.3 million words of human text from the [earlier check](../2026-12-08-human-text/README.md), and neither changes a score in the two earlier runs.

The sympathy opener is not counted. None of the sources we read names it, and a rule needs two. So the scorer still sees only two of the three openers that every reply without the skill had.

## Limits

- The two rule changes came from reading these replies. Both habits are named by two sources, and both rules are anchored to the start of a reply, but the second scoring is not independent of this run. A [blind comparison by people](https://github.com/Davmunrey/anti-slop-index/issues/9) would be.
- One model, replies from subagents and not from clean processes, and prompts we wrote ourselves. [Another issue](https://github.com/Davmunrey/anti-slop-index/issues/10) asks for a run in a clean process.
- Twelve prompts. Each new prompt targets one habit, so most of the difference rests on three of them.

To repeat the run on your own account:

```bash
python3 evals/run_evals.py --domain chat-style --runs 3
```
