# The index

Repositories that help an agent avoid generic output, grouped by area. Each one was read before it was listed, and each has a verdict of one or two sentences on what it does well and where it falls short. The verdicts are ours and can be blunt. If one is wrong, [report it](https://github.com/Davmunrey/anti-slop-index/issues/new?template=dispute-verdict.yml).

[Choose a library by task](LIBRARIES.md) · [Back to the project](../README.md)

## How to read an entry

- Each area page groups its entries under **Read first**, **Worth knowing** and **For a narrow case**. Entries written for another language come last.
- **Kind** says what you get: a skill, a pack of skills, a rules file, a linter, a scanner, a list and so on.
- **Evidence** is the strongest proof we found that it works. `evals` means a comparison with and without it, `benchmark` a published test set, `tests` tests of its own scripts, and `examples` sample output. An entry with no evidence line has none that we found.
- **Stars** measure reach. Read the verdict first. We keep the original catalog for research and refresh every repository. Projects without a known count or below the threshold stay out of recommendations. Web references appear separately on area pages.
- **To make it yours**, on UI kits and design systems, names the tokens or files to change first, so the kit stops looking like its defaults.

<!-- areas:start -->

212 entries from 209 repositories in 13 areas. Each repository had at least 500 GitHub stars at its last check. Latest check on 2026-12-14.

| Area | Entries | What it covers |
|---|---|---|
| [Writing](writing.md) | 21 | Prose that reads as machine-written: stock vocabulary, formula sentences, inflated significance, chat filler. |
| [Documentation](docs.md) | 10 | READMEs and guides that read as generated: a wall of badges, emoji on every heading, a features list with no example, and pages that describe the code instead of the reader's task. |
| [Code](code.md) | 13 | Agent-written code that is larger than the task: speculative abstractions, swallowed errors, comments that restate the line, tests that assert nothing. |
| [Interface design](design.md) | 29 | Sites and apps with the default generated look: the same gradients, fonts, card grids and motion on every page. |
| [UI kits and design systems](ui-kits.md) | 63 | The component libraries, CSS frameworks, design systems, icon sets and typefaces agents build with. Most look generic only because nobody changes the defaults, so each verdict names the defaults to change. |
| [Shipping and launch](shipping.md) | 18 | Apps an agent calls finished before they are: routes that never check who is asking, keys in the browser bundle, screens with no error state, backups nobody restored, and readiness claimed without proof. |
| [Charts and diagrams](dataviz.md) | 12 | Charts left on library defaults or crowded with decoration, and diagrams that are identical boxes joined by glowing arrows. |
| [Slides](slides.md) | 7 | Decks made of bullet walls, topic titles and stock layouts. |
| [Images](images.md) | 3 | Generated images with the familiar sheen, and field guides for spotting them. |
| [Video and motion](video.md) | 9 | Generated video and motion graphics, and skills that give them direction. |
| [Agent reply style](chat-style.md) | 8 | Prompts and output styles that make an agent's replies short and direct. |
| [Measurement](measurement.md) | 5 | Tools that count slop: over-represented phrases, scores, samplers and benchmarks. Use them to check whether a rule changes anything. |
| [Defences](defences.md) | 14 | For people on the receiving end: triage for low-effort pull requests, blocklists and filters. |

## Best known

The 20 most-starred repositories in the index, with our verdict on each. Stars measure reach. In our reading they did not track how well the rules work, so read the verdict before the number. UI kits are left out: they are what agents build with, and their stars say nothing about generic output. So are the AI policies of projects such as LLVM and the Linux kernel, whose stars are the project's.

| Repository | Area | Stars | Our verdict |
|---|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) | [Code](code.md) | 337.9k | Not an anti-slop project as a whole. Listed for that one 580-word skill, the clearest statement of the rule. |
| **[multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills)** | [Code](code.md) | 241.2k | The most copied text in this area. Unmeasured, has no license file, and its error-handling line has no exception for trust boundaries. |
| **[DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail)** | [Code](code.md) | 213.2k | Short, and the only rules file here with an A/B benchmark: about half the code at the same correctness, by the author's own runs. |
| **[anthropics/skills](https://github.com/anthropics/skills)** | [Interface design](design.md), [Documentation](docs.md), [Slides](slides.md) | 208.1k | The leanest baseline. Names five default looks to avoid, its own vendor's cream and terracotta among them. No detector and no evals. (only `frontend-design`) |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | [Interface design](design.md) | 163.8k | Good accessibility checklist. As an anti-slop source it works against the goal: it picks a look by category, and its data returns glass for SaaS and purple for AI products. |
| [garrytan/gstack](https://github.com/garrytan/gstack) | [Code](code.md) | 144.0k | Huge and opinionated as a whole. The gate-integrity file is the best catalogue of its kind we read, and its notes warn against gaming the scanner's score. (only `review`) |
| **[Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill)** | [Interface design](design.md) | 129.3k | Best mechanism for variety and the best file on copy tells. Also the heaviest load here, with about 65,000 words of references and house rules that form their own template. |
| **[JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman)** | [Agent reply style](chat-style.md) | 126.8k | Good core rules and candid numbers: 3% less output than a plain request to be concise, and about no change in total cost. Only the 740-word skill matters here. |
| **[pbakaus/impeccable](https://github.com/pbakaus/impeccable)** | [Interface design](design.md) | 126.5k | The most engineered source, and the only one that enforces a size budget on its own context. Its launcher fetches a binary on first run. |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | [Code](code.md), [Shipping and launch](shipping.md) | 124.8k | Listed for this file and two siblings that target agent shortcuts directly. Behavioural eval cases are defined, with no published results. (only `constraint-driven-development`) |
| [nexu-io/open-design](https://github.com/nexu-io/open-design) | [Interface design](design.md) | 112.2k | A product first. This one file is relevant, and it is adapted from referodesign/refero_skill. Several bundled skills come from repositories listed elsewhere here. (only `craft`) |
| [tt-a1i/archify](https://github.com/tt-a1i/archify) | [Charts and diagrams](dataviz.md) | 110.3k | Strong validation. Its default look, dark with cyan and one monospace font throughout, is what two other entries list as the main tell of a generated diagram. |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | [Video and motion](video.md) | 104.0k | A generator first. Sharp on two points others miss: a ban only moves the model to its next default, and a score out of 10 finds nothing to fix. (only `hyperframes`) |
| [microsoft/playwright](https://github.com/microsoft/playwright) | [Shipping and launch](shipping.md) | 102.5k | Tab through a generated form and pair toBeFocused() with toBeInViewport() on the submit button, since toBeVisible() can pass even when the button is entirely offscreen. |
| [mermaid-js/mermaid](https://github.com/mermaid-js/mermaid) | [Charts and diagrams](dataviz.md) | 91.5k | Use accTitle to name the decision and accDescr to explain where each branch leads, including the path taken when a step fails. |
| [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | [Shipping and launch](shipping.md) | 87.6k | Strong at cutting false findings, with tested validators. It needs parallel sub-agents and an OS sandbox, says one run finds about half of what repeats find, and won't count a lone missing rate limit. |
| **[cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design)** | [Charts and diagrams](dataviz.md) | 82.1k | The only source we read that names the tells of generated diagrams and checks connectors by script. No blind evals. |
| **[blader/humanizer](https://github.com/blader/humanizer)** | [Writing](writing.md) | 80.7k | The reference list, at about 5,400 words. No evals of its own, and in two third-party tests it changed facts more often than rivals built to preserve them. |
| [thedaviddias/Front-End-Checklist](https://github.com/thedaviddias/Front-End-Checklist) | [Shipping and launch](shipping.md) | 75.0k | Broad and ranked by priority, from security headers to privacy notices and share images. Some rules overlap, such as four on compressing images, and the MCP server is hosted by the author. |
| **[Nutlope/hallmark](https://github.com/Nutlope/hallmark)** | [Interface design](design.md) | 70.3k | The best-evidenced design skill. Its own eval shows a ban list alone doing far worse than bans plus process. Made by Together AI, which it promotes. |

Where an entry is one folder or file of a larger repository, the count is for the whole repository and the verdict is for that part.

<!-- areas:end -->

## How entries are chosen

Claude agents did the reading in December 2026, directed by the maintainer. They read each repository's main files through the GitHub API and cloned and ran nothing. Their notes are in [research/](../research/), and each file ends with a list of what was not read or could not be checked.

Some things are left out on purpose:

- Tools built to get past AI detectors, plagiarism checkers or watermarks. Writing well and hiding authorship are different goals.
- Copies and re-uploads, while the original exists.
- Large general collections and feature guides with nothing on output quality, however many stars they have.
- General-purpose linters, although they catch a large share of code slop. Turn on the linter and type checker your language already has before reaching for anything here.

The reading notes name what we found and dropped, and why.

## Add or correct an entry

Each entry is one JSON file in the area's folder. [CONTRIBUTING.md](../CONTRIBUTING.md) explains how to add one, and the area pages are rebuilt from those files by `scripts/build_index.py`.
