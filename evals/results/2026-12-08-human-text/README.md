# Scorer rules on human text, 2026-12-08

Every rule already passed its own examples. That shows a rule matches the cases its author thought of. It does not show what the rule does to ordinary writing, and 61 of the 92 rules had never fired on a reply in the evals. So we ran every rule over text that people wrote, with [scripts/false_positives.py](../../../scripts/false_positives.py), and read the hits.

## The text

| Area | Text | Size |
|---|---|---|
| Writing and reply style | PostgreSQL 16 manual (HTML), GNU gettext 1.0 manual, npm documentation and the READMEs of its dependencies, Python 3.9 language reference | 1,628 files, 1.34 million words |
| Code | Python 3.9 standard library without its tests, and the JavaScript in npm | 1,806 files, 449,000 lines; 21 minified files skipped |
| Interface markup | HTML and CSS from the same manuals and from the pages bundled with Xcode | 1,508 files, 268,000 lines |

These are the copies installed on one Mac. Most of the text was written before 2022. Some npm READMEs and changelogs are newer. The reply-style rules ran on the documentation, because we had no set of answers written by people.

Charts and slides had no human-written files on the machine, so their 22 rules were not run. Their own examples are the only test they have had, and an [issue](https://github.com/Davmunrey/anti-slop-index/issues/18) asks for a set of human-written charts and decks.

## Sixteen rules matched the wrong thing

We read up to eight hits for each rule that fired, and a sample of the hits each fix removed. Sixteen rules matched text that their titles do not describe.

| Rule | What it matched by mistake | Hits before and after |
|---|---|---|
| W004 Assistant residue | "Here is an example:" leading into an example in a manual | 86 and 0 |
| R003 Wrapper around a deliverable | The same lines, read as a chat reply | 86 and 0 |
| R001 Opener | "Of course," conceding a point in the middle of a text | 19 and 0 |
| W001 Not X, but Y | "If it is not set, it is created", and a clause that ran on into the next sentence | 15 and 13 |
| W014 Title case heading | Headings in capitals, such as SQL commands | 166 and 121 |
| W019 AI vocabulary | "underscore", the character | 130 and 36 |
| W022 Gap left to fill, a notice | Command synopses such as `[ option ... ]`, regex classes and JSON arrays | 512 and 117 |
| R007 Empty hedge | "It depends entirely on" followed by what it depends on | 27 and 26 |
| C003 Comment about the change | The second line of a comment that starts with "updated" or "previously", and "Phase 2" naming a step of an algorithm | 22 and 4 |
| C006 Stub language | "your token" in a message shown to the user | 4 and 3 |
| C011 Catch-everything handler | The word "except:" inside a comment | 395 and 379 |
| C012 Handler that only re-raises | A bare re-raise that lets one error past a broader handler below it | 57 and 0 |
| C014 Type-checker escape hatch | "default : any" in a docstring and "as any other" in a comment | 60 and 49 |
| C016 Nested ternary | Two ternaries side by side, groups in a regex string, Windows paths | 67 and 9 |
| D008 Stock interface copy | "unlock the buffers", "transform the tree", "trusted by the system" | 30 and 22 |
| D010 Invented proof | `99.9%` in the CSS that hides text from the screen | 44 and 0 |

Each fix gained should-not-match cases that restate the human text in our own words. The 13 hits left on W001 are `not only X but also Y`, which the rule counts on purpose. The 9 left on C016 are real nested ternaries.

None of the fixes changed a score in the evals. We scored the 204 replies of the [three-run eval](../2026-12-08-sonnet-3runs/README.md) again, and its results did not change.

## Whole files

Files of at least 200 words or 20 lines, each scored as a whole. A score of 6 is the limit our own documents must stay under.

| Area | Files | Scoring zero, before and after | Above 6, before and after |
|---|---|---|---|
| Writing | 1,092 | 71% and 77% | 5.3% and 4.0% |
| Reply style | 1,092 | 93% and 98% | 0.8% and 0.1% |
| Code | 1,516 | 65% and 67% | 1.4% and 1.3% |
| Interface markup | 1,270 | 97% and 98% | 0.1% and 0.1% |

## What still fires

These rules match the pattern they describe, and people write that pattern too. We kept them as they are.

- W021, dash density, puts 34 of the 44 writing files above 6. Most are PostgreSQL index pages that list `COMMAND — purpose` on every line, so the rule counts a separator as if it were a dash inside a sentence. One pattern cannot tell the two apart. This has its own [issue](https://github.com/Davmunrey/anti-slop-index/issues/17).
- W013 counts the bold parameter names that API references put at the start of each list item.
- C001, C004, C008 and C010 find comments that start with "Get the", banner comments, empty handlers and `except ImportError: pass` in the standard library. People wrote all of them, and each rule's allowance forgives a few per file.
- D009, D011 and D013 find "John Doe" in examples, a pulse on loading placeholders, and a left border on quotes and highlighted code lines.

## Every alternative now has an example

Before this check, 114 alternatives inside regex rules had no should-match example that reached them, so nothing had shown that they match at all. Each now has one. Writing them turned up one narrow branch: `the future of X is here` does not match when X has a hyphen. The words in phrase lists are compiled in one way, so they are not tested one by one.

Every rule now has at least two should-match and two should-not-match examples, and at least two sources. W018 had one source. It now names [unslop](https://github.com/theclaymethod/unslop), whose scanner has a pattern for "whether you're X or Y", and [no_ai_slop_writing_rules](https://github.com/realrossmanngroup/no_ai_slop_writing_rules), which lists the phrase. The validator now enforces all three, so a new rule cannot arrive with an untested alternative.

## Limits

One machine's copies, mostly technical manuals and library code. There were no essays, marketing pages or fiction, so rules aimed at sales copy, such as D008 and W007, met almost none of the text they target. Charts and slides were not run at all. To repeat the check on text you know a person wrote:

```bash
python3 scripts/false_positives.py path/to/manual --domain writing --suffix .html --suffix .md
python3 scripts/false_positives.py path/to/src --domain code --exclude "*/test/*"
```
