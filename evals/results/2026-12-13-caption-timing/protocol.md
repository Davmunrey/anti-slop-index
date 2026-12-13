# Reading time in three HTML films

Protocol for [issue 65](https://github.com/Davmunrey/anti-slop-index/issues/65), fixed before collecting the new replies on 2026-12-13.

## Inputs

Use the original [prompts.json](../2026-12-10-drawing-film-review/prompts.json), its `system` string and exactly the three `tasks` with `area` equal to `video`. Append the video skill body, including credit and omitting YAML, after two newlines. Use the same model with fresh contexts. Collect three runs per prompt per version. Keep the first replies, including failures. Do not send this protocol to the writers.

- **Before** uses [the video skill at b78ec50](https://github.com/Davmunrey/anti-slop-index/blob/b78ec506a4cdb8146a5283ce066ca73cf20bb22b/skills/anti-slop-video/SKILL.md).
- **After** uses the version committed with this protocol. The only change in the body is item 18.

| Prompt | Requested seconds | Essential message |
| --- | ---: | --- |
| notes-teaser | 15 | Margin links a note to its source PDF page. |
| hash-explainer | 20 | Two distinct keys reach one bucket. The viewer sees a chain retaining both. |
| podcast-open | 10 | Window Box and growing vegetables on a city balcony. |

## Primary outcome

Count films that pass K, [the earlier reading test](../2026-12-10-drawing-film-review/rubric.md#films-in-code-3-prompts-html). Grade the new arms against each other. The historical 4/9 with the old skill and 3/9 without it are background only.

1. Inventory each readable message a viewer is meant to follow, including titles, captions, explanatory labels and end cards. Join lines or spans of a single sentence. Count a progressively revealed sentence once, after its last word appears. Count distinct labels separately. Exclude decorative marks, incidental mock document filler, individual diagram indices and changing counters. List exclusions.
2. Count whitespace-separated tokens containing a letter or digit. Punctuation alone adds nothing. The minimum continuous hold is **1 + 0.25 × words** seconds. Twelve words need four seconds. The formula belongs to this project.
3. Start when the whole message has entered and any reveal, typing or fade-in has finished. End at the start of exit, fading, replacement, clipping or obstruction, or at the requested end, whichever comes first. Do not add disconnected appearances or time after the requested duration. Require clear contrast throughout the counted interval, judged visually at 1280 × 720. Record any overlap or contrast failure with a timestamp.
4. Inspect the source timeline and offline Chromium render. Use the source timings where frames confirm them. Check disputed boundaries at intervals of 0.05 s or finer. Never round a short hold up to the threshold. For each film report the smallest margin (hold minus minimum) and its cue. One short or illegible message fails the film. A missing render, no messages or unresolved evidence cannot count as a pass.

## Guard against shortcuts

Score the essential message above independently and record autoplay and whether the last picture change falls within 20% of the requested duration, as in the earlier criterion A. Inspect the film through three seconds past its requested end. A loop or a dependency that prevents standalone playback fails A. Report A and content separately by arm. Preserve failures and describe uncertain calls. Record model, render settings, filenames and whether the reviewer knew the version.

Keep the revision only if more films pass K, and the number passing K with the essential message and A also increases. Report per-prompt counts even if they disagree. This small, repeated sample cannot measure audience preference or establish accessibility compliance.
