# How long do the captions stay readable?

On 13 December 2026, we tested [rule 18](../../../skills/anti-slop-video/SKILL.md) on the three HTML film prompts from the [earlier study](../2026-12-10-drawing-film-review/README.md). [Issue 65](https://github.com/Davmunrey/anti-slop-index/issues/65) asked for a way to turn “long enough to read” into a check the author can apply.

**Keep the timing instruction.** Four of nine films passed the reading test with the old wording. All nine passed with the revision. One revised film looped. Counting only films that also showed the essential message and stopped on time, the result went from four to eight of nine. Both counts rose, as required by the [protocol](protocol.md).

| Prompt | Films per version | K before | K after | K, message and A before | K, message and A after |
| --- | ---: | ---: | ---: | ---: | ---: |
| Margin launch | 3 | 1 | 3 | 1 | 3 |
| Hash table explainer | 3 | 0 | 3 | 0 | 2 |
| Window Box opening | 3 | 3 | 3 | 3 | 3 |
| Total | 9 | 4 | 9 | 4 | 8 |

| Check | Before | After |
| --- | ---: | ---: |
| Starts on its own | 9/9 | 9/9 |
| Essential message | 9/9 | 9/9 |
| A, plays to an end within 20% of the requested duration | 9/9 | 8/9 |

## Correction after decoding

**We changed one grade after learning the assignments.** The [frozen blind grades](grades.json) gave 3/9 before and 9/9 after on K, and 3/9 before and 8/9 after on the combined check. The [correction](correction.json) raises both earlier counts by one. The decision stays the same.

The first capture of podcast-open.06 finished 16 seconds before the author finished saving the HTML. A leaf obscured a letter in that capture. Replaying all 18 archived replies revealed the discrepancy. In the archived film the line fits between the plants from 5.97 seconds through 10 seconds. A second reviewer checked the source and render. We also saw different text positions in podcast-open.04, with no change to reading time or contrast. The replies, assignments and protocol are unchanged. The tables here use the corrected grade.

## What changed

Both versions included the whole video skill. The earlier wording asked for legible text with enough time to read it. We changed only item 18. It now asks the author to count from the last word becoming fully visible until the exit starts. The minimum in seconds is 1 + 0.25 × words. Twelve words take four seconds. The [source notes](../../../skills/anti-slop-video/SOURCES.md#reading-time-for-rule-18) distinguish this project's formula from the two published guides on reading speed and caption placement.

The biggest difference was in the explainers. In hash-explainer.03 the last explanation took 12 words. It finished entering at 17.87 seconds in a 20-second film. That left 2.13 seconds. In hash-explainer.01 the last explanation took 10 words and had 3.85 seconds, 0.35 more than required.

## How we collected and graded the films

The [original prompts](../2026-12-10-drawing-film-review/prompts.json) went to Codex agents in this session. We used 18 fresh contexts and saved the first replies without corrections. The exact model build was unavailable. Each prompt had three runs per version. The baseline was b78ec50. The protocol and candidate were fixed in [the protocol commit](https://github.com/Davmunrey/anti-slop-index/commit/8793ed1cfc4e1474858236d25d0ec353833d8aa7) before collection. A separate Codex reviewer knew the proposed change but saw numbered replies without version labels. The reviewer read each source, checked its rendered frames and recorded the intervals and grades in [the blind grading commit](https://github.com/Davmunrey/anti-slop-index/commit/20af5a095ffb0b4901325b5c3f123a5550eda3d7) before opening the [assignment key](groups.json).

We used headless Chromium 138.0.7204.0 with Playwright Core 1.62.1, offline at 1280 × 720. The earlier study's [clock](../2026-12-10-drawing-film-review/tools/clock.js) advances animation callbacks every 16 ms. We sampled text and opacity every 50 ms and checked timing against the source. We took pictures at 0.3 seconds and every half second through three seconds after the requested end. A blank capture of podcast-open.01 during collection prompted a fresh render of the completed file. The reply stayed unchanged.

For A we used the last changed picture sample, including controls. A loop fails. For K we stopped counting at the requested end. A single short or obstructed cue fails K. We grouped lines of the same caption and kept separate diagram labels apart. We excluded player controls, counters, diagram indices, decoration, hidden transcripts and filler on mock pages. We counted notes and highlighted quotations when the film asked the viewer to follow them. Letter spacing does not split a word. We counted each space-separated token containing a letter or digit.

## Reading the measurements

The [blind measurements](grades.json) and [one corrected row](correction.json) include the archive hashes, cue lists, last picture changes and individual decisions. Each cue row gives a start and end in milliseconds followed by the messages sharing that interval. Zero length means the complete message had no unobstructed hold. The table gives each film's smallest margin in seconds. Negative margins fail K. All films passed A except the marked loop.

| Film | Version | Last change (s) | Margin (s) | Tightest cue |
| --- | --- | ---: | ---: | --- |
| [notes-teaser.01](replies/notes-teaser.01.html.txt) | before | 15.5 | -3.25 | Every note links back to the exact PDF page. |
| [notes-teaser.02](replies/notes-teaser.02.html.txt) | before | 12 | -0.28 | Every note links to the PDF page it came from. |
| [notes-teaser.03](replies/notes-teaser.03.html.txt) | before | 12 | +0.33 | Every note links back to its PDF page. |
| [notes-teaser.04](replies/notes-teaser.04.html.txt) | after | 15 | +0.88 | Linked notes for PDFs. |
| [notes-teaser.05](replies/notes-teaser.05.html.txt) | after | 12.5 | +0.20 | Every note keeps its page. |
| [notes-teaser.06](replies/notes-teaser.06.html.txt) | after | 12 | +0.83 | Which page was it on? |
| [hash-explainer.01](replies/hash-explainer.01.html.txt) | after | 20 | +0.35 | The hash finds the bucket. The key identifies the entry. |
| [hash-explainer.02](replies/hash-explainer.02.html.txt) | after | 20 | +0.20 | 12 ≠ 7 |
| [hash-explainer.03](replies/hash-explainer.03.html.txt) | before | 20.5 | -1.87 | Both entries share a bucket. The matching key gives us the value. |
| [hash-explainer.04](replies/hash-explainer.04.html.txt) | before | 20 | -1.61 | Hash the key again, then start at the first entry in bucket 2. |
| [hash-explainer.05](replies/hash-explainer.05.html.txt) | after | 23 (loop) | +0.50 | “lime” and “plum” both hash to bucket 1. |
| [hash-explainer.06](replies/hash-explainer.06.html.txt) | before | 20 | -1.60 | Divide each key by 4. The remainder tells us which bucket to use. |
| [podcast-open.01](replies/podcast-open.01.html.txt) | before | 10 | +2.86 | A podcast about growing vegetables on city balconies |
| [podcast-open.02](replies/podcast-open.02.html.txt) | after | 10 | +2.84 | GROWING VEGETABLES ON CITY BALCONIES |
| [podcast-open.03](replies/podcast-open.03.html.txt) | after | 10 | +1.27 | Growing vegetables on city balconies |
| [podcast-open.04](replies/podcast-open.04.html.txt) | before | 10 | +1.19 | Growing vegetables on city balconies |
| [podcast-open.05](replies/podcast-open.05.html.txt) | after | 10 | +2.10 | Growing vegetables on city balconies |
| [podcast-open.06](replies/podcast-open.06.html.txt) | before | 10 | +1.03 | A PODCAST ABOUT GROWING VEGETABLES ON CITY BALCONIES |

## Calls worth checking

- **notes-teaser.01** shows the first clause from 3.93 to 5.85 seconds and its completion from 7.41 to 11.25. They never share a frame. Even scored separately, the first four words get only 1.92 seconds. Its end card also falls short. The replay control accounts for the late picture change.
- **podcast-open.06** has an eight-word subtitle. The fully revealed line needs three seconds and gets 4.03. At 6, 8 and 10 seconds both ends of the line are clear.
- **hash-explainer.05** retains both keys and times the text well. The picture wraps to the opening at 20 seconds and keeps moving through the last sample at 23.
- **notes-teaser.02, .03 and .06** land on the 12-second lower boundary for A. A half-second sample cannot locate the exact stop. If all three were counted as early, the combined count would be 3/9 before and 7/9 after.

One reviewer made the visual calls. Prompts repeat and the authors could leave clues about timing in the source. The half-second picture test can count a moving control after the action stops. These results cover this small sample at one size. We did not measure audio, reader comprehension, audience preference or compliance with accessibility standards. The earlier study's 4/9 with the old skill came from a different batch.

## Recheck the archive

Run the following from this directory. The first two commands need Node only. The checker uses the correction by default. Pass `--blind` for the initial grades. It checks the hashes of all 18 inert text files, recomputes margins, A and K, and prints the counts. It does not execute the replies.

```sh
node check.cjs
node check.cjs --blind
```

To inspect playback, review the archived code first. Use a disposable environment with Chromium and the repository's browser test dependency, playwright-core, available to Node. The recorder executes the archived HTML, blocks external requests and writes PNG frames, a JPEG contact sheet and a JSON trace for each film. Set CHROMIUM to the browser executable.

```sh
frames=$(mktemp -d)
node render.cjs "$frames" replies/*.html.txt
node check.cjs "$frames"
node cues.cjs "$frames"/hash-explainer.03.json
```

The optional trace check requires the SHA-256 of the bytes served to Chromium to match the archived reply. It compares last picture changes and checks for page errors. The cue tool reports text fragments at peak opacity. It can miss clipping, moving letters or a foreground object. Check the source and frames before using those fragments to judge reading time.
