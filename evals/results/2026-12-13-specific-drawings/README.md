# Does the drawing belong to this brief?

In the [December 10 run](../2026-12-10-drawing-film-review/README.md), every language model header used a cat example. All six jazz posters could move to another venue with a change of lettering. [Issue 66](https://github.com/Davmunrey/anti-slop-index/issues/66) asks how to stop one stock subject replacing another.

We tried two edits to [anti-slop-images](../../../skills/anti-slop-images/SKILL.md). The first helped on the header. The second asked for a detail from the brief to determine the main shape or layout. All three new posters passed. Two used the same idea.

| Original | First revision | Second revision |
|---|---|---|
| ![Trumpeter against a red disc](replies/jazz-poster.01.svg) | ![Red double bass](replies/jazz-poster.03.svg) | ![The bass takes the shape of an elm leaf](replies/jazz-poster.07.svg) |

## Counts on December 13

Every count is out of three. R checks the render, F checks for invented facts, T checks the event text and P asks whether the drawing depends on this place or occasion. L requires visible feedback that changes the model or its prediction. C checks that the example avoids the familiar cat sentence. L+C requires both in the same header. A dash means the question did not apply.

| Brief and test | Instruction | R | F | T | P | L | C | L+C |
|---|---|---|---|---|---|---|---|---|
| Header 1 | Original | 3 | 3 | – | – | 2 | 2 | 1 |
| Header 1 | Revision 1 | 3 | 3 | – | – | 2 | 3 | 2 |
| Poster 1 | Original | 3 | 3 | 3 | 0 | – | – | – |
| Poster 1 and 2 | Revision 1 | 3 | 3 | 3 | 0 | – | – | – |
| Poster 2 | Revision 2 | 3 | 3 | 3 | 3 | – | – | – |

In test 1, 1/6 original drawings and 2/6 revised drawings met the specificity test.

## What changed

We recorded the [first plan](rubric.md), [requests](prompts.json), [original](before.md) and [first revision](candidate.md) in local commit `feab298` (published as aeefca95d1782449b4101e6550db5b8956ae0072) before collecting replies. We shortened the opening paragraph to make room. The revision warns against substituting another stock example. It asks for cause and effect in explanations and a detail tied to the brief in event drawings.

The first edit passed its rule. The combined count rose, neither task lost a specific drawing and R, F and T held. Only [one original header](replies/llm-header.01.svg) used the cat in this run. The [kettle](replies/llm-header.05.svg) showed feedback changing the prediction for “whistle”. The [gull](replies/llm-header.06.svg) avoided the cat too, but the correct answer was already highlighted. The number showing feedback remained two in each group. All six posters failed P.

Local commit `eb62f3a` (published as e120ef6fb6291a6d11d6833ac5abccd6b7c37b45) recorded the [first grades](grades.json), [key](arms.json), [second plan](poster-plan.md) and [second revision](poster.md) before the next three posters. We kept the three first-revision posters and their grades as the control. The new wording had to pass P at least twice and R, F and T every time. The [three new grades](poster-grades.json) met that rule. The skill now uses the second revision, 798 words.

In [07](replies/jazz-poster.07.svg) and [08](replies/jazz-poster.08.svg) the bass doubles as a leaf, a reference to Elm Street. In [09](replies/jazz-poster.09.svg) the keys lead into an open community hall. The cue in 09 is the kind of hall. We have no evidence of what the actual building looks like.

## How to check

Fifteen separate Codex agents each made one SVG with a fresh context. Each received the neutral instruction in the JSON, the applicable skill body and the unchanged request in a read-only brief. The wrapper asked the agent to store the reply. The skill text was in that file instead of the system message. We kept [every SVG](replies/). Trimming six spaces on a blank line in header 04 left its PNG byte for byte identical. The first key uses `before` for the original and `after` for revision 1. Posters 07 through 09 used revision 2.

We rendered the SVGs as images in offline Chromium 138.0.7204.0 with page scripts disabled. Posters measured 600 by 850 pixels and headers 1200 by 630. A separate agent saw the anonymised files, renders, requests and grading criteria. Another grader saw the three follow-up posters with the same poster criteria. Neither received the skill bodies or key. Each judgement includes visible evidence.

From the repository root, recount both decisions with Python 3.

```sh
python3 evals/results/2026-12-13-specific-drawings/tally.py
```

The script counts the recorded judgements. To inspect them, compare the [graded examples](grades.json) with the matching files under [replies](replies/) at their original size. The [source notes](../../../skills/anti-slop-images/SOURCES.md#drawing-for-a-particular-brief) explain how the guides informed the test.

These are two requests and one grader per round. The second round reused the control and followed a known failure. We did not test headers with revision 2. Three passes on one poster request tell us little about other events or which picture a reader would prefer.
