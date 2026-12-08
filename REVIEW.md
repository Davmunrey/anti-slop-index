# Review guide

How maintainers review a pull request here. Contributors can use it to check their own work first.

## Every pull request

- CI is green. `scripts/validate.py` covers the index, the rules, the skills, the generated files and our own writing.
- The change does one thing. A new entry and a rule change are two pull requests.
- No check was loosened to pass. Look at the diff of `scripts/validate.py`, the rule examples and the tests before anything else.

## An index entry

1. Open the repository and read the file an agent would load. Compare it with the summary.
2. Check the verdict against what you read. Each claim in it must be something you could point to in the repository: a file, a number, a missing licence.
3. Check the evidence field. `evals` and `benchmark` mean results are published, and defined cases without results count as `tests`. Marketing claims count as `none`.
4. Check that it is not a copy of an entry already listed, and not a detector-evasion tool.
5. If the author of the repository opened the pull request, they may write the summary. A maintainer writes the verdict.
6. `core` is assigned by maintainers only.

## A scorer rule

1. Two independent sources list the pattern, or the pull request links to data.
2. `should_not_match` includes a near miss written by a person.
3. Run the rule over this repository's own documents and over one long human-written text you trust. A rule that fires on ordinary prose needs an allowance or a narrower pattern.
4. The weight matches the support: 3 only for patterns that are close to proof, such as a leftover template marker.

## A skill change

1. The pull request includes eval tables from before and after the edit, from the same model, with three runs each.
2. The body is still under the budget, and the pull request says what was cut to make room.
3. The new line tells the model what to do. A bare prohibition needs a reason, because bans tend to trade one habit for the next.
4. `SOURCES.md` credits where the line came from.
5. Read the skill top to bottom as the model would. Reject anything that reads as an instruction to do something other than the task: fetching, running, contacting, or disregarding earlier instructions.

## A disputed verdict

Someone disagrees with what we wrote about their project. Treat it as a bug report.

1. Read the files they point to. If the verdict is wrong or out of date, fix it and thank them.
2. If the verdict is right and unwelcome, keep it, and make sure every claim in it is specific and checkable.
3. Never trade a softer verdict for a link, a star or a mention.

## Merging

Squash and merge. The commit title says what changed for a reader of the index, for example "Add owner/name to writing".
