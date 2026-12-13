# Count voluntary review trials

The [roadmap](README.md) sets three separate targets. We have no external observations yet. Run the first command for an empty scorecard. The second reads one local file you provide.

```sh
python3 evals/results/2026-12-13-review-roadmap/scorecard.py
python3 evals/results/2026-12-13-review-roadmap/scorecard.py /path/to/pilot.json
```

Ask participants before collecting results. Agree on the sample and follow-up date before starting. Keep the file outside the repository. Use a fresh random ID of 12 lowercase hexadecimal characters per change, pair, project, team, newcomer, contributor and report. Reuse an ID only as a reference to the same project, team or contributor. Omit names, addresses, repository identifiers, prices, code and prompts. Only share counts with permission.

Record every first observation, including failures. Keep one row per ID. An unfinished observation can be completed in place. Keep retries out of the sample. Never replace a failed result with a later success. The program can catch repeated IDs. It relies on the coordinator to check consent, independence and labels.

## File format

Use one UTF-8 JSON array up to 64 KiB. This fictional example leaves each trial pending.

```json
[
  {"kind":"change","id":"abc123ff1240","project":"abc123ff1241","label":"regression","outcome":"alarm"},
  {"kind":"project","id":"abc123ff1241","returned":true},
  {"kind":"decision","id":"abc123ff1242","team":"abc123ff1243","outcome":"right"},
  {"kind":"team","id":"abc123ff1243","returned":false},
  {"kind":"attempt","id":"abc123ff1244","outcome":"unaided","seconds":300},
  {"kind":"report","id":"abc123ff1245","author":"abc123ff1246","outcome":"replayed"}
]
```

### A. Verify business rules

Use ten unseen changes labeled `regression` and ten labeled `control` from at least three projects. A maintainer labels each change before the check. Use `alarm` for a finding on the rule under test, `clear` for a completed check without one, `skipped` for a rule the checker could not evaluate and `incomplete` for an unfinished check. A clear regression counts as a miss. An alarm on a control counts as a false alarm.

Record a `project` row for each project at follow-up. Set `returned` to true only for use on a second revision. Aim for eight detections, ten clear controls and two returning projects.

### B. Choose between proposals

Randomize proposal order for five distinct pairs at each of three teams. Count whole pairs only. Exclude individual pages. Have another reviewer mark each citation `right` or `wrong`. A missing citation on a finished decision counts as wrong. Use `incomplete` if either review or the assessment remains unfinished. Record one `team` row per team at follow-up. A return means another session after the trial. Aim for twelve correct citations in fifteen decisions and two returning teams.

### C. Try the tool and contribute

Observe ten newcomers trying the [offline check](../../../examples/maintenance/). Record elapsed seconds rounded up to a whole second from 1 to 86,400. Use `unaided` or `assisted` for a successful reproduction. Record the step where a user stopped as `setup`, `run` or `interpret`. Use `incomplete` for an unfinished observation. Aim for eight unaided successes within 300 seconds, including exactly 300.

Keep the first independent report from each contributor. Each report needs a distinct regression and clean control. Use `replayed` when the test reproduces the defect and the correction stays clear, `failed` when either result differs or `incomplete` while waiting for the check. Aim for two reproducible contributions.

## Read the output

Each trial has counts, minimum targets and its own status. A missing follow-up, an incomplete observation or a short sample leaves that trial `pending`. C needs at least two reports. A finished trial is `met` if it reaches every minimum and `missed` otherwise. These counts cannot establish how much time a team saves.

Exit 0 means the file was accepted. Exit 2 means the input was rejected. Duplicate records, extra fields and samples above the fixed quotas are rejected together with the rest of the file. The command writes only to the terminal and makes no network requests.
