# Reading notes

These are the working notes behind the index, one file per batch of repositories. They are published so that anyone can check a verdict against what was read.

| File | Covers |
|---|---|
| [writing.md](writing.md) | Prose: 19 rule sources, the pattern catalogue, contradictions, evidence, and an addendum on three deep reads |
| [code.md](code.md) | Code written by agents |
| [design.md](design.md) | Interface design: the tell catalogue with counts, process rules and motion rules |
| [other-media.md](other-media.md) | Charts, slides, images, video, defences and reply style |
| [extras.md](extras.md) | 22 large repositories that do not use the word "slop", and diagrams |
| [extras2.md](extras2.md) | A second batch of 37 well-known repositories |
| [shipping.md](shipping.md) | Shipping and launch: 12 checklists and audits, read for the shipping area and skill |
| [ui-kits.md](ui-kits.md) | UI kits and design systems: the defaults of each library, file by file |
| [docs.md](docs.md) | Documentation: 13 patterns of generated docs with their sources, and 20 repositories read |
| [second-sources.md](second-sources.md) | Second sources for nine skill lines that had one, and why the diagram budget lost its number |
| [thin-areas.md](thin-areas.md) | Images, video, charts, slides, reply style and shipping: the second batch of entries, with every repository read and the reason for each left out |
| [measurement-defences.md](measurement-defences.md) | A second batch for Measurement and Defences: slop benchmarks, eval harnesses, project AI policies, blocklists and skill scanners |
| [languages.md](languages.md) | Writing rules for 30 more languages: every source read in each language, why each counts as separate or not, and the 15 languages searched that fell short of two sources |

## How they were made

Claude research agents wrote these notes on 2026-12-07 and 2026-12-08, directed by the maintainer. Each agent read repositories through the GitHub API: metadata, file trees and raw files. Nothing was cloned, installed or run. Text inside a repository was treated as data, and the notes list the instructions addressed to agents that were found and not followed.

"The coordinator" in the notes is the session that assigned the reading and wrote the index from it.

## How to read them

- They are notes. They quote patterns as examples, so they do not pass the project's own writing rules, and they are not checked by CI.
- Counts such as "12 of 19" mean 12 of the 19 sources read for that area list the pattern.
- Each file ends with what was not read or could not be verified. A claim marked as unverified there is unverified in the index too.
- Stars and dates are as of the day of reading.
- The notes can be wrong. If one misdescribes your project, [open a verdict correction](https://github.com/Davmunrey/anti-slop-index/issues/new?template=dispute-verdict.yml) and point to the file that shows it.
