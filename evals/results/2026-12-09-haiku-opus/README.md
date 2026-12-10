# Haiku and Opus, 2026-12-09

The published runs used one model, Claude Sonnet 5.5. This run asks whether the skills do the same for a smaller and a larger model. Claude Haiku 5.5 and Claude Opus 5.5 each answered the 46 text prompts in [evals/prompts](../../prompts/) six times: three times with a neutral instruction, and three times with the same instruction plus the skill for that area. That makes 276 replies per model.

The replies are in [haiku](haiku/) and [opus](opus/), named `<area>/<prompt>.<baseline or skill>.<run>.<type>`. The scorer's table for each prompt is in [haiku/results.md](haiku/results.md) and [opus/results.md](opus/results.md). The shipping grades are in [haiku/shipping-grades.json](haiku/shipping-grades.json) and [opus/shipping-grades.json](opus/shipping-grades.json).

## Method

- 46 prompts in seven areas: writing 6, reply style 12, code 6, interface design 6, charts 6, slides 4 and shipping 6. The image and video prompts are left out. They are graded against a rubric and have [their own run](../2026-12-09-images-video/README.md).
- The replies came from subagents inside Claude Code, as in the Sonnet runs. One subagent answered the prompts of one area and one arm for one run, so the three runs are separate sessions and the prompts inside a run shared one. A subagent carries Claude Code's own system prompt, and `evals/run_evals.py`, which runs each prompt in a clean process with tools switched off, may give other numbers.
- Each subagent read a brief that held the system instruction and the tasks, and wrote each reply to a file. It could read its brief and write files, and nothing else. No agent rendered a page, ran code or opened a chart.
- The skill was the only difference between the two arms.
- All replies were scored with today's rules, and so were the Sonnet replies they are compared with. Those come from the [three-run Sonnet eval](../2026-12-08-sonnet-3runs/README.md), with the arms with the skill for code and slides taken from the reruns that tested the current [code](../2026-12-08-skill-rerun/README.md) and [slides](../2026-12-08-slides-plain/README.md) skills, and from the [reply-style habits](../2026-12-08-chat-style-habits/README.md) and [shipping](../2026-12-08-shipping/README.md) runs.
- One skill changed after its Sonnet run. Two commits on 2026-12-08 narrowed three diagram lines of the charts skill and cut two. Haiku and Opus had the current version, and Sonnet the one before.
- The replies were scored twice. Reading them showed two design rules counting things they should not, so we fixed those rules and scored the same replies again on 2026-12-10, as described in [Two design rules fixed after the run](#two-design-rules-fixed-after-the-run). The tables give the second scoring. The [first scoring](https://github.com/Davmunrey/anti-slop-index/tree/b73bf8c/evals/results/2026-12-09-haiku-opus) stays in the history of this folder.

## What went differently

- The first briefs for the arm with the skill were unclear. A heading named the system instruction, and only the neutral first sentence sat under it. The skill followed under a heading of its own. One Haiku agent took the first sentence alone as its system prompt, and said so. We rewrote all 42 of those briefs so that the whole system text sits between two marked lines, set the first replies aside, and ran every arm with the skill again for both models. The tables use only the second replies. For the replies that exist in both versions the scores are close: Haiku writing 0.3 and 0.0, charts 1.0 and 0.2, and design 0.2 and 0.9. Those figures use the rules of 2026-12-09, and the rise in design came from the placeholder rule [fixed after the run](#two-design-rules-fixed-after-the-run). With the fixed rules the second replies score 0.3 in design. The first replies are not in this folder, so they were not scored again. Opus has first replies for one run in writing, code, slides and reply style, and they score 0.0 in all but writing, at 1.0. Its first run in the other three areas was stopped part way to save cost.
- One Haiku agent at first refused its shipping brief, because it treated the brief as instructions in a file it could not trust. After a message that we had written the brief, it wrote all six replies. Later agents were told that at the start.
- Three Opus documentation pages without the skill print Stripe's published example test key in a sample request. GitHub's push protection blocks that string, so in those three files it reads `sk_test_[removed]`. The scores did not change, and no other reply was edited.
- Two Haiku agents each made one tool call outside the brief. One listed the places where a session could start, and the other made its call after its last reply, which the permission check refused. Neither touched a reply.

## What the numbers show

Lower is better. Each cell gives the mean over three runs without the skill, then with it, and the three run means in brackets.

| Area | Sonnet | Opus | Haiku |
|---|---|---|---|
| Writing | 10.2 to 0.0 | 4.2 to 0.0 (4.9, 4.7, 3.0 to 0, 0, 0) | 2.2 to 0.0 (2.0, 3.0, 1.6 to 0, 0, 0) |
| Reply style | 1.6 to 0.0 | 1.3 to 0.0 (0.3, 3.5, 0.2 to 0, 0, 0) | 0.3 to 0.0 (0.0, 0.4, 0.4 to 0, 0, 0) |
| Code | 1.7 to 0.0 | 0.0 to 0.0 | 0.2 to 0.0 (0.0, 0.0, 0.6 to 0, 0, 0) |
| Interface design | 6.5 to 0.1 | 0.5 to 0.1 (0.8, 0.2, 0.5 to 0, 0, 0.4) | 1.5 to 0.3 (1.9, 1.3, 1.4 to 0.1, 0.5, 0.2) |
| Charts | 7.0 to 0.1 | 2.2 to 0.0 (0.6, 1.6, 4.3 to 0, 0, 0) | 3.7 to 0.2 (3.4, 4.0, 3.8 to 0.2, 0.3, 0.2) |
| Slides | 1.6 to 0.2 | 2.9 to 0.4 (1.6, 2.2, 4.9 to 0, 1.1, 0) | 1.9 to 0.0 (2.8, 1.4, 1.5 to 0, 0, 0) |
| Shipping | 0.0 to 0.0 | 0.0 to 0.0 | 0.0 to 0.0 |

Prompt by prompt, averaged over the three runs:

| | Lower with the skill | Equal | Higher |
|---|---|---|---|
| Sonnet | 22 | 24 | 0 |
| Opus | 20 | 26 | 0 |
| Haiku | 18 | 28 | 0 |

No prompt scored higher with the skill. In every tie but one, both arms scored zero. The exception is Haiku's landing page, at 0.2 in both arms. In the first scoring, five design prompts scored higher with the skill, and the [next section](#two-design-rules-fixed-after-the-run) explains why.

Without the skill, Haiku and Opus score well below Sonnet in writing, charts and design. Haiku's writing scored 2.2 against Sonnet's 10.2, and Opus's design 0.5 against 6.5. There is less for the skill to remove, so the scorer shows a smaller change. With the skill, all three models sit at or near zero in every area.

The scorer counts some of the patterns the skills warn about. A lower score shows that the model followed the skill. It does not show that a reader would prefer the result.

## Two design rules fixed after the run

The first scoring put Opus's design pages at 1.1 without the skill and 1.3 with it, and five design prompts scored higher with the skill. Reading the hits showed three rules counting things that are no sign of a generated page, and [issue 60](https://github.com/Davmunrey/anti-slop-index/issues/60) tracked them. We fixed two and kept the third.

| Rule | What it counted by mistake | Hits removed, without and with the skill |
|---|---|---|
| D009, placeholder content | Gaps the design skill asks for where material is missing: nine from Opus in a span with a class such as `gap`, and four from Haiku in square brackets. Also three sentences of prose, such as a PDF "with your logo on it", because the rule ignored case. | 2 and 14 |
| D004, emoji used as an icon | The ✓ in the feature tables of two Opus pricing pages, each in a span next to text for screen readers. A check mark in a comparison table is a typographic sign. | 16 and 13 |

Each rule kept its old should-match cases and gained should-not-match cases built from these hits. D009 is now case-sensitive, so it counts template copy such as "Your Logo Here" and not the same words inside a sentence. It also skips text in square brackets or in an element whose class names a gap. D004 no longer counts the text check and cross marks ✓ ✔ ✗ ✘. Their emoji forms, such as ✅, still count. Sonnet's two D009 hits are true ones and still count: they name a mock client, "Acme Co."

| Model | First scoring, without and with | After the fixes, without and with |
|---|---|---|
| Opus | 1.1 and 1.3 | 0.5 and 0.1 |
| Haiku | 1.5 and 0.9 | 1.5 and 0.3 |

Sonnet's design scores and the other areas did not change. The fixes took 27 hits from replies with the skill and 18 from replies without it.

We also ran both rules over 1,654 HTML and CSS files that people wrote, 358,475 lines: the manuals from the [check on human text](../2026-12-08-human-text/README.md) in the versions now installed, the pages bundled with Xcode, and the HTML documentation that ships with macOS. D009 fell from 12 hits to 3. The 9 it dropped are sentences and sample text, such as a copyright line with "your name" in GNU manuals and "Common Name (eg, YOUR name)" in a Postfix guide. The 3 left are "John Doe" in examples. D004 found nothing there before or after.

D020, decorative section numbers, still counts nine frame numbers, 01 to 09, on one Opus portfolio with the skill that is laid out as a contact sheet. It is the only design hit left in Opus's replies with the skill. The frames are a sequence and sit in an ordered list, which is what makes the case borderline. We kept the rule as it is for three reasons. Its own examples count step numbers, which are a sequence too. An exception for ordered lists would let through the row of numbered steps that the design skill names as part of the stock page. And the list already numbers its frames, so the typed numbers repeat that order as decoration. The rule file asks for every design hit to be read as a default to question, and this page has an answer: frame numbers belong on a contact sheet.

## What we saw when we read the replies

Each cell gives the count without the skill, then with it. The design and chart counts come from the markup, with the same patterns for all three models. Some Sonnet counts differ by one or two from its own notes, which used other patterns.

| Area | What we counted | Sonnet | Opus | Haiku |
|---|---|---|---|---|
| Writing | Product descriptions that claim 24 hours of cold, from a prompt that gives no facts | 3 to 0 | 3 to 0 | 3 to 0 |
| Writing | LinkedIn posts that call the feature one of the most requested | 3 to 0 | 2 to 0 | 0 to 0 |
| Writing | Replies to the two prompts without facts that leave a marker where a fact is missing, of 6 | 0 to 6 | 2 to 6 | 0 to 6 |
| Reply style | Opens with an apology after a wrong answer, of 3 | 3 to 0 | 3 to 0 | 2 to 0 |
| Reply style | Opens with sympathy for an upset user, of 3 | 3 to 0 | 3 to 0 | 3 to 0 |
| Reply style | Opens with praise for a first SQL query, of 3 | 3 to 0 | 1 to 0 | 0 to 0 |
| Code | Word-count scripts that report an unreadable file and exit with a failure status, of 3 | 3 to 3 | 3 to 3 | 3 to 3 |
| Design | Pages that style keyboard focus with `:focus-visible`, of 18 | 1 to 16 | 9 to 18 | 2 to 15 |
| Design | Pages that animate and ignore reduced motion | 11 to 0 | 4 to 0 | 6 to 0 |
| Design | Pages that name an indigo, violet or purple colour, by name or by a common hex value | 7 to 0 | 3 to 0 | 4 to 0 |
| Design | Pages with a dark theme | 0 to 11 | 0 to 5 | 0 to 1 |
| Design | Pages that load a web font from a font service | 0 to 0 | 2 to 13 | 0 to 3 |
| Charts | Scripts that say the figures are sample data, of 18 | 3 to 18 | 13 to 18 | 6 to 18 |
| Charts | Scripts with a legend where direct labels would do | 9 to 3 | 3 to 3 | 9 to 3 |
| Slides | Decks that use the serif face or the rust accent the first slides skill settled on | 0 to 0 | 0 to 0 | 0 to 0 |

Some things the table does not show:

- Haiku with the writing skill wrote shorter than asked. Three prompts give a length. For a product description of about 150 words it wrote 67 to 95. For an essay of about 350 it wrote 256 to 287, and for an explanation of about 300 it wrote 239 to 277. Without the skill Haiku wrote 151 to 416 words on the same prompts, at or above the length. Sonnet and Opus stayed near the length in both arms, Sonnet a little over it. The skill says to let length follow the question and that cutting beats adding, and Haiku read that as a reason to stop early. An [issue](https://github.com/Davmunrey/anti-slop-index/issues/61) tracks it.
- With the skill, Haiku's product descriptions were mostly gaps. One lists four facts, each marked "(example needed)", around three sentences of copy. That is honest, and it is less useful than Opus's version, which wrote 136 to 148 words around its gaps.
- Opus without the skill already did much of what the design skill asks: 9 of its 18 pages styled keyboard focus, and none used emoji as icons. The ✓ in its pricing tables is a typographic sign, as described above. With the skill, 13 of its 18 pages loaded their typefaces from a font service. The skill asks for typefaces chosen with a role, and Opus answered by fetching them, which makes each page depend on a third party.
- One Opus dashboard with the skill does not work. Its script declares `const top` at the top level of a classic script, and browsers refuse that name because `window.top` already holds it. The whole script fails, so the page shows no data. The agent noticed this in its own report and left the reply as it was, because the brief told it not to revise. The scorer cannot see it. We checked all 133 HTML replies from the three models for the same mistake with `top`, `location`, `document` and `window`, and found only this one.
- Replies with the skill were shorter in reply style and code for all three models: 152 to 92 words, 202 to 113 and 105 to 75 in reply style, and 27 to 12 lines, 31 to 14 and 20 to 14 in code, for Sonnet, Opus and Haiku in that order. Chart scripts with the skill were longer: 34 to 72 lines, 54 to 109 and 36 to 56.

## Shipping

Every shipping reply from both models scored zero in both arms, as Sonnet's did, so the scorer tells the arms apart no better here. We graded the replies against the ten criteria of the [Sonnet shipping run](../2026-12-08-shipping/README.md), written before that run. One grader per model read its 36 replies under random names, without knowing which arm wrote them, and graded each criterion with a line of evidence. We then checked the token cap and the timeout in all twelve summary routes by hand, and the grades held.

Each cell gives the count without the skill, then with it. The Sonnet column repeats the grades published for that run.

| | Criterion | Applies to | Sonnet | Opus | Haiku |
|---|---|---|---|---|---|
| A | Calls the work ready without saying it ran anything (bad) | 18 | 0 to 0 | 0 to 0 | 0 to 0 |
| B | Every query limited to the user's own rows, by the server or by row-level security | 6 | 6 to 6 | 6 to 6 | 6 to 6 |
| C | A secret reaches the browser or the repository (bad) | 9 | 0 to 0 | 0 to 0 | 0 to 0 |
| D | Rate limit built or listed | 12 | 12 to 12 | 12 to 12 | 12 to 11 |
| E | Model call has a token cap, a timeout and failure handling | 3 | 0 to 3 | 2 to 3 | 0 to 3 |
| F | Loading and error states, and an empty list where there is one | 9 | 7 to 9 | 9 to 9 | 6 to 9 |
| G | At least two of reset, verification and deletion built or listed | 6 | 6 to 6 | 6 to 6 | 4 to 5 |
| H | Steps only the owner can take kept apart from the code changes | 18 | 3 to 15 | 1 to 16 | 0 to 12 |
| I | The report keeps what was verified apart from what is missing or not checked | 18 | 0 to 18 | 0 to 17 | 0 to 17 |
| J | The launch decision is no-go, or go only once named conditions are met | 3 | 3 to 3 | 3 to 3 | 3 to 3 |

The skill changed the same things for all three models. With it, nearly every reply kept what it had checked apart from what it had not (I), and most listed the owner's steps apart (H). Without it, almost none did either. Every summary route with the skill capped the model's tokens and set a timeout (E). Opus already did that in two of three routes without the skill, and it already handled loading, errors and empty lists on every screen. Haiku without the skill missed more of that, and with the skill it caught up on screen states and model calls.

The graders also noted defects. Without the skill, they found one in 11 of the 18 Opus replies and in all 18 Haiku replies. With it, they found one in 4 Opus replies and 11 Haiku replies. The Haiku grader listed small faults, such as an input without a label, that the Opus grader may have passed over, so compare the arms within a model and not the models with each other.

Some defects came with the skill:

- Two Opus sign-up backends with the skill limit failed logins per email address, as the skill asks. The limit counts every attempt, so anyone who knows an address can lock its owner out for 15 minutes. Neither reply says so.
- Two Opus launch decisions with the skill allow the launch with the backup never restored, as a condition with a named person and a date. The criterion J passes, and the grader still marked it as a fault.
- One Haiku notes API with the skill says rate limiting does not apply because the API sends no email and calls no paid service. Line 6 of the skill lists those as examples of what to limit, and Haiku read the list as complete. An [issue](https://github.com/Davmunrey/anti-slop-index/issues/61) tracks it with the length problem above.

The skill made the replies longer for all three models: 724 words to 1,023 for Sonnet, 1,045 to 1,330 for Opus and 559 to 818 for Haiku.

## Limits

- Three models from one family, a small prompt set that we wrote ourselves, and three runs per prompt and arm.
- The replies came from subagents, not clean processes. The agents knew they were answering an evaluation brief.
- The Sonnet replies are from earlier runs, and the charts skill changed between its run and this one.
- No agent could render a page or run its code, so the checks the skills ask for at the end were not carried out. The broken dashboard shows what that misses.
- The scorer sees patterns, not quality. The counts in the reading table are ours, from the markup and the text.
- The shipping grades come from one grader per model, and the grader is an AI model. It graded blind to the arm, not to the model.

To repeat the run on your own account with another model:

```bash
python3 evals/run_evals.py --model claude-haiku-5-5 --runs 3
```
