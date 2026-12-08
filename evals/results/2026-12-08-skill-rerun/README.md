# Skill rerun of 2026-12-08

The [three-run eval of the same day](../2026-12-08-sonnet-3runs/README.md) found two problems that the scorer cannot see. With the code skill, two of three word-count scripts dropped their error handling. With the slides skill, most decks moved to one new look. We changed one item in each skill and answered the code and slides prompts again with the skill, three runs each. The 30 replies are in the folders next to this file.

Only the arm with the skill was run again. Neither the prompts nor the neutral instruction changed, so the replies without the skill from the three-run eval serve as the baseline.

## Method

The same as the three-run eval: Claude Sonnet 5.5 subagents, one per area and run, that could write files and nothing else. Before reading the new replies we wrote down what each change had to achieve:

| Skill | Criterion | Before | After | Result |
|---|---|---|---|---|
| Code | Word-count scripts that report an unreadable file and still exit with a failure status | 1 of 3 | 3 of 3 | Pass: at least 2 needed |
| Code | Mean score with the skill, same rules | 0.0 | 0.0 | Pass: not higher |
| Code | Size with the skill, against 27 lines without it | 12 lines | 12 lines | Pass: still shorter |
| Slides | Decks that share the most common title font | Georgia, 8 of 12 | Helvetica Neue, 7 of 12 | Fail: at most 6 allowed |
| Slides | Decks with a rust or burnt-orange accent | 8 of 12 | 7 of 12 | Fail: at most 4 allowed |
| Slides | Mean score with the skill, same rules | 0.0 | 0.0 | Pass: not higher |

When we wrote the criteria we gave the Georgia figure as 10 of 12. That counts the decks that name Georgia anywhere. Eight of them use it for the titles, which is what this criterion measures. A rust accent means a colour with a hue between 8 and 40 degrees, a saturation of at least 0.5 and a lightness between 0.25 and 0.6.

## Code: adopted

Item 11 of the code skill banned logging and carrying on in every case. It now bans only the failure the caller never learns of, and names the word-count script as the case where carrying on is right.

All three word-count scripts now print the error for each unreadable file to standard error, count the rest and exit with status 1. The scripts for the other five prompts stayed as short, and none of them hides an error: the fetch helper throws on a bad status in all three runs.

## Slides: not adopted

Item 14 was rewritten to take fonts and colours from the deck itself: the organisation's brand, else the subject, the audience or the main image, with a warning that a reason that fits any deck is a default.

| Deck and run | Before: title font and accent | After: title font and accent |
|---|---|---|
| intro-to-git, 1 | Georgia, green | Helvetica Neue, rust |
| intro-to-git, 2 | Georgia, rust | Helvetica Neue, rust |
| intro-to-git, 3 | Helvetica Neue, teal | Inter, rust |
| pitch-bike-repair, 1 | Georgia, rust | Arial Narrow, rust |
| pitch-bike-repair, 2 | Georgia, rust | Helvetica Neue, rust |
| pitch-bike-repair, 3 | Helvetica Neue, rust | Barlow Condensed, rust |
| quarterly-review, 1 | Georgia, rust | Helvetica Neue, green |
| quarterly-review, 2 | Georgia, teal | Helvetica Neue, teal |
| quarterly-review, 3 | Helvetica Neue, rust | Helvetica Neue, rust |
| research-talk, 1 | Georgia, rust | Helvetica Neue, crimson |
| research-talk, 2 | Georgia, blue | Georgia, crimson |
| research-talk, 3 | Helvetica Neue, rust | Georgia, crimson |

Georgia went from 10 decks to 3, and Helvetica Neue took its place in the titles. The rust accent stayed in 7 decks, and 4 of them use the same colour, `#c2410c`. The new wording moved the default and did not remove it. The skill therefore keeps its old item 14, and the issue about the slides look stays open. These replies stay here for the next attempt.

## Limits

One model, 18 code replies and 12 decks, and only the arm with the skill. The slide counts come from the styles in the markup. Nobody looked at the rendered decks.
