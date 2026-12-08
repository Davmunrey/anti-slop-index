# Sources for anti-slop-chat-style

The skill is written in our own words. These are the projects whose ideas it draws on, read on 2026-12-07. Second sources for lines that had one were read on 2026-12-08 and are listed in [research/second-sources.md](../../research/second-sources.md). The full notes are in [research/other-media.md](../../research/other-media.md) (section F) and [research/extras.md](../../research/extras.md) (section 4).

| Rules | Idea | Sources |
|---|---|---|
| 1, 2 | Answer first; no opener, closer or recap; the first-line and last-line test | ayghri/i-have-adhd, alexgreensh/attention-span, JuliusBrussee/caveman, NB-Corp/gpt-with-taste, hexiecs/talk-normal |
| 3 | A requested deliverable is output bare | alexgreensh/attention-span, NB-Corp/gpt-with-taste |
| 4 | Do the work you own | aaddrick/attention-control, alexgreensh/attention-span, NB-Corp/gpt-with-taste |
| 5 | A request for depth lifts the brevity rules | alexgreensh/attention-span, ayghri/i-have-adhd |
| 6 | Never trim a warning, number, negation or condition | alexgreensh/attention-span, JuliusBrussee/caveman |
| 7, 8 | No narration; only gaps that change what the reader does | NB-Corp/gpt-with-taste, alexgreensh/attention-span |
| 9, 10 | Numbered steps, grouped lists, quiet formatting | ayghri/i-have-adhd, aaddrick/attention-control, smixs/awesome-claude-output-styles |
| 11 | No praise; change position on evidence only | talhapythoneer/anti-sycophancy-prompt, NB-Corp/gpt-with-taste |
| 12 | One plain statement of real uncertainty | ayghri/i-have-adhd, JuliusBrussee/caveman |
| 13, 14 | Never invent a specific; the cause only if known | aaddrick/attention-control, ayghri/i-have-adhd (its results file) |
| 15 | "Done" means checked | garrytan/gstack, obra/superpowers (verification-before-completion), ehmo/slopkit (slopgent) |
| 16 | Say where things stand; time in concrete units | ayghri/i-have-adhd, alexgreensh/attention-span (state), ehmo/slopkit (slopgent, time) |
| 17 | Finish one issue; offer the next as a question | ayghri/i-have-adhd, alexgreensh/attention-span |
| 18 | One question, only when it changes the result, asked last | ayghri/i-have-adhd, alexgreensh/attention-span, NB-Corp/gpt-with-taste |
| 19 | Stop after three failed fixes and question the assumption | ayghri/i-have-adhd, obra/superpowers (systematic-debugging) |
| 20 to 22 | Plain words, one term per thing, verbatim code | JuliusBrussee/caveman, smixs/awesome-claude-output-styles, aaddrick/attention-control |
| Limits | The task wins; keep the style out of saved files | ayghri/i-have-adhd, JuliusBrussee/caveman |

## Where the sources disagree, and what we chose

| Topic | What the sources say, and what we chose |
|---|---|
| Terseness | caveman allows dropped articles and fragments. Two other sources list dense shorthand as a top complaint. Rule 20 keeps whole sentences. |
| Formatting | attention-span marks every point with an arrow and a bold lead-in, as an accessibility choice for a stated audience. caveman and the output-styles collection want quiet formatting. Rule 10 follows the second group. |
| Tone | The sources ask for spartan, warm, lively and blunt in turn. The skill sets no tone. Tone is separate from accuracy. |
| Error reports | i-have-adhd asks for where, cause and fix. Its own results file records a regression: the pattern pushes a model to assert a cause it has no evidence for. Rule 14 carries the repair from attention-control. |

## Evidence worth knowing

- ayghri/i-have-adhd reports a blind eval over 14 cases and 3 trials, judged by the same model family: a weighted score of 4.05 without the skill and 4.47 with it. Its own release gate failed on three blocking findings.
- aaddrick/attention-control reports two runs over 24 cases with gains of about 0.45 points. Its ledger says most of the gain is in dimensions whose rubric restates the style.
- JuliusBrussee/caveman's own numbers show little gain over a one-line instruction to answer concisely. The case for these styles is readability.
- talhapythoneer/anti-sycophancy-prompt states that prompting reduces agreement bias and cannot remove it.
