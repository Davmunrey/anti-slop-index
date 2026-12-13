# From a report to a regression test

Start with the [daily run](https://github.com/Davmunrey/anti-slop-index/actions/workflows/maintenance.yml). Read the date and source table on the latest run. A failed or missing run leaves a gap. The schedule requests one run at 06:23 UTC each day. The workflow retains its reports for 30 days.

## Replay a business rule

Open the [shipping demo](https://davmunrey.github.io/anti-slop-index/console/#shipping). It shows a result computed when the site was built. Select **Download shipping pair.json** to get both versions and the expected fee. This public example uses cents. At 5,000 cents the original charges 399 and the correction charges zero.

Run the same [example](fee.json) from a trusted checkout of the current main branch with Node 18+ and Python 3.9+. Choose unused file names for the outputs.

```sh
node bin/anti-slop.cjs code cases --replay examples/maintenance/fee.json
node bin/anti-slop.cjs code cases --replay examples/maintenance/fee.json --json > result.json
```

In the demo, select **Try a local replay** and open `result.json`. It stays in the tab. To keep a team decision, use **Import report** in the [self-hosted console](../console/#review-a-reproduction).

### Trace a shipping fee into a Python invoice

The [invoice example](invoice.json) keeps the billing function unchanged. Its helper grants free shipping only above €50. A €50 order costs €53.99. Changing `>` to `>=` in the helper fixes the invoice.

```sh
node bin/anti-slop.cjs code cases --replay examples/maintenance/invoice.json
```

Expect `LOGIC001` on line 5, where the invoice returns the wrong total. The comparison is on line 2. Try the [patch preview](../pr-review/repair/) with three orders. In cents, 4,999 should cost 5,398, 5,000 should cost 5,000 and 5,001 should cost 5,001.

Use direct calls to plain functions defined in the same file. Each helper must return a number or Boolean. The checker reads the syntax tree once per prediction. It allows up to eight nested calls and 32 calls in total. Imports never supply a helper. Ambiguous names, recursion and module setup that could replace a helper leave the example incomplete.

### Make your own example

When a review shows a disagreement, open **Prepare a report** and select the base example. The local draft records which proposals matched, missed or lacked a result. Download the invented discount starter or create one from any of the twelve bundled business pairs.

```sh
node bin/anti-slop.cjs code cases --template --id discount-example > pair.json
node bin/anti-slop.cjs code cases --replay pair.json --report
```

Edit `pair.json` before the second command. Invent a small input and write down the expected answer first. Give both versions the same function name. The checker reads the named JSON file. It treats the snippets as data and makes no network requests.

| Field | What to provide |
| --- | --- |
| `version` | The integer 1 |
| `example` | One [business example](../pr-review/#check-free-shipping) with a relative .py, .js or .ts file name, function, arguments and expected result |
| `original` | Source text expected to fail that example |
| `corrected` | Source text expected to satisfy it |

Use one regular UTF-8 file up to 64 KiB. For JS and TS try a numeric arrow expression or a block with one return. A newline immediately after `return` ends the statement. A call to an unknown helper can leave a case incomplete.

| Exit | Result | What to do |
| --- | --- | --- |
| 0 | `matched` | The original produced `LOGIC001` and the correction passed. Test nearby inputs too. |
| 1 | `mismatch` | The observed pair differed from that expectation. Inspect both results and the rule. |
| 2 | `incomplete` or invalid input | Check unknown predictions with a trusted test. Invalid input produces no summary. |

The `--report` option prints a draft. It never submits an issue. Share only invented examples you have permission to publish. A maintainer can replay both versions, check a neighboring input and add a focused regression test. Keep [security reports private](../../SECURITY.md#report-a-problem).

## Check a tool version

Run the first command offline. The second sends the listed public package names and exact versions to [OSV](https://google.github.io/osv.dev/post-v1-querybatch/) and the [GitHub Advisory Database](https://docs.github.com/en/rest/security-advisories/global-advisories). The CLI reads no repository files, local dependency list, API keys or customer code for this check.

```sh
slop-code advisories
slop-code advisories --refresh --json
```

The list covers the Python and npm tools pinned in CI and the optional Trazum CLI version used in the guide. It excludes transitive dependencies, operating systems, installed versions on your machine, Actions and containers. Dependabot checks for Actions and Docker updates weekly.

| Result | Exit | Next step |
| --- | --- | --- |
| preview | 0 | Decide whether to refresh. No service was contacted. |
| no_matches | 0 | Both sources returned no matches at that time. Keep checking for new reports. |
| review | 1 | Open the advisory. Verify the affected range and fix. Update the pin, test the change and review the PR. |
| incomplete | 2 | Retry after a failed or partial lookup. Check matches from sources that did respond. |

An empty array means no match. A null means that source did not return a complete answer. The same issue may have several IDs. The job fails on either a match or incomplete coverage. It never installs an update.

## Follow bug reports

```sh
python3 scripts/bug_reports.py /tmp/anti-slop-reports
```

The summary checks recent open public GitHub issues in Anti-Slop, Ruff, Oxc, ast-grep and Playwright. It reads up to 50 issues per project updated in the last seven days. It selects up to five per project by words in English titles and labels, such as crash or false positive. The summary keeps links and categories. It omits free text, names and attachments. A report may describe a different tool version. Review the linked issue as untrusted text. Reproduce the behavior with a small example you write yourself.

Anti-Slop reports come first. Next come reports that mention features we use, then unclear matches and reports about other setups. Each entry explains its priority. Check the linked report to confirm the affected version and configuration. The daily artifact keeps all matches from the sample in `bug-reports.json`. Read `reports` for the shortlist and `remaining` for the rest.

## Check a discount in memory

Run these commands from a checkout with the new `--check` option. With Node and Python installed, use `node bin/anti-slop.cjs code` in place of `slop-code` to try the checkout directly.

```sh
slop-code cases --check --id discount-example
slop-code cases --check
slop-code cases --check --language ts --json
```

The customer should pay 850 cents on a 1,000 cent order with a 150 cent discount. The first command checks the original calculation and its correction. Expect `LOGIC001` on line 2 for addition and no finding for subtraction.

The second command checks all 12 pairs. The third limits the check to TypeScript. The business checker reads the bundled examples in memory. It never runs the sample code, opens project files, contacts a service or starts a linter. Use `verify` for the full check of your own files.

| Exit | Meaning for `cases --check` |
| --- | --- |
| 0 | Every original produced the recorded rule on the recorded line. Every correction passed. |
| 1 | At least one pair differed from the recorded result. |
| 2 | A check was incomplete, the options were invalid or no business examples matched. An incomplete check takes priority over a mismatch. |

JSON includes the overall `status`, the number of `matched` pairs and each case's `check.original` and `check.corrected` reports. Add `--report` with a single `--id` to include the observed result in a local bug draft.

## Compare a missed bug with a detected one

```sh
slop-code cases --outcome missed
slop-code cases --id discount
slop-code cases --id discount-example
slop-code cases --id discount-example --report
```

Both examples add a discount to the bill. The first lacks an expected result. The second supplies one. Follow the printed steps in an empty directory to compare both outcomes with the full verifier. Without `--check`, the catalog only displays recorded results.

Filter by `--rule`, `--language` or `--keyword`. Use `--json` for the data, including clean controls that should stay clear. The samples come from the [code review](../../evals/results/2026-12-13-code-review/), [business examples](../../evals/results/2026-12-13-business-examples/) and [language checks](../../evals/results/2026-12-13-multilingual/). A control and a corrected case help check for false alarms.

The report option prints a draft. Remove any private details before posting a [bug](https://github.com/Davmunrey/anti-slop-index/issues/new?template=bug.yml). Use the [private reporting route](../../SECURITY.md#report-a-problem) for security concerns. Include the first version that failed and the most recent version that worked if known.
