## What this changes

<!-- Describe one change and its effect on a reader. Link the issue if there is one. -->
<!-- Keep the relevant sections below. Leave checks you did not run unticked and explain why. -->

<!-- python3 scripts/contribute.py --base main suggests checks for a committed branch. -->
<!-- For a verifier change, give the case ID, previous result, expected result and a clean control. -->
<!-- Never include private data. Use SECURITY.md for private disclosure. -->

## Checks

- [ ] I removed private drafts, personal details and credentials from examples, logs and attachments.
- [ ] `python3 scripts/validate.py` passed.
- [ ] `python3 -m unittest discover -s tests` passed.

<!-- For tooling or site changes, describe the behavior you tested and the result. List any checks you could not run. -->

## Maintainer review before merge

- [ ] The review covers the current head. I checked every changed path, including removals and files with limited checks.
- [ ] I reproduced each finding and verified the correction or recorded evidence for a false alarm.
- [ ] The latest review and CI passed. No unresolved threads or missing checks remain.

## Index entry

- [ ] I read the main files and listed the paths that support the summary, verdict and evidence level.
- [ ] I used my own words for the summary and any verdict I wrote. If I own the project, I disclosed that above and asked a maintainer to write the verdict.

## Scorer rule

- [ ] I linked two independent sources or supporting data.
- [ ] I added at least two examples each for `should_match` and `should_not_match`, covered every alternative and included a near miss written by a person.
- [ ] I checked human writing and described any false positives below.

## Skill

- [ ] The body fits the 800-word budget. I kept the credit line and listed two independent sources for each new instruction in `SOURCES.md`.
- [ ] I checked the replies against the original facts and instructions and described any losses below.

<!-- Say what you cut or merged. Name the model and area. Use the same model and prompts for both versions. -->
<!-- Run python3 evals/run_evals.py --domain writing --runs 3 for each version. Replace writing with your area. Paste both tables. -->

### Before

### After
