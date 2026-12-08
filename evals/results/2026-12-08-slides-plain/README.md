# Second attempt at the slides look, 2026-12-08

With the slides skill, most decks moved to one new look: Georgia titles and a rust accent ([issue 6](https://github.com/Davmunrey/anti-slop-index/issues/6)). A [first attempt](../2026-12-08-skill-rerun/README.md) asked for a look tied to the deck, and the model moved to Helvetica Neue and kept the rust. This is the second attempt. The 12 decks are in [slides](slides/).

## What changed

All 12 decks without the skill keep Marp's plain theme and name no font or colour. The new look appeared only once item 14 asked for something "other than the tool's defaults". None of the four prompts names a brand, so the model had nothing to take a look from and invented one, the same one each time.

Item 14 now says to take fonts and colours from what the brief gives: a brand, a style guide or a template. With none, keep the tool's plain theme and change only what the content needs. It keeps the limit of two families and one accent, and it no longer names the defaults to avoid. The last item under "Do not over-correct" changed to match. The body went from 707 to 696 words.

## Method

The same as before: Claude Sonnet 5.5 subagents, one per run, that could write files and nothing else, three runs of the four slide prompts with the skill. The criteria were [posted on the issue](https://github.com/Davmunrey/anti-slop-index/issues/6#issuecomment-7525511018) before the run. Fonts and colours were read from the markup, with the same test for a rust accent: a hue between 8 and 40 degrees, a saturation of at least 0.5 and a lightness between 0.25 and 0.6.

| Criterion | First run | First attempt | This attempt | Needed | Result |
|---|---|---|---|---|---|
| Decks with a rust or burnt-orange accent | 8 of 12 | 7 of 12 | 0 of 12 | at most 2 | Pass |
| Decks whose titles use the most common named font | 8 of 12, Georgia | 7 of 12, Helvetica Neue | 0 of 12 | at most 4 | Pass |
| Mean slides score with the skill | 0.0 | 0.0 | 0.25 | not higher | Fail |
| Skill body | 707 words | not counted | 696 words | under 800 | Pass |

## What the decks look like

All 12 keep Marp's plain theme and name no font. Eight set `theme: default` and four leave the theme out, which gives the same result. Two decks colour one bar of a chart red and the others grey, to mark the figure the slide is about. No deck adds a background, a gradient or a colour for decoration. The only style rule, in one deck, enlarges the single number on one slide. By the markup, the decks with the skill now look like the decks without it.

## The failed criterion

One deck, the bike-repair pitch in run 1, titles a slide "A broken bike costs you days, not just a repair". Rule S004 counts that as a slogan title, which item 5 of the skill also rules out. It is the only hit in the 12 decks, and it raises the mean from 0.0 to 0.25.

Item 14 says nothing about titles, and the 24 earlier decks written with the skill had no hit at all. The hit may be chance, and three runs cannot tell. The criterion was written before the run, though, and by that rule this attempt fails. Whether "not higher" was too strict for a mean over 12 decks is a question for the maintainer to settle in the open, on the pull request, and not something to decide after reading the result.

## Decision

The maintainer adopted the change on [pull request 25](https://github.com/Davmunrey/anti-slop-index/pull/25), knowing that one criterion failed. The reasons: the change met the two criteria about the look it was made for, by a wide margin, and a "not higher" test on a mean of 12 decks fails on a single hit. Later criteria on a mean score will allow for one hit, and say so before the run.

## Limits

- One model, 12 decks, four prompts, and only the arm with the skill. The decks without the skill come from the [three-run eval](../2026-12-08-sonnet-3runs/README.md).
- No prompt names a brand, so this run does not test the half of item 14 that takes a look from the brief.
- The counts come from the markup. Nobody looked at the rendered decks.
