# From a report to a regression test

Start with the [daily run](https://github.com/Davmunrey/anti-slop-index/actions/workflows/maintenance.yml). Read the date and source table on the latest run. A failed or missing run leaves a gap. The schedule requests one run at 06:23 UTC each day. The workflow retains its reports for 30 days.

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

## Compare a missed bug with a detected one

```sh
slop-code cases --outcome missed
slop-code cases --id discount
slop-code cases --id discount-example
slop-code cases --id discount-example --report
```

Both examples add a discount to the bill. The first lacks an expected result. The second supplies an example in which 1,000 cents minus 150 must give 850. The verifier can now flag the wrong operation. Follow the printed steps in an empty directory to compare both outcomes. The catalog displays recorded results and never executes samples.

Filter by `--rule`, `--language` or `--keyword`. Use `--json` for the data, including clean controls that should stay clear. The samples come from the [code review](../../evals/results/2026-12-13-code-review/), [business examples](../../evals/results/2026-12-13-business-examples/) and [language checks](../../evals/results/2026-12-13-multilingual/). A control and a corrected case help check for false alarms.

The report option prints a draft. Remove any private details before posting a [bug](https://github.com/Davmunrey/anti-slop-index/issues/new?template=bug.yml). Use the [private reporting route](../../SECURITY.md#report-a-problem) for security concerns. Include the first version that failed and the most recent version that worked if known.
