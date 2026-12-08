# Documentation: reading notes

Notes behind the Documentation area, written on 2026-12-08. A research agent searched GitHub for guides, skills, templates and tools about READMEs and developer docs, and read 20 repositories through the GitHub API. Nothing was cloned or run. Twelve are listed. The other eight are below with the reason they were left out.

Three files addressed agents directly and were read as data, not followed: `SKILL.md` in anivar/developer-docs-framework tells the agent to trust its rules over its training, awesome-readme has a `.github/copilot-instructions.md` policy, and agents.md has its own `AGENTS.md` for agents working on that site.

What could not be read: hackergrrl/art-of-readme and noffle/art-of-readme both return 404. tommy0103/better-readme-skill carries what it calls an archived copy of that text, with no licence stated for the copy. The errata-ai repositories now resolve to vale-cli. vale-cli/write-good and vale-cli/proselint were read at rule-list level only.

## Patterns of generated documentation

Each pattern below is named as a problem by at least two of the sources read for this area. "Shown by" lists sources whose defaults produce the pattern. File paths are inside each repository.

### Same outline for every project

The README or docs set follows a stock section list, or empty sections are created before there is content.

- evildmp/diataxis-documentation-framework: `source/how-to-use-diataxis.rst` says not to create empty tutorial, how-to, reference and explanation sections.
- anivar/developer-docs-framework: `references/anti-patterns.md`, "The Empty Scaffold".
- mblode/agent-skills: `skills/ghostwriter/references/readme.md` greps for Installation, Getting Started, Tech Stack, Development and Contributing headings; `SKILL.md` says an unneeded template section is deleted, not filled.
- NateBJones-Projects/developer-documentation-skill: `SKILL.md` says to create only the pages the reader needs.
- Shown by: othneildrew/Best-README-Template (`BLANK_README.md`, 12 fixed sections), eli64s/readme-ai (`templates.toml`), github/awesome-copilot (`skills/readme-blueprint-generator/SKILL.md`, 11 fixed sections), RichardLitt/standard-readme (fixed order by design).

### Badge wall

Rows of status and social badges that tell a reader nothing they need.

- tommy0103/better-readme-skill: the archived Art of README copy (`references/art-of-readme.md`) says to judge each badge by its value to a reader.
- RichardLitt/standard-readme: `README.md` advises against too many badges.
- mblode/agent-skills: `references/readme.md` allows badges only for registry packages, at most version and licence, never CI, stars or downloads.
- Shown by: othneildrew/Best-README-Template (14 badges in `BLANK_README.md`), eli64s/readme-ai (`config.toml` stats block of six badges), matiassingers/awesome-readme (60 of 111 entries praise badges).

### Emoji on headings and bullets

- mblode/agent-skills: `references/tells.md` lists emoji on headings or bullets as a formatting tell; `references/readme.md` defaults to no emoji.
- github/awesome-copilot: `skills/create-readme/SKILL.md` says not to overuse emojis.
- 0xelitesystem/readme-slop-checker: flags emoji in body text, but allows heading emoji if intentional.
- Shown by: eli64s/readme-ai (`prompts.toml` emoji on every features-table row and every "Why X?" bullet; 32 emoji theme packs in `emojis.yaml`).

### The page never says what the thing is for

Install steps or feature lists come before one plain line on what the project does and for whom.

- google/styleguide: `docguide/READMEs.md` (what is in the package and what it is for) and `docguide/style.md` (a 1-3 sentence introduction for a newcomer).
- RichardLitt/standard-readme: `spec.md` requires a short description under 120 characters.
- tommy0103/better-readme-skill: `SKILL.md` puts name and one-liner first so a reader can leave within 30 seconds.
- mblode/agent-skills: `references/readme.md` asks for a tagline that says what it does.
- NateBJones-Projects/developer-documentation-skill: `references/documentation-types.md` starts a README with what the project is.

### Features without an example

Capabilities are listed or described, but nothing shows the thing running.

- anivar/developer-docs-framework: `rules/write-show-dont-tell.md` and "The Abstract Description" in `references/anti-patterns.md`.
- RichardLitt/standard-readme: `spec.md` requires a code block in Usage.
- evildmp/diataxis-documentation-framework: `source/reference.rst`, "Provide examples".
- mblode/agent-skills: `references/readme.md` asks for a quickstart that produces visible output, with real values.
- NateBJones-Projects/developer-documentation-skill: `SKILL.md` asks for minimal, runnable examples.
- Shown by: eli64s/readme-ai (`prompts.toml` features table of short points, no examples), othneildrew/Best-README-Template (Usage is a placeholder sentence).

### Docs that describe the code, not the reader's task

Pages mirror files, classes or endpoints, or narrate the interface, instead of starting from what the reader wants to do.

- evildmp/diataxis-documentation-framework: `source/how-to-guides.rst` says how-to guides are written from the user's side, not the machinery's.
- anivar/developer-docs-framework: `rules/write-outcomes-not-features.md`, plus "The Feature Mirror" and "The UI Narrator".
- NateBJones-Projects/developer-documentation-skill: `SKILL.md` organises reference by the public interface, not the source file layout.
- Shown by: eli64s/readme-ai (`prompts.toml` writes 50-70 words on every source file for a Project Index).

### Maintainer material in the user's README

Build pipelines, coding standards and release steps sit in the page meant for people deciding whether to use the project.

- tommy0103/better-readme-skill: `SKILL.md` calls audience mixing the most common failure.
- mblode/agent-skills: `references/readme.md` moves this material to CONTRIBUTING.md or AGENTS.md.
- agentsmd/agents.md: `components/WhySection.tsx` keeps agent build and test notes out of the human README.
- github/awesome-copilot: `skills/create-readme/SKILL.md` leaves out LICENSE and CONTRIBUTING sections.
- Contested: NateBJones-Projects/developer-documentation-skill lists development and test commands as README content.
- Shown by: github/awesome-copilot (`readme-blueprint-generator` adds Coding Standards and Development Workflow sections).

### Several kinds of document on one page

Tutorial, how-to, reference and explanation mixed in one page.

- evildmp/diataxis-documentation-framework: the whole framework.
- anivar/developer-docs-framework: "The Kitchen Sink Page".
- mblode/agent-skills: `references/docs.md`, one type per file.
- NateBJones-Projects/developer-documentation-skill: `SKILL.md`, separate learning, task, explanation and reference content.

### Claims the code does not support

Invented features, origin stories or "it works" statements nobody checked.

- NateBJones-Projects/developer-documentation-skill: `SKILL.md`, do not document a proposal as implemented or call an untested procedure working.
- tommy0103/better-readme-skill: `SKILL.md`, re-verify every carried-forward claim against the code.
- mblode/agent-skills: `SKILL.md`, never invent a "why I built this".
- anivar/developer-docs-framework: `rules/style-code-examples-must-work.md` (rule summary in `SKILL.md`) and "The Broken Example".
- google/styleguide: `docguide/best_practices.md`, update docs with the code and delete dead docs.

### Marketing voice in docs

- NateBJones-Projects/developer-documentation-skill: `references/writing-standard.md`, remove promotional claims and exaggerated benefits.
- anivar/developer-docs-framework: "The Feature Announcement".
- mblode/agent-skills: `references/docs.md`, no superlatives, "simply" or "easy".
- vale-cli/Google: `Google/ExcessiveClaims.yml` flags best, simplest, fastest.
- Shown by: eli64s/readme-ai (tagline tone "10x Tech Leader who drives innovation").

### Too many callouts

- anivar/developer-docs-framework: "The Admonition Avalanche", 2-3 per page at most.
- mblode/agent-skills: `references/readme.md`, one NOTE at most.
- NateBJones-Projects/developer-documentation-skill: `references/writing-standard.md`, "Use notes and warnings carefully".

### Repeating the same fact

- google/styleguide: `docguide/best_practices.md`, "Duplication is Evil".
- tommy0103/better-readme-skill: `SKILL.md`, one home per fact.
- NateBJones-Projects/developer-documentation-skill: `SKILL.md`, one maintained procedure, linked from elsewhere.
- mblode/agent-skills: `references/docs.md`, link to an existing explanation instead of repeating it; a summary that repeats the intro is cut.

### HTML layout in Markdown

Centred HTML headers, back-to-top links and other presentation markup.

- google/styleguide: `docguide/style.md`, strongly prefer Markdown to HTML; `docguide/philosophy.md`, content and presentation should not mingle.
- mblode/agent-skills: `references/docs.md`, Markdown, not raw HTML (its README reference still documents centred-div headers).
- Shown by: othneildrew/Best-README-Template (10 back-to-top links), eli64s/readme-ai (`templates.toml`).

### Points where the sources disagree

- Badges: better-readme keeps them if the author likes them; ghostwriter allows two, and only for registry packages.
- Tables: better-readme compresses detail into tables; Google's `style.md` warns against tables for data that fits a list.
- Tutorial openers: Diataxis suggests "In this tutorial, we will..."; developer-docs-framework lists "you will learn" as an anti-pattern. They differ on "build" versus "learn", not on stating the goal.

## Repositories read

### evildmp/diataxis-documentation-framework

field-guide, core. License: CC-BY-SA-4.0. 1,293 stars, last push 2026-10-14.

Files read: README.rst (18 lines); LICENSE.rst (182 lines, header only); source/start-here.rst (203 lines, about 1,400 words); source/compass.rst (77 lines, about 420 words); source/how-to-guides.rst (176 lines, about 1,850 words); source/reference.rst (136 lines, about 920 words); source/tutorials.rst (257 lines, about 2,760 words; principles and headings); source/how-to-use-diataxis.rst (125 lines, about 1,180 words); source/quality.rst (259 lines, headings only).

- LICENSE.rst is CC BY-SA 4.0; the GitHub API reports NOASSERTION.
- source/start-here.rst defines four kinds of documentation: tutorials, how-to guides, reference and explanation, each for a different need.
- source/compass.rst reduces classification to two questions: action or cognition, and acquisition or application.
- source/how-to-guides.rst says a how-to guide is written from the user's point of view, not the machinery's, and that steps like pressing a Deploy button are not guidance.
- source/how-to-use-diataxis.rst tells authors not to create empty tutorial, how-to, reference and explanation sections before there is content to put in them.
- source/reference.rst asks reference to describe only, follow the product's structure, use standard patterns and include usage examples.
- source/tutorials.rst says to minimise explanation and leave out options and alternatives in a tutorial.
- No file read mentions READMEs, badges or emoji.

### NateBJones-Projects/developer-documentation-skill

skill, core. License: CC-BY-4.0 AND MIT. 88 stars, last push 2026-08-19.

Files read: SKILL.md (114 lines, 986 words); references/writing-standard.md (106 lines, 797 words); references/documentation-types.md (188 lines, 941 words; headings, Overview and README sections); scripts/validate_docs.py (241 lines; checks and messages); tests/test_validate_docs.py (84 lines; test names); LICENSE (48 lines); ATTRIBUTION.md (7 lines); .github/workflows/test.yml (last steps).

- SKILL.md: create only the pages the reader needs; do not turn every request into a full documentation site.
- SKILL.md: separate current behaviour from proposed behaviour, and never say an install, deployment or migration works unless that boundary was tested.
- SKILL.md: organise reference around the public interface, not the source file layout.
- references/writing-standard.md: remove promotional claims, conversational filler, exaggerated benefits and claims the source cannot support; use sentence-case headings.
- references/documentation-types.md: a README holds the smallest useful set, starting with what the project is; unlike better-readme and ghostwriter, it counts development and test commands as README content.
- scripts/validate_docs.py flags a missing or repeated level-one heading, unclosed code fences, broken local links and fragments, and images without alt text.
- tests/test_validate_docs.py has 4 tests; .github/workflows/test.yml runs the validator over the repo's own docs and then the tests.
- LICENSE: documentation is CC BY 4.0, scripts are MIT; the GitHub API reports NOASSERTION. ATTRIBUTION.md credits adapted Google style guide material.
- No file read mentions badges or emoji.

### mblode/agent-skills (skills/ghostwriter)

skill, core. License: MIT. 242 stars, last push 2026-12-08.

Files read: skills/ghostwriter/SKILL.md (80 lines, 1,705 words); skills/ghostwriter/references/readme.md (47 lines, 728 words); skills/ghostwriter/references/docs.md (31 lines, 725 words); skills/ghostwriter/references/tells.md (80 lines, 1,752 words; first 35 lines); skills/ghostwriter/evals/evals.json (289 lines; list of 19 scenarios, README cases 4 and 10 in full); LICENSE.md (header).

- references/readme.md: the outline is header, an optional Demo, Install, Quickstart, one or two capability sections and License; build, release and coding-standards material moves to CONTRIBUTING.md or AGENTS.md.
- references/readme.md: badges only when the package is on a registry, at most version and licence, never CI, stars or downloads.
- references/readme.md: a grep check flags Installation, Getting Started, Tech Stack, Development and Contributing headings and leftover TODO or {{ placeholders.
- references/docs.md: one Diataxis type per file; an Overview that lists the headings, a summary that repeats the intro, or an empty Prerequisites heading is cut, not filled.
- references/tells.md lists emoji on headings or bullets, Title Case headings and bold-label bullets as formatting tells.
- SKILL.md: a template section the piece does not need is deleted, not filled; an invented 'why I built this' is named as the first thing users correct.
- evals/evals.json has 19 scenarios; ids 4 and 10 are READMEs, with assertions such as no Contributing, Development, Tech Stack or Workspaces section.
- Inconsistency: tells.md calls bold-label bullets a tell, while readme.md prescribes '- **Name:** what it does.' bullets.
- LICENSE.md is MIT. scripts/discriminate.py was not read.

### google/styleguide (docguide)

field-guide, notable. License: CC-BY-3.0. 39,921 stars, last push 2026-12-07.

Files read: docguide/README.md (10 lines); docguide/READMEs.md (55 lines, 280 words); docguide/best_practices.md (136 lines, 924 words); docguide/philosophy.md (71 lines, 383 words); docguide/style.md (1,042 lines, 3,933 words; layout, headings, links, images, tables, HTML sections); LICENSE (header).

- docguide/READMEs.md: a package README says what is in it and what it is for, who to contact, whether it is deprecated, how to use it, and where the docs are.
- docguide/best_practices.md: minimum viable documentation, change docs in the same change as the code, delete dead docs, and link instead of duplicating.
- docguide/philosophy.md: content and presentation should not mingle; brief and utilitarian beats long and exhaustive.
- docguide/style.md: strongly prefer Markdown to HTML; use tables only for real two-dimensional data; use images sparingly; link text names the target; heading names are unique.
- docguide/style.md: a document opens with a 1-3 sentence introduction that tells a newcomer what the thing is and why they would use it.
- LICENSE is CC BY 3.0; the GitHub API reports NOASSERTION. The rest of the repository is code style guides.
- No file in docguide mentions badges or emoji.

### anivar/developer-docs-framework

skill, notable. License: MIT. 20 stars, last push 2026-11-22.

Files read: SKILL.md (289 lines, 2,389 words; first 120 lines in full); references/anti-patterns.md (141 lines, 1,497 words); rules/write-outcomes-not-features.md (63 lines, 239 words); rules/style-minimize-admonitions.md (46 lines, 231 words; summary line); rules/write-show-dont-tell.md (59 lines, 219 words; summary line); AGENTS.md (2,646 lines, 14,616 words; opening only); evals/trigger-queries.json (66 lines); LICENSE (header).

- SKILL.md groups 27 rules by prefix: write, style, arch, dx, audit, gov and partner.
- references/anti-patterns.md names 35 anti-patterns in six groups, including Empty Scaffold, Kitchen Sink Page, Feature Mirror, Abstract Description, UI Narrator and Admonition Avalanche.
- rules/write-outcomes-not-features.md contrasts an endpoint-by-endpoint page with a page titled by the reader's goal; its claim that outcome docs convert better has no source.
- SKILL.md caps callouts at 2-3 per page (style-minimize-admonitions) and asks for a concrete example for every concept (write-show-dont-tell).
- SKILL.md opens by telling the agent to trust its rule files over its training data; noted as data, not followed.
- AGENTS.md is a 14,616-word concatenation of the skill and its rules.
- evals/trigger-queries.json holds should-trigger cases only; there are no output evals.
- No file read mentions badges or emoji. LICENSE is MIT; the GitHub API reports NOASSERTION.

### tommy0103/better-readme-skill

skill, notable. License: MIT. 33 stars, last push 2026-10-08.

Files read: README.md (57 lines, 324 words); skills/better-readme/SKILL.md (126 lines, 1,115 words); skills/better-readme/references/art-of-readme.md (404 lines, 2,663 words; opening and badge advice); LICENSE (21 lines).

- SKILL.md: the funnel is name, one-liner, usage, install, API, caveats, contributing, licence; a reader deciding 'not for me' within 30 seconds counts as success.
- SKILL.md lists failure modes: audience mixing, funnel collapse, duplication, one-tool framing, staleness and unlinked API docs; it calls audience mixing the most common.
- SKILL.md: re-verify every carried-forward claim against the code; move maintainer content to CONTRIBUTING or docs/ and leave a link.
- SKILL.md: decorative elements the author likes, such as badges and star-history charts, stay unless the author agrees to remove them.
- references/art-of-readme.md says it is a verbatim copy kept because the upstream repository is offline; it advises judging each badge by the value it gives a reader.
- The seed hackergrrl/art-of-readme (and noffle/art-of-readme) returns 404 from the GitHub API, which matches this repo's note.
- The repository LICENSE is MIT; the archived Art of README text states no licence of its own.
- No evals or tests.

### RichardLitt/standard-readme

rules-file, notable. License: MIT. 6,406 stars, last push 2026-09-29.

Files read: spec.md (241 lines, 1,418 words); README.md (128 lines, 837 words); example-readmes/minimal-readme.md (about 20 lines).

- spec.md: sections in order Title, Banner, Badges, Short Description, Long Description, Table of Contents, Security, Background, Install, Usage, Extra Sections, API, Maintainers, Thanks, Contributing, License.
- spec.md: the short description is required, under 120 characters, and must match the package manager and GitHub descriptions.
- spec.md: Install and Usage each require a code block; a table of contents is required for READMEs of 100 lines or more.
- README.md advises against too many badges, and invites compliant projects to add its own badge (not required).
- README.md links the linter as work in progress (issue #5).
- example-readmes/minimal-readme.md is a skeleton with empty Install and Usage code blocks.

### anthropics/skills (skills/doc-coauthoring)

skill, notable. License: none. 205,840 stars, last push 2026-12-04.

Files read: skills/doc-coauthoring/SKILL.md (375 lines, 2,466 words); README.md (licence lines).

- SKILL.md: the stages are Context Gathering, Refinement and Structure, and Reader Testing.
- SKILL.md, stage 2: create the whole structure with placeholder text such as '[To be written]', then fill each section after 5-20 brainstormed options and user curation.
- SKILL.md: near completion, reread for 'slop' or generic filler and for whether every sentence carries weight.
- SKILL.md, stage 3: predict 5-10 reader questions and run them against a sub-agent that sees only the document.
- The folder has only SKILL.md and no LICENSE.txt, unlike skills/frontend-design; the repo README says many skills are Apache 2.0. The GitHub API reports no licence.

### vale-cli/vale

linter, notable. License: MIT. 6,489 stars, last push 2026-12-05.

Files read: README.md (180 lines, 1,000 words); internal/check/ (file list); internal/check/occurrence.go (146 lines, skimmed).

- README.md says Vale ships no opinions of its own and enforces a guide the team chooses.
- internal/check includes occurrence (minimum and maximum matches per scope), metric, script and capitalization checks, so per-document counts are possible.
- README.md opens with a centred HTML header and six status badges.
- The seed errata-ai/vale now resolves to vale-cli/vale; default branch v3.
- Already in the index on this engine: tbhb/vale-ai-tells (Writing).

### othneildrew/Best-README-Template

rules-file, notable. License: Unlicense. 16,508 stars, last push 2026-04-18.

Files read: BLANK_README.md (259 lines, 793 words); README.md (281 lines, 1,044 words; About section).

- BLANK_README.md has 8 H2 and 4 H3 sections in a fixed order: About The Project, Built With, Getting Started, Prerequisites, Installation, Usage, Roadmap, Contributing, Top contributors, License, Contact, Acknowledgments.
- BLANK_README.md: six for-the-badge badges at the top (contributors, forks, stars, issues, licence, LinkedIn) and eight framework badges under Built With (Next.js, React, Vue, Angular, Svelte, Laravel, Bootstrap, jQuery).
- BLANK_README.md: Usage is a placeholder sentence with no example; About tells the user to search and replace placeholder names; Roadmap lists Feature 1 to 3.
- BLANK_README.md: 10 'back to top' links and a centred HTML logo header.
- README.md says the author wanted it to be the last README template anyone needs.
- No template kind exists in the index; rules-file is the nearest.

### eli64s/readme-ai

tool, notable. License: MIT. 3,018 stars, last push 2026-11-11.

Files read: readmeai/config/settings/prompts.toml (269 lines, 1,868 words); readmeai/config/settings/config.toml (255 lines, 849 words); readmeai/config/settings/templates.toml (102 lines); readmeai/config/settings/themes/emojis.yaml (874 lines; theme list and default theme); readmeai/cli/options.py (213 lines; defaults); readmeai/ (file list).

- prompts.toml: features_table fixes 10 rows from Architecture to Scalability, each with an emoji, written as short points rather than sentences.
- prompts.toml: overview asks for a 'Why [name]?' section with 4-6 emoji-prefixed feature bullets, about 150 words.
- prompts.toml: the tagline has 8 words or fewer in a '10x Tech Leader who drives innovation' tone; file_summary writes 50-70 words per source file.
- config.toml: default model gpt-3.5-turbo; a stats block of six shields.io badges; roadmap placeholder Task 1 to 3.
- templates.toml: the default README is Table of Contents, Overview, Features, Project Structure, Project Index, Getting Started, Roadmap, Contributing, License.
- themes/emojis.yaml: 32 emoji theme packs for section headings; the default pack has none.
- cli/options.py: default logo is PURPLE; the default system message casts the model as a '10x Staff Software Engineering leader'.

### matiassingers/awesome-readme

list, niche. License: CC0-1.0. 21,824 stars, last push 2026-11-23.

Files read: readme.md (194 lines, 3,809 words); .github/copilot-instructions.md (first 20 lines).

- readme.md: the intro names images, screenshots and GIFs as elements of beautiful READMEs.
- readme.md has 102 README examples and 9 architecture examples; 60 entries mention badges, 54 logos, 44 a clear description, and 60 usage, examples or a demo.
- readme.md: the Tools section lists README generators and templates, Standard Readme among them.
- Licence is CC0 per readme.md; the GitHub API reports none.
- .github/copilot-instructions.md is a policy file addressed to Copilot integrations; read as data.

### agentsmd/agents.md

rules-file, niche. License: MIT. 25,914 stars, last push 2026-09-10.

Files read: README.md (49 lines, 323 words); AGENTS.md (43 lines, 292 words); components/WhySection.tsx (64 lines; text); components/HowToUseSection.tsx (66 lines; text).

- components/WhySection.tsx: READMEs are for humans; AGENTS.md holds build steps, tests and conventions that would clutter a README.
- components/HowToUseSection.tsx suggests sections for build and test commands, code style, testing and security.
- AGENTS.md addresses agents working on the site itself; read as data, not followed.

Left out: It is a format for instructions to agents, not guidance on documentation for readers. Its one docs point, keep the README for humans, is made better by better-readme and ghostwriter.

### vale-cli/Google

linter, niche. License: MIT. 97 stars, last push 2026-11-23.

Files read: README.md (about 40 lines); Google/Headings.yml (about 30 lines); Google/HeadingPunctuation.yml (13 lines); Google/Exclamation.yml (12 lines); Google/ExcessiveClaims.yml (about 15 lines); coverage/*.yml (10 files, counted).

- Google/Headings.yml enforces sentence-case headings as a warning.
- Google/ExcessiveClaims.yml flags best, simplest, fastest and guarantee(s) as suggestions.
- coverage/formatting.yml marks headings, lists, procedures, tables, images and paragraph-structure as not implemented; across coverage/ 26 topics are true and 41 false.
- README.md says the package is neither maintained nor endorsed by Google.
- The seed errata-ai/Google now resolves to vale-cli/Google.

Left out: Checks words and punctuation, not document shape, and its own coverage files mark the structure topics unimplemented. Better placed in Writing beside tbhb/vale-ai-tells.

### vale-cli/Microsoft

linter, niche. License: MIT. 113 stars, last push 2026-11-23.

Files read: Microsoft/ (file list, 47 rule files); coverage/*.yml (12 files, counted); coverage/procedures-instructions.yml (read).

- Rule files include Headings, HeadingAcronyms, HeadingColons, HeadingPunctuation, SentenceLength and Wordiness.
- coverage/: 143 topics true, 769 false; coverage/procedures-instructions.yml marks writing step-by-step instructions false.
- The seed errata-ai/Microsoft now resolves to vale-cli/Microsoft.

Left out: Same as the Google package: word-level checks with the structural topics unimplemented. Only the rule list and coverage files were read.

### vale-cli/write-good

linter, niche. License: MIT. 50 stars, last push 2026-12-05.

Files read: write-good/ (file list, 9 rule files); write-good/Weasel.yml (first 12 lines).

- Rules: Adverbs, Cliches, E-Prime, Illusions, Passive, So, ThereIs, TooWordy, Weasel.
- write-good/Weasel.yml says it is generated from write-good 1.0.8 by a script.

Left out: Word-level only. Read at rule-list level.

### vale-cli/proselint

linter, niche. License: BSD-3-Clause. 44 stars, last push 2026-11-23.

Files read: proselint/ (file list, 120 rule files); proselint/Hedging.yml (first 12 lines).

- proselint/Hedging.yml says it is generated from proselint 0.16.0 and sets level error.
- Rule names are all word or phrase families (Cliches, Hedging, Jargon, Redundancy, Spelling and so on).

Left out: Word-level only. Read at rule-list level.

### get-alex/alex

linter, niche. License: MIT. 5,111 stars, last push 2024-11-27.

Files read: readme.md (731 lines, 2,489 words; first 40 lines); index.js (144 lines; imports).

- index.js builds on retext-equality and retext-profanities through remark and rehype parsers.
- readme.md describes it as catching insensitive, inconsiderate writing, such as gendered pronouns.

Left out: Inclusive-language checks on words; nothing about the shape or content of documentation.

### 0xelitesystem/readme-slop-checker

tool, niche. License: MIT. 0 stars, last push 2026-12-03.

Files read: README.md (111 lines, 762 words); index.html (593 lines; embedded prompt and request code).

- index.html embeds a prompt with five categories: banned vocabulary, structural patterns, hedging, emoji clutter and exclamation overuse.
- index.html: code blocks, badges and commands are exempt; emoji in body text is a nit and heading emoji is allowed if intentional; bullet density over 50% of prose is flagged.
- index.html calls model claude-sonnet-4-6 directly from the browser.

Left out: Word-level checks the Writing area already covers; it skips the structural tells this area is about. Every run needs a paid API key, and there are no tests.

### github/awesome-copilot

skill-pack, niche. License: MIT. 41,949 stars, last push 2026-12-08.

Files read: skills/create-readme/SKILL.md (21 lines, 152 words); skills/documentation-writer/SKILL.md (45 lines, 378 words); skills/readme-blueprint-generator/SKILL.md (78 lines, 395 words); agents/se-technical-writer.agent.md (364 lines, 1,523 words; headings, templates and pitfalls); instructions/markdown.instructions.md (58 lines, 882 words); instructions/update-docs-on-code-change.instructions.md (549 lines, 2,326 words; headings only).

- skills/create-readme/SKILL.md opens with 'take a deep breath', models the README on four external READMEs, says not to overuse emojis, and drops LICENSE and CONTRIBUTING sections.
- skills/readme-blueprint-generator/SKILL.md fixes 11 sections, including Technology Stack, Project Architecture, Key Features, Coding Standards and Testing, and asks for badges where information exists.
- skills/documentation-writer/SKILL.md asks for document type, audience, goal and scope, and an approved outline before writing.
- agents/se-technical-writer.agent.md gives a fixed outline per content type, with a blog title placeholder 'Compelling Title That Promises Value'.
- instructions/markdown.instructions.md covers CommonMark syntax only.

Left out: Its docs files add nothing beyond Diataxis, and two of them hard-code the generic README outline. No single folder earns a listing. Only documentation-related files were read.

