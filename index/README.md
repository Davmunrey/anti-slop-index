# The index

Repositories that help an agent avoid generic output, grouped by area. Each one was read before it was listed, and each has a verdict of one or two sentences on what it does well and where it falls short. The verdicts are ours and can be blunt. If one is wrong, [report it](https://github.com/Davmunrey/anti-slop-index/issues/new?template=dispute-verdict.yml).

[Back to the project](../README.md)

## How to read an entry

- **Bold** entries are the ones to read first in their area. The others are worth knowing, and the last ones in a table serve a narrow case.
- **Kind** says what you get: a skill, a pack of skills, a rules file, a linter, a scanner, a list and so on.
- **Evidence** is the strongest proof we found that it works. `evals` means a comparison with and without it, `benchmark` a published test set, `tests` tests of its own scripts, and `examples` sample output. A blank cell means we found none.
- **Stars** measure reach, not quality. Read the verdict first.
- **To make it yours**, on UI kits and design systems, names the tokens or files to change first, so the kit stops looking like its defaults.

<!-- areas:start -->

191 entries in 13 areas. Star counts last refreshed 2026-12-08.

| Area | Entries | What it covers |
|---|---|---|
| [Writing](writing.md) | 38 | Prose that reads as machine-written: stock vocabulary, formula sentences, inflated significance, chat filler. |
| [Documentation](docs.md) | 12 | READMEs and guides that read as generated: a wall of badges, emoji on every heading, a features list with no example, and pages that describe the code instead of the reader's task. |
| [Code](code.md) | 19 | Agent-written code that is larger than the task: speculative abstractions, swallowed errors, comments that restate the line, tests that assert nothing. |
| [Interface design](design.md) | 34 | Sites and apps with the default generated look: the same gradients, fonts, card grids and motion on every page. |
| [UI kits and design systems](ui-kits.md) | 26 | The component libraries, CSS frameworks, design systems, icon sets and typefaces agents build with. Most look generic only because nobody changes the defaults, so each verdict names the defaults to change. |
| [Shipping and launch](shipping.md) | 12 | Apps an agent calls finished before they are: routes that never check who is asking, keys in the browser bundle, screens with no error state, backups nobody restored, and readiness claimed without proof. |
| [Charts and diagrams](dataviz.md) | 7 | Charts left on library defaults or crowded with decoration, and diagrams that are identical boxes joined by glowing arrows. |
| [Slides](slides.md) | 9 | Decks made of bullet walls, topic titles and stock layouts. |
| [Images](images.md) | 4 | Generated images with the familiar sheen, and field guides for spotting them. |
| [Video and motion](video.md) | 4 | Generated video and motion graphics, and skills that give them direction. |
| [Agent reply style](chat-style.md) | 9 | Prompts and output styles that make an agent's replies short and direct. |
| [Measurement](measurement.md) | 7 | Tools that count slop: over-represented phrases, scores, samplers and benchmarks. Use them to check whether a rule changes anything. |
| [Defences](defences.md) | 10 | For people on the receiving end: triage for low-effort pull requests, blocklists and filters. |

## Best known

The 20 most-starred repositories in the index, with our verdict on each. Stars measure reach. In our reading they did not track how well the rules work, so read the verdict before the number.

| Repository | Area | Stars | Our verdict |
|---|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) | [Code](code.md) | 334.6k | Not an anti-slop project as a whole. Listed for that one 580-word skill, the clearest statement of the rule. |
| **[multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills)** | [Code](code.md) | 239.3k | The most copied text in this area. Unmeasured, has no license file, and its error-handling line has no exception for trust boundaries. |
| **[DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail)** | [Code](code.md) | 206.8k | Short, and the only rules file here with an A/B benchmark: about half the code at the same correctness, by the author's own runs. |
| **[anthropics/skills](https://github.com/anthropics/skills)** | [Interface design](design.md), [Documentation](docs.md), [Slides](slides.md) | 205.6k | The leanest baseline. Names five default looks to avoid, its own vendor's cream and terracotta among them. No detector and no evals. (one folder) |
| **[twbs/bootstrap](https://github.com/twbs/bootstrap)** | [UI kits and design systems](ui-kits.md) | 175.2k | Plain and dated rather than AI-generic: #0d6efd blue, system fonts, 0.375rem radius, shadows and gradients off. The risk is the instantly familiar Bootstrap look, not purple glass. |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | [Interface design](design.md) | 160.7k | Good accessibility checklist. As an anti-slop source it works against the goal: it picks a look by category, and its data returns glass for SaaS and purple for AI products. |
| [garrytan/gstack](https://github.com/garrytan/gstack) | [Code](code.md) | 142.9k | Huge and opinionated as a whole. The gate-integrity file is the best catalogue of its kind we read, and its notes warn against gaming the scanner's score. (one folder) |
| **[shadcn-ui/ui](https://github.com/shadcn-ui/ui)** | [UI kits and design systems](ui-kits.md) | 130.3k | Its defaults are much of the generic look: Inter or Geist, a grey theme with a near-black primary, Lucide icons, rounded-xl cards. The default theme has no purple and no gradients. |
| **[Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill)** | [Interface design](design.md) | 126.9k | Best mechanism for variety and the best file on copy tells. Also the heaviest load here, with about 65,000 words of references and house rules that form their own template. |
| **[JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman)** | [Agent reply style](chat-style.md) | 125.5k | Good core rules and candid numbers: 3% less output than a plain request to be concise, and about no change in total cost. Only the 740-word skill matters here. |
| **[pbakaus/impeccable](https://github.com/pbakaus/impeccable)** | [Interface design](design.md) | 123.7k | The most engineered source, and the only one that enforces a size budget on its own context. Its launcher fetches a binary on first run. |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | [Code](code.md), [Shipping and launch](shipping.md) | 123.4k | Listed for this file and two siblings that target agent shortcuts directly. Behavioural eval cases are defined, with no published results. (one folder) |
| [nexu-io/open-design](https://github.com/nexu-io/open-design) | [Interface design](design.md) | 111.5k | A product first. This one file is relevant, and it is adapted from referodesign/refero_skill. Several bundled skills come from repositories listed elsewhere here. (one folder) |
| [tt-a1i/archify](https://github.com/tt-a1i/archify) | [Charts and diagrams](dataviz.md) | 105.7k | Strong validation. Its default look, dark with cyan and one monospace font throughout, is what two other entries list as the main tell of a generated diagram. |
| **[ant-design/ant-design](https://github.com/ant-design/ant-design)** | [UI kits and design systems](ui-kits.md) | 100.5k | Outside the AI look: system font stack, #1677ff blue, 6px radius, bordered cards with no shadow. The risk is the stock Ant admin look, dense and blue, which is just as recognisable. |
| **[mui/material-ui](https://github.com/mui/material-ui)** | [UI kits and design systems](ui-kits.md) | 99.5k | Avoids most AI tells: Roboto, 4px radius, blue #1976d2. The risk is the stock Material look instead, with uppercase buttons, ripples and layered shadows, plus a purple #9c27b0 secondary colour. |
| **[tailwindlabs/tailwindcss](https://github.com/tailwindlabs/tailwindcss)** | [UI kits and design systems](ui-kits.md) | 99.2k | Neutral by design: no brand colour, a system font, a flat reset. The generic look is a choice made from its palette: indigo or violet, slate or zinc, rounded-2xl, shadow-xl and backdrop-blur. |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | [Video and motion](video.md) | 97.2k | A generator first. Sharp on two points others miss: a ban only moves the model to its next default, and a score out of 10 finds nothing to fix. (one folder) |
| **[cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design)** | [Charts and diagrams](dataviz.md) | 80.5k | The only source we read that names the tells of generated diagrams and checks connectors by script. No blind evals. |
| **[blader/humanizer](https://github.com/blader/humanizer)** | [Writing](writing.md) | 78.1k | The reference list, at about 5,400 words. No evals of its own, and in two third-party tests it changed facts more often than rivals built to preserve them. |

Where an entry is one folder of a larger repository, the count is for the whole repository and the verdict is for the folder.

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
