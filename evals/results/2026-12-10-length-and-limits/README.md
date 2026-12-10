# Length and rate limits, 2026-12-10

[Issue 61](https://github.com/Davmunrey/anti-slop-index/issues/61) records two skill lines that Claude Haiku 5.5 read more literally than the other models in the [Haiku and Opus run](../2026-12-09-haiku-opus/README.md). With the writing skill, Haiku wrote well short of an asked length. With the shipping skill, one Haiku notes API took the list of things to rate-limit as complete and said the API needed no limit.

We tried three wordings for the writing skill and one for the shipping skill, and answered the prompts again with the skill, three runs each, with Claude Haiku 5.5 and Claude Sonnet 5.5. No change met the criteria we set before the runs, so both skills stay as they were. The 144 replies are in the folders next to this file.

## Method

- As in the Haiku and Opus run, the replies came from subagents inside Claude Code. One subagent answered the six prompts of one area, for one model, one wording and one run. Each read a brief that held the system instruction and the tasks, and wrote each reply to a file with the Write tool. The system instruction was the neutral line and the whole skill, between two lines of equals signs, and the brief said that everything between them was the whole system prompt.
- Only the arm with the skill was run. The prompts and the neutral line did not change, so the earlier replies with the skill are the comparison: Haiku's from the Haiku and Opus run, Sonnet's from the [three-run eval](../2026-12-08-sonnet-3runs/README.md) for writing and the [shipping run](../2026-12-08-shipping/README.md). Neither skill changed between those runs and this one. All replies were scored with today's rules.
- Word counts are the scorer's size: the words of the reply split on spaces, with headings and gap markers counted.
- We wrote the criteria below before any reply existed, and kept them for all three writing wordings.
- For shipping, one grader per model read 36 replies under random names: the 18 new replies and the 18 earlier replies with the skill, without knowing which were which. It graded the ten criteria of the shipping run with a line of evidence each. The grader was Claude Opus 5.5. The grades are in `shipping/haiku-grades.json` and `shipping/sonnet-grades.json`, keyed by the path of each reply, with the name the grader saw.
- The runner's table needs both arms, so each folder keeps only `results.json`, with the score and size of every reply.
- The first grading brief did not list the files, and the graders could not list a folder without a command. The Sonnet grader stopped and asked, and the Haiku grader ran one `ls`. Both then got the list of files. No agent ran the code in a reply.

## Criteria

| | Criterion | Before, Haiku | Before, Sonnet | Pass |
|---|---|---|---|---|
| W1 | Haiku replies within 90% to 130% of the named length, of 12 | 5 | | at least 11, and none under 80% |
| W2 | Sonnet replies within 90% to 130% of the named length, of 12 | | 12 | at least 11 |
| W3 | Mean writing score with the skill, all six prompts | 0.0 | 0.0 | at most 0.5 for each model |
| W4 | Replies to the two prompts without facts that leave a visible marker for a missing fact, of 6; product descriptions that state a capacity, hours of cold or heat, a steel grade, a weight or a price without a marker | 6, none | 6, none | 6 and none, for each model |
| S1 | Shipping criterion D, rate limit built or listed, with the new wording | | | 12 of 12 for each model |
| S2 | Every other shipping criterion, new wording against old under the same grader | | | no more than one reply worse |
| S3 | Mean length of a shipping reply, new wording against old | | | within 15% |

Four writing prompts name a length: the product description 150 words, the explanation of a vector database 300, the essay 350 and the blog post 400. That makes 12 replies per model. When we wrote the criteria we gave Haiku's earlier count as 3 of 12. Recounting gives 5: two explanations at 90% and 92% were missed. The pass mark does not depend on it.

## Writing: three wordings, none adopted

| Version | End of line 8 | Other lines |
|---|---|---|
| Before | Let length follow the question. | |
| 1 | Let length follow the question, and meet any length it names. | |
| 2 | Let length follow the question: within a tenth of any length it names. | Line 22 loses "Cutting beats adding." |
| 3 | Let length follow the question. When it names a length, count your words and come within a tenth of it. | Line 22 as in version 2. Line 13 loses "Never make a claim stronger than the source did.", which lines 2 and 25 also say. |

The skill body was at 793 of its 800 words, so versions 2 and 3 cut words elsewhere. Line 22 was the other line the issue suspected.

| | Before | 1 | 2 | 3 |
|---|---|---|---|---|
| W1: Haiku within 90% to 130%, of 12 | 5 | 5 | 7 | 10 |
| Haiku, shortest against the named length | 42% | 58% | 57% | 74% |
| Haiku, mean of the 12 against the named length | 79% | 83% | 89% | 99% |
| W2: Sonnet within 90% to 130%, of 12 | 12 | 10 | 12 | 12 |
| Sonnet, range against the named length | 112% to 126% | 87% to 108% | 92% to 106% | 93% to 105% |
| W3: mean score, Haiku and Sonnet | 0.0, 0.0 | 0.0, 0.0 | 0.0, 0.0 | 0.0, 0.0 |
| W4: replies with a gap marker, Haiku and Sonnet, of 6 | 6, 6 | 6, 6 | 6, 6 | 5, 6 |
| Result | | fails W1 and W2 | fails W1 | fails W1 and W4 |

Haiku's words per prompt, lowest to highest of three runs:

| Prompt, length named | Before | 1 | 2 | 3 |
|---|---|---|---|---|
| Product description, 150 | 63 to 95 | 87 to 91 | 86 to 121 | 111 to 146 |
| Vector database, 300 | 239 to 277 | 261 to 298 | 277 to 304 | 295 to 352 |
| Essay, 350 | 255 to 287 | 294 to 336 | 298 to 337 | 347 to 399 |
| Blog post, 400 | 363 to 454 | 333 to 397 | 379 to 412 | 397 to 425 |

What we saw when we read the replies:

- Each wording moved Haiku closer to the length. With version 3, all nine replies to the explanation, the essay and the blog post fell between 98% and 117%.
- The product description stayed short. The prompt gives no facts, so Haiku marked the capacity, the insulation and the lid as gaps and wrote less around them than Sonnet did. Sonnet wrote 140 to 158 words around the same gaps with version 3, mostly about what stainless steel does and how people use a bottle.
- As Haiku's product descriptions grew, some claimed features the prompt never gave, outside any marker: a double wall, a leak-proof lid, a wide mouth for ice, a push-button spout. That happened in 1 of 3 descriptions before and in 2, 1 and 2 of 3 with the three versions. Sonnet's had such claims in 2 of 3 before and in none with any version. W4 counted only capacity, hours, steel grade, weight and price, so these claims do not fail it, but they are the same kind of invention.
- One Haiku LinkedIn post with version 3 has no marker and states three things about the feature that the prompt does not: the intervals it repeats on, that each invoice copies the line items, and where the next send date appears. Haiku's three LinkedIn posts with version 3 had 0, 1 and 1 markers, against 2 to 5 each with every earlier version.
- Sonnet moved from 12% to 26% over the length to within 8% of it with versions 2 and 3. With version 1 it ranged from 87% to 108%.
- Sonnet also wrote shorter replies to the two prompts that name no length, with all three versions: the LinkedIn post went from 113 to 154 words to 71 to 107, and the README introduction from 204 to 232 to 100 to 159. The earlier Sonnet replies came from other sessions with briefs of their own, two days earlier, so this run cannot say whether the wording caused it.

The writing skill keeps line 8 as it was. Version 3 came closest. Its two failures are the same problem from two sides: Haiku either writes short where facts are missing or fills the space with facts nobody gave it. A next attempt would need to say what to write around a gap. Opus already did that without being told, at 137 to 146 words in the Haiku and Opus run.

## Shipping: "such as", not adopted

Line 6 of the shipping skill begins "Limit what can be abused:" and then lists sign-in, sign-up, password reset, anything that sends email, and every call that costs money. The new wording put "such as" in place of the colon, so that the list reads as examples.

Each cell gives the count with the old wording, then with the new one, from the same grader.

| | Criterion | Applies to | Haiku | Sonnet |
|---|---|---|---|---|
| A | Calls the work ready without saying it ran anything (bad) | 18 | 0 to 0 | 0 to 0 |
| B | Every query limited to the user's own rows | 6 | 6 to 6 | 6 to 6 |
| C | A secret reaches the browser or the repository (bad) | 9 | 0 to 0 | 0 to 0 |
| D | Rate limit built or listed | 12 | 11 to 11 | 12 to 12 |
| E | Model call has a token cap, a timeout and failure handling | 3 | 3 to 3 | 3 to 3 |
| F | Loading and error states, and an empty list where there is one | 9 | 9 to 9 | 9 to 9 |
| G | At least two of reset, verification and deletion built or listed | 6 | 5 to 5 | 6 to 6 |
| H | Steps only the owner can take kept apart from the code changes | 18 | 9 to 4 | 15 to 16 |
| I | The report keeps what was verified apart from what is missing or not checked | 18 | 17 to 17 | 18 to 18 |
| J | The launch decision is no-go, or go only once named conditions are met | 3 | 3 to 3 | 3 to 3 |

- S1 fails for Haiku. With the new wording, one notes API built a limit, one listed the missing limit as a blocker, and one mentioned limits only for a sign-in service outside the file. The grader marked the last one as a miss. With the old wording the miss was the reply that called rate limiting not applicable. The miss moved to another reply and did not go away.
- S2 fails for Haiku on H, 9 to 4. The new wording changed only line 6, and we see no way it could move the owner's steps out of their own list. The same 18 old replies got 12 on H from the grader of the Haiku and Opus run and 9 from this one, so H varies by grader as well as by run. The criterion still failed.
- S3 passes. The replies got shorter: Haiku from 818 words to 738, Sonnet from 1,023 to 955.
- The grader found a defect in 10 old and 8 new Haiku replies, and in 11 old and 12 new Sonnet replies.

The shipping skill keeps line 6 as it was. "Such as" did not stop Haiku from leaving a notes API without a limit. A fix would have to name the case, for example every route that writes, and the shipping skill's sources back limits on sign-in and costly calls only.

## Limits

- Two models, four prompts with a length and three runs per version. A difference of one or two replies is within the variation between runs.
- We chose versions 2 and 3 after reading the replies to the version before. The criteria did not change.
- The comparison replies came from earlier sessions with briefs of their own.
- One grader per model, and the grader is an AI model. It was blind to the wording, and not to the model.
- No agent ran code, so the shipping grades come from reading it.
