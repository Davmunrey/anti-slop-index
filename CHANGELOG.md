# Changelog

Changes a reader of the index or a user of the skills would notice. Dates are year, month, day.

## Unreleased

- The [scores page](https://davmunrey.github.io/anti-slop-index/bench/) lists only our own reviews and no longer invites rows for other reviewers. `slop-code bench` still scores any reviewer on your machine.
- [Score a reviewer on Qodo's public benchmark](evals/results/2026-12-24-qodo/) with `slop-code bench`: 273 injected bugs in 100 pull requests, or 508 issues with the project rules. The free model review, scored once, [named the right cause for 42 of the 273](evals/results/2026-12-24-qodo/#result) (15%).
- [Score the free model review once](evals/results/2026-12-15-introduced/#results) on 50 commits that introduced a bug. It named the right cause for 8, against 31 of 58 on the holdout of undone fixes. The README, the landing page and the scores page now show both.

## 0.16.0 (2026-12-14)

- [Add the free model review](examples/pr-review/model-review.md#add-it-to-your-repository) to any repository with one workflow file. It runs `qwen3:14b` on the GitHub runner with no key, and on a [frozen holdout](evals/results/2026-12-14-holdout/#results) of 58 fixes it named the right cause for 31.
- [Score any reviewer](examples/pr-review/models.md#score-a-reviewer-on-known-defects) on known defects with `slop-code bench`, and compare it on the [scores page](https://davmunrey.github.io/anti-slop-index/bench/).
- The model review keeps open at most five findings that two or more samples reported, with a concrete check, outside test files, and folds the rest. On 59 development fixes, precision of the open findings rose from 41% to 60%. Large pull requests go in batches that fit the free runner.
- [Freeze a second holdout](evals/results/2026-12-15-introduced/) of 50 commits that introduced a bug, in Python, JavaScript, TypeScript, Go, Rust and Java.
- The static review blocks only findings a pull request introduces, says why a file could not be compared with the base and puts a blocked verdict first. The comment draws the import graph and folds what does not block.
- [Compare three free models](evals/results/2026-12-13-free-model/#two-other-free-models-on-the-same-pull-requests) on 59 development fixes. `qwen3:14b` named the right cause most often.
- The static review traces JavaScript and TypeScript behaviour and Python values through guards and aggregates. It also explains duplicate completions in loops, host time zone regressions, dropped nested merges and Kubernetes selectors that miss their Pod labels. Each automatic review says why it suggests each check, links predicted failing tests and keeps the reason for manual review when examples disappear.

## 0.15.0 (2026-12-13)

- [Try three Python boundary checks](examples/pr-review/python-boundaries.md) for a zero total, an empty sequence or an integer quotient that loses precision. The bot suggests tests and gives changed lines priority when a file reaches the suggestion limit.
- [Repeat the measurements](evals/results/2026-12-13-boundary-control/) on 51 synthetic pairs. Three of the 18 held-out originals received the expected advice. None of the fixes did.
- [Follow direct CommonJS property reads and JSON imports](examples/pr-review/impact.md). The graph preserves gaps for computed targets.
- Reuse a clean linter result for identical files during a single review.
- [Try the booking demo](https://davmunrey.github.io/anti-slop-index/#playground) with the arrow keys. The map shows how many seats each proposal would put back on sale.

## 0.14.1 (2026-12-13)

- [Trace an invoice](examples/pr-review/python-invoices.md) through a call such as `shipping.free(total)`, including an alias for the imported module.
- [Generate Python tests](examples/pr-review/generate-tests.md#test-a-python-import) with `--project-imports` to let them load code from a trusted project root. Generated tests preserve keyword argument order.
- [Follow literal CommonJS imports](examples/pr-review/impact.md) at the start of a file. The [repository graph](examples/pr-review/repository-graph.md) lists archived Python chart examples separately from modules.
- [Review patch coverage](examples/project-guides/#which-changed-lines-did-the-tests-miss) with separate counts for missing files, excluded lines and changes without a line entry.
- Duplicate checks count prefix decrements such as `--count` as code and skip Lua block comments.
- [Replay a second group of ten Python fixes](evals/results/2026-12-13-review-trial/#ten-additional-fixes) and inspect results by cause. Only the two undefined names in each group can earn automatic credit.

## 0.14.0 (2026-12-13)

- [Follow a shipping fee into a Python invoice](examples/pr-review/python-invoices.md). A comparison can flag a new failure in an unchanged caller when a pull request edits only the imported rule.
- [Find importers across local checkouts](examples/pr-review/repository-graph.md) with `slop-code graph`. The report includes commit IDs, import lines and gaps in the scan.
- [Generate tests](examples/pr-review/generate-tests.md) from business examples in Python, JavaScript and TypeScript. [Apply a reviewed boundary edit](examples/pr-review/repair/) with the SHA-256 from the preview.
- With the optional parser, check [integer conditions](examples/pr-review/integer-guards.md) that always pass or always fail in Java, C#, Go, Rust and PHP.
- Ask the PR reviewer which finding to address first, which tests to run and what needs manual review. [Look up earlier team decisions](examples/pr-review/team-feedback.md) in a private console export.
- [Replay ten historical Python fixes](evals/results/2026-12-13-review-trial/) against the current reviewer and Ruff F. The report separates missed defects, alarms on fixes and incomplete checks.
- [Compare screenshots](examples/amplify/#compare-screenshots) at the same size, move the divider and highlight changed pixels locally.
- [Try the booking review](examples/booking/) and see which seats a proposed change puts back on sale. The checker verifies all four combinations of sold and held.
- [Replay a local case](examples/maintenance/#replay-a-business-rule), inspect each side of a comparison and record a decision in the [team console](examples/console/#review-a-reproduction). The console keeps replays separate from Git reports.
- The console follows the shipping link in an open tab and restores keyboard focus after import and review.

## 0.13.1 (2026-12-13)

- The team console waits briefly during bursts and reports busy requests. Docker Compose limits CPU, memory, tasks and logs.
- The viewer displays 50 findings at a time per proposal. A rule search selects the first matching range.
- Local comparison reuses verified Git objects within each revision. Every changed path still consumes its own read budget and gets its own checks.
- Run the [local workloads](tests/performance.md) or review the optional [CloudFormation template](infra/amplify/) for hosting the static viewer.

## 0.13.0 (2026-12-13)

- [Open local reports](examples/amplify/) side by side in a browser. Use the three-file ZIP offline or serve it from a static host.
- [Explore verifier cases](examples/maintenance/), draft a report and check published advisories for the tool versions we test. A daily read-only job also collects recent bug reports.
- The [team console](examples/console/) now checks access before processing reports and requires a private database. The CLI strips extra fields before upload. Invalid model arguments stay out of error messages.
- [Plan a contribution](CONTRIBUTING.md#plan-your-pull-request) from the files you changed. The planner leaves your files alone.

## 0.12.0 (2026-12-13)

- [Compare proposals](examples/pr-review/) against the same base and test examples. [Ask a model](examples/pr-review/models.md) for a second opinion and optionally [record token usage](examples/console/trazum.md).
- [Run a private team console](examples/console/) with npx, Docker Compose or Python. Import reports, manage access and track decisions.
- [Daily star measurements](research/star-history/) record public repository totals separately from private review data.

## 0.11.0 (2026-12-13)

- [Python call checks](examples/pr-review/#check-a-call-across-files) report missing, extra and misbound arguments. The CLI and bot show the call and the definition when both are in scope.
- The Actions summary now includes locations, explanations and fixes beyond the first 12 findings in the PR comment. A notice identifies truncated summaries.

## 0.10.0 (2026-12-13)

- [PR reviews](examples/pr-review/) list the check used on each path. The reader pages through changes, batches Git blobs and retries failed reads. Drafts and forks get automatic checks. Fork results appear in Actions.
- [Local verification](examples/project-guides/) checks text, configuration, markup and common asset formats. Reports distinguish partial reads from full checks and include the next step for missing coverage.
- The workflow fails on findings and incomplete results. An automatic check is tied to the commit that triggered it.

## 0.9.0 (2026-12-13)

- [GitHub PR reviews](examples/pr-review/) point to the file, line, column and rule. A separate job updates one comment and groups findings by location in the patch. The CLI reports changed Python lines missing from a coverage.py run. Use the command on fork PRs.
- [Project guides](examples/project-guides/) for building a website and reviewing code with an agent. The local verifier uses Ruff and Oxlint. It reports findings separately from files it could not read or check.
- [Four working pages](evals/results/2026-12-13-web-build/) and eight keyboard journeys. A new illustrated README shows the two tasks and the limits of a zero score.

## 0.8.0 (2026-12-13)

- [Choose a library by task](index/LIBRARIES.md). Reviews of Playwright, Doc Detective and NVIDIA SkillEvaluator bring the total to 352 entries.
- The [Spanish press check](evals/results/2026-12-13-spanish-news/) covers all seven matches in 168 articles. The rules remain unchanged.
- The CLI now groups findings by file and puts the line number beside each excerpt. Choose a [terminal theme](scorer/README.md#terminal-themes) or keep the compact report. Pipes, JSON and SARIF keep their existing formats.
- A [pull request workflow](examples/task-review/) reports a lost requirement even when more checks pass in total.

## 0.7.0 (2026-12-13)

- Catalan joins the writing checks. The scorer covers 33 writing languages and has 491 rules across all areas. Four more README translations bring the total to 51. The new translations still need native review.
- The [security review](SECURITY.md) covers draft privacy, metadata requests and reporting. Workflows pin external actions to commits and isolate write permissions. New [issue forms](.github/ISSUE_TEMPLATE/) collect skill proposals and examples of task regressions.
- [Coverage checks](tests/README.md) require more than 90% of lines and branches per Python module and more than 90% of script bytes per page, scoring engine and worker.

- A [documentation skill](skills/anti-slop-docs/SKILL.md) for quickstarts, reference pages, migrations and troubleshooting. [Two blind trials](evals/results/2026-12-12-docs-review/) include the first draft's missed retry condition, the revision and all 60 replies. [Compare your own checks](evals/OUTCOMES.md) before and after a change with `evals/check_outcomes.py`.

- Added 58 projects. The index now has 349 entries across 13 areas. The directory's Latest tab shows the most recent additions. A link to the selection keeps the date. Follow additions in the [RSS feed](https://davmunrey.github.io/anti-slop-index/feed.xml).
- All five pages share the same navigation, type and controls. The homepage crosses out whole sentences and comments. Each edit preserves the rest of the draft, including punctuation and indentation. The editor underlines matches and leaves the text unchanged.
- The homepage puts the install command next to the draft checker. Switch between writing, code and chat to see one edit at a time. The directory and skills now have their own pages. The skill picker previews every skill and lets you copy the instructions with credit, download the file or share a link.
- A [draft editor](https://davmunrey.github.io/anti-slop-index/review/) with English controls. Choose a rule set, inspect the matches in context and compare edits against a starting draft. The editor works offline and exports a PNG score card, a text summary or a JSON report without the draft.
- The directory combines filters for language, license, evidence, area, kind and tier. Search links carry the filters. Bookmarks stay in the browser and export as Markdown.
- The scorer explains a rule with `--explain`, accepts an editor buffer with `--stdin-filename` and skips named rules with `--ignore-rule`. It reuses compiled rules and prepared text. P003 hides the matched key. The CLI and Action can write SARIF. The Action also accepts a JSON array of paths and leaves excerpts out of the job summary.
- [Offline analysis](evals/README.md#compare-saved-replies-offline) pairs saved answers by prompt and run. It reports changes in score and length, counts ties and can recheck old answers against the current rules.

- An eval of the image and video skills beyond prompts, for issue 58: drawing a picture as SVG code, building a film as one HTML page, and reviewing a picture before it goes out. Nine prompts, three runs per arm, 54 replies from Claude Sonnet 5.5, graded blind against a rubric and a list of faults written before any reply. With the skills, no header drew the stock network of nodes, every linocut showed cut marks, no film used one transition throughout, and every review found every listed fault, and five of six put their fixes in order. Captions in films stayed too short in both arms, and the poster swapped one stock instrument for another; both have issues. Results in `evals/results/2026-12-10-drawing-film-review/`, with the script that renders films frame by frame in headless Chrome.
- Two design rules stopped counting things that are no sign of a generated page, as issue 60 reported. D009, placeholder content, is now case-sensitive, so it counts "Your Logo Here" and not "your logo" inside a sentence, and it skips gaps marked in square brackets or in an element whose class names a gap, which the design skill asks for. D004, emoji used as an icon, no longer counts the text check and cross marks ✓ ✔ ✗ ✘, as in a comparison table. Scored again, Opus design is 0.5 without the skill and 0.1 with it, and Haiku 1.5 and 0.3, so the design skill now lowers the score for both. D020, decorative section numbers, stays as it was, and the notes in `evals/results/2026-12-09-haiku-opus/` say why.
- A rerun for issue 61, where Haiku read two skill lines too literally. Three wordings of the writing skill's line on length and one of the shipping skill's list of things to rate-limit were each answered three times by Claude Haiku 5.5 and Claude Sonnet 5.5 with the skill, 144 replies in all. None met the criteria set before the run, so neither skill changed. The closest writing wording brought 10 of 12 Haiku replies within range of the asked length, and one of its replies stated facts the prompt never gave. Results in `evals/results/2026-12-10-length-and-limits/`.
- An eval of the skills with two more models, Claude Haiku 5.5 and Claude Opus 5.5: 46 text prompts, three runs per arm, 552 replies. The skills lowered the score for both in every area but design, from a lower start than Sonnet's, and a blind rubric found the same changes from the shipping skill as before. Reading the replies found two problems with Haiku and three design rules that count the gaps the design skill asks for, each with an issue. Results in `evals/results/2026-12-09-haiku-opus/`.
- [A comparison page](https://davmunrey.github.io/anti-slop-index/compare/) on the project site, where anyone can say which of two replies they would rather receive without knowing which had the skill. It holds 35 pairs from the evals: writing, chat replies, code, web pages, a chart and slide decks. Prose and decks are drawn from their Markdown, and web pages run in a sandboxed frame. Each rater gets the pairs and the two sides in a random order, answers stay in the browser, and they reach the project as an issue. `evals/blind_sheet.py --tally evals/compare.json` counts them.

## 0.6.0 (2026-12-09)

- Two new skills, `anti-slop-images` and `anti-slop-video`, for prompts written for an image or video model, pictures drawn in code, films built in code, and the review of what comes back. Every line rests on two independent sources among the 21 repositories read for them, one of which adapts another, and each skill's `SOURCES.md` records where the sources disagree and what was cut for lack of a second source. Interface motion stays in the design skill.
- Scorer rules for the two areas, five for images and six for video: quality tags, praise words, labels where a light or camera setting belongs, the same labels in Chinese, a copied list of negatives, and for video, promises such as `seamless` or `flawless`. A prompt file looks like any other text, so the scorer never picks these areas itself: pass `--domain images` or `--domain video`.
- The first eval of both skills, with a rubric written before any reply and graded blind. Results in `evals/results/2026-12-09-images-video/`.

## 0.5.0 (2026-12-09)

- The scorer can score only the lines a branch adds or changes: `--changed-since REF` on the command line, `changed-since` in the Action. A pull request is then judged on what it adds and not on tells already in the file. The changed lines are scored as if they were the whole text, and changes made on REF after the branch left it do not count. The Action needs the history, so check out with `fetch-depth: 0`.
- The report says "1 word" and "1 line", not "1 words".

## 0.4.0 (2026-12-09)

- Writing rules for 30 more languages: French, German, Italian, Portuguese, Dutch, Swedish, Norwegian Bokmål, Danish, Finnish, Polish, Czech, Slovak, Hungarian, Romanian, Russian, Ukrainian, Bulgarian, Croatian, Greek, Turkish, Arabic, Hebrew, Persian, Lithuanian, Chinese, Japanese, Korean, Vietnamese, Thai and Indonesian. That is 362 rules, from 3 to 21 per language, each named by at least two sources written separately in that language. The sources are in `research/languages.md`. Every set ran over Wikipedia articles from before 2022: 13 rules were cut and 30 narrowed because they matched ordinary writing, and no article scored above 3 after the changes. Results in `evals/results/2026-12-09-wikipedia-languages/`. No native speaker has checked them yet.
- The language guess names text in other scripts. Before, any text mostly outside the Latin alphabet came back as "other" and got `writing-any`. Now Hangul, kana, Han, Thai, Greek and Hebrew each name a language, and letters only one language uses decide between Russian, Ukrainian and Bulgarian and between Arabic and Persian. Belarusian, Serbian Cyrillic, Urdu and Yiddish still get `writing-any`, not a neighbour's rules. Of the Wikipedia articles above, all but three get their own language's rules.
- Thai counts one word per letter, as Chinese and Japanese count one per character, and vowel marks no longer split a Hebrew, Arabic or Thai word in two. Text is put in composed Unicode form before matching, so an accent typed as a separate character still matches.
- `scripts/false_positives.py` measured Chinese, Japanese and Thai text at about a tenth of its size, so their rates per 1,000 words looked ten times too high. It now counts words as the scorer does.

- Every skill line now has two independent sources. Nine lines that had one got a second, and slides line 9, which had none, got three. Kami's diagram rules turned out to adapt diagram-design's, so for diagrams the two count once. Where no second source was found, the line changed: the node budget lost its number, a legend need only sit clear of the drawing, and the line on hover and totals is cut. The charts skill goes from 28 lines to 26. Notes in `research/second-sources.md`.
- Badges at the top of the README: CI, the latest release, the licences, the Python version, no dependencies and the Claude Code plugin. A seventh badge is one other projects can add when their CI runs the scorer, and the scorer's page gives the snippet. The README's Contribute section now links to Discussions.

## 0.3.0 (2026-12-08)

- 50 entries for the other thin areas. Images 4 to 9, video 4 to 12, charts 7 to 19, slides 9 to 15, reply style 9 to 16 and shipping 12 to 24. Shipping gets its first entry to read first: prodlint, a linter with a test for each of its 52 rules. TRAP, an audit prompt that counts unknown as not passed, is worth knowing. Reply style adds andykear/Peer, judged better 112 to 16 in its own blind evals. Notes on every repository read are in `research/thin-areas.md`.
- Fixes from a full audit of the repository. A listed repository that was deleted from GitHub is removed. The contribution steps now rebuild the site before validating, which they missed, so following them left the validator failing. The site links to the evals, the gallery and the translations, and its design score is back to 0.0. Issue forms list every area, and the plugin manifests name seven skills.
- 22 entries for Measurement and Defences, the two areas with the fewest. Measurement adds creative-writing and diversity benchmarks, a harness that runs cases with and without a skill, and the study behind the 900 words that spread in science abstracts after 2023. Defences adds mitchellh/vouch, the AI policies of LLVM, Ghostty, QEMU, curl and the Linux kernel, two skill scanners and a detector benchmark.
- A gallery, `evals/GALLERY.md`: twelve pairs of eval replies with and without a skill, quoted exactly with line numbers. Five pairs show a skill making a reply worse or changing little. Choosing them turned up a wrong chart annotation that the run notes had missed.
- The README in 47 languages, in `i18n/`. Claude translated each one from `i18n/SOURCE.md`, an English text with no counts or generated tables, so a translation does not go stale when an entry is added. No native speaker has checked one yet, and each says so at the top. The validator checks that every translation keeps the source's links, code blocks and credit line, and a new issue form takes corrections.
- The language guess now compares only the words a language does not share with English, so Slovenian *in* or Polish *to* no longer count as English. Czech, Slovenian and Lithuanian prose were guessed as English and Malay as Indonesian. Each README translation is now guessed as its own language, and no English file in the repository changed its guess.
- New area, Documentation: 12 entries on READMEs and developer docs, with three critical verdicts on templates that produce the generic README. The reading notes in `research/docs.md` list 13 patterns of generated docs, each named by at least two sources.
- New area, UI kits and design systems: the libraries agents build with, each judged on how far its defaults lead to the generic look. Entries there carry a new field, `make_it_yours`: the tokens or files to change first.
- Prose in a language other than English or Spanish now gets `writing-any`: only the checks that look the same in every language. Before, it got the English rules, and French prose was guessed as Spanish. The guess now compares the function words of English, Spanish and 26 other languages written in the Latin script. Chinese and Japanese text counts one word per character.
- The README is a quarter of its old length. Each area has its own page in `index/`, generated from the entries, and the scorer and the evals each have a page of their own for the details the README used to carry.
- A new area, Shipping and launch, with 12 entries: launch and production-readiness checklists for people and for agents.
- A seventh skill, `anti-slop-shipping`, distilled from them. It asks for access checks on the server, keys kept out of the browser, every state of every screen and the account flows past sign-up, lists apart the steps only the owner can take, and reports readiness as verified, missing or not checked.
- Six scorer rules for gaps one file can show: CORS open to every origin, a secret in a variable the browser can read, a live key in the code, debug mode on, internal errors sent to the client and an auth token in localStorage. Code files get them beside the code rules.
- A first run of the shipping skill, graded blind against a rubric written in advance. With the skill, every model call had a token cap and a timeout and every report kept verified apart from missing. Without it, none did. The replies were 41% longer.
- The README eval table adds a new area's first run beside the main run, where it used to drop the table.
- alibaba/open-code-review joined the code area, with a verdict that says it is a general reviewer.

## 0.2.0 (2026-12-08)

- The evals were repeated with three runs per prompt, 204 replies in all. The README table now gives the mean of the runs with the lowest and highest run, and `evals/run_evals.py` prints the same range.
- Four scorer rules that misfired on the eval replies were fixed: C009, W005, S004 and W004. Each gained should-not-match cases built from those replies, and the run was scored again. The notes on the run give both scorings.
- A rule with `"scored": false` is a notice: its hits are listed under the score and never count. The first one, W022, lists a gap left for the writer to fill, such as a fact in square brackets.
- The notes name two skill problems that the scorer cannot see: the slides skill swaps one default look for another, and the code skill drops error handling that one prompt needs. Each has an open issue.
- The code skill no longer bans logging and carrying on in every case. It bans the failure the caller never learns of. In a rerun, all three word-count scripts reported each unreadable file and exited with a failure status. A change to the slides skill was tried and not adopted, and the rerun notes give both results.
- `evals/run_evals.py` saves each reply's path relative to the run folder, and the notices for each reply.
- Every scorer rule was run over text written by people: 1.3 million words of manuals and 449,000 lines of library code. Sixteen rules that matched the wrong thing were narrowed, among them W004 and R003, which counted "Here is an example:" in manuals. No eval score changed. `scripts/false_positives.py` repeats the check on any folder.
- The validator now asks each rule for two sources, two examples each way, and an example for every alternative in its pattern. 114 alternatives had none and now have one. W018 gained its second source.
- The weekly refresh rebuilds the site as well as the README tables, and its pull request now shows the checks that `main` requires.
- An entry can record in `github_license` what GitHub reported when a maintainer read its license file. The weekly refresh no longer repeats the note for the 14 entries whose licenses were read by hand, and it raises the note again if GitHub's answer changes.
- A scorer rule can name an `ignore` pattern. W021, dash density, uses one to skip the dash that separates a term from its description in a list, a numbered section title or an empty table cell. Human files above 6 on writing fell from 44 to 11, and no eval score changed. `scripts/false_positives.py` now drops page navigation from HTML and reads a line break in the source as a space.
- `evals/blind_sheet.py` builds a blind comparison sheet from an eval run: each prompt with its two replies as A and B in a random order, one question, and a CSV of answers. A second command counts the answers against a key that raters never see. No comparison has been run yet.
- Six reply-style prompts now invite the habits the skill removes, and the reply-style area uses a neutral instruction that no longer forbids them. A three-run eval with them found apologies and praise at the start of every reply without the skill to two of the prompts, and none with it. R001 and R008 were widened to count those two openers.
- Three Spanish skills joined the index: Milevan/humanizer-es, madebydiego/humanizador and omelyanchuk2593/humanizer-es. With alvaromieres9/humanizer-es they are the four separate sources behind the Spanish writing rules.
- Item 14 of the slides skill takes fonts and colours from the brief, and keeps the tool's plain theme when the brief gives none. In three runs, no deck used the rust accent or a chosen title font, against 8 of 12 decks before. One deck had a slogan title, so the mean slides score rose from 0.0 to 0.25.
- A first set of 12 writing rules for Spanish, `writing-es`, built from the Spanish layers of four skills written separately. The scorer uses them for prose in Spanish when it guesses the area, and `--domain writing-es` picks them by hand. They ran over 890,000 words of Spanish licences, help pages and interface text. Six rules never fired, so that text says little about them, and the notes list what the others matched.
- The chart and slide rules ran over human work: the matplotlib 3.4 example gallery and 21 decks from before 2022. Four rules that matched the wrong thing were narrowed. V009 counted rotated text as rotated tick labels, V008 counted marker edges and outlines as heavy borders, V011 counted a grid on one axis, and S003 counted a TODO inside an HTML comment. No eval score changed.
- The Spanish rules ran over 60 featured articles from the Spanish Wikipedia, as they stood before 2022. Three rules were narrowed: E012 counted *revolucionario* in its political sense, E009 counted titles such as Yahoo! as exclamations, and E003 counted *la era moderna* in the middle of a sentence. No article scored above 3.
- The scorer runs as a GitHub Action, as a pre-commit hook and as the `slop-score` command after `pip install`. The README shows all three, and CI tests the action and the package on every pull request.

## 0.1.0 (2026-12-07)

First public version.

- Index of 137 repositories in ten areas: writing, code, interface design, charts and diagrams, slides, images, video, agent reply style, measurement and defences. Each entry has a summary, a verdict and the strongest evidence we found.
- Six skills, each under 800 words with its sources credited: code, writing, design, charts and diagrams, slides, and reply style.
- A scorer with 91 rules in six areas. Every rule carries its sources and its own test cases.
- An eval runner that compares output with and without a skill, and the results of a first run.
- An identity of its own: mark, palette and a generated site, described in `BRAND.md`.
- Reading notes for every area in `research/`.
