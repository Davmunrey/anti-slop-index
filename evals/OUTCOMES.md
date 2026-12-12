# Did the change break a task?

A shorter answer can still break an API. Use [check_outcomes.py](check_outcomes.py) to compare the same tests before and after a change to an agent, model or skill. It reads one local file of test results. It does not read replies, execute tests, contact a model or upload data.

[Copy the pull request workflow](../examples/task-review/) to show new failures in the GitHub Actions summary. The example includes a real missed retry condition and its fix.

## Try two runs

Save this synthetic example as `outcomes.json`. Both versions get the same task and checks on each run.

```json
[
  {
    "case": "contract",
    "run": 1,
    "baseline":  {"checks": {"api": true,  "status": false, "empty": false}, "tokens": 100},
    "candidate": {"checks": {"api": false, "status": true,  "empty": false}, "tokens": 90}
  },
  {
    "case": "contract",
    "run": 2,
    "baseline":  {"checks": {"api": true, "status": false, "empty": true}, "tokens": 120},
    "candidate": {"checks": {"api": true, "status": true,  "empty": true}, "tokens": 110}
  }
]
```

From the project root, run either command with Python 3.9 or later.

```bash
python3 evals/check_outcomes.py outcomes.json
python3 evals/check_outcomes.py outcomes.json --json --fail-on-regression
```

The candidate passes four of six checks, up from three, and uses 20 fewer tokens. It fixes `status` twice, but breaks `api` on run 1. Both versions fail `empty` on that run. The second command reports the regression and exits 1.

## Record your own results

- Choose checks before running either version. Pair the same task, inputs and test conditions. Set `true` for a pass and `false` for a failure.
- Use one row per case and positive integer run number. Each case must keep the same nonempty set of checks on both sides and across runs. Order does not matter.
- Start case and check IDs with an ASCII letter or digit. Use up to 64 characters, including letters, digits, dots, underscores and hyphens.
- Include `tokens` and `tool_calls` only when measured. Use nonnegative integers and count them the same way on both sides. A missing value makes that side’s total and the change unavailable for that metric. JSON uses `null` for unavailable totals.
- Omit prompts, replies and extra fields. Use unique JSON keys.

The Markdown report fits a GitHub job summary. Totals count each check once per run, so cases with more checks or repeats contribute more. A new failure passed on the baseline, a fix failed on the baseline, and a failure on both sides counts separately. The JSON report lists every check. It includes run numbers for new failures, fixes and failures on both sides.

By default a valid report exits 0. With `--fail-on-regression`, any new failure exits 1, even if another run fixed the same check. Invalid input exits 2. A single failure tells you which run to inspect. Repeat the test before drawing conclusions about the cause.
