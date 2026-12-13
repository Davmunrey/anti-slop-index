# Run a team review console

Import a comparison, check what changed and record the team's decision. The free console runs on your machine or a private server. It never syncs with GitHub, posts comments, approves or merges a PR.

For **business replays** and **checks by example**, [start from the main branch](#start-locally). Homebrew and the npx commands below use v0.13.1. That version can compare revisions but cannot import a replay or run `cases --check` and `cases --replay`.

## Install with Homebrew

This repository doubles as a tap. Review the [formula](../../Formula/anti-slop.rb), then install it with the fully qualified name.

```sh
brew tap davmunrey/anti-slop https://github.com/Davmunrey/anti-slop-index.git
brew install davmunrey/anti-slop/anti-slop
slop-console start
```

The formula pins the reviewed source and installs Python, Ruff and Oxlint. It provides `slop-code`, `slop-console`, `slop-web` and `slop-score`. Run `brew update` followed by `brew upgrade davmunrey/anti-slop/anti-slop` to update an existing installation. The installed commands use the same local database as the other installation methods.

## Start with npx

Run these commands from a trusted directory with Git, Node.js 18 or newer and Python 3.9 or newer. The first command starts the console. Stop it with Ctrl+C. The second shows comparison options.

```sh
npx --yes github:Davmunrey/anti-slop-index#v0.13.1 start
npx --yes github:Davmunrey/anti-slop-index#v0.13.1 code compare --help
```

This fetches the GitHub project directly. Change `#v0.13.1` to `#COMMIT` to pin a full reviewed commit ID. Use `console`, `code`, `web` or `score` after the project name for the corresponding CLI. The example uses the default database and needs no provider key. For optional model reviews, [record token use with Trazum](trazum.md).

## Start locally

The console needs only Python 3.9 or newer and its standard library. [Download the source archive](https://github.com/Davmunrey/anti-slop-index/archive/refs/heads/main.zip) and run these commands from your download folder.

```sh
unzip anti-slop-index-main.zip
cd anti-slop-index-main
python3 -m scorer.console start
```

On first use, `start` creates the **Personal** team and prints its owner key once. Save it in a password manager. Open [http://127.0.0.1:8787](http://127.0.0.1:8787) and paste the key. It stays in tab memory until you reload or close the tab.

For the commands below, open a second terminal in the extracted folder. In a virtual environment, run `python3 -m pip install .` to install `slop-console` and `slop-code`. You can also [run the console in a container](container.md).

## Import a review

Try the included [shipping comparison](shipping.json) first. Select **Import report**, enter `example/checkout` and `Shipping`, then choose `examples/console/shipping.json`. Proposal A excludes orders at exactly €50. B keeps them eligible. The [browser demo](https://davmunrey.github.io/anti-slop-index/console/) shows this same comparison with sample dates and decisions.

On A, **LOGIC001 · line 5 · Base example 3** points to the [third case](../../anti-slop.contracts.json) in the base revision. **Proposed** refers to the proposal's own `anti-slop.contracts.json`. Each file starts numbering at 1. The console keeps the reference without storing the inputs, expected result or diagnostic.

Older summaries can show just the rule and line. Check the original report for the example. Importing a summary with new evidence creates a separate review and leaves the earlier decision in place.

The archive has no commit history. Run either command from a trusted project clone with the commits available locally. Use Git with `--no-lazy-fetch`, Ruff for Python and Oxlint for JavaScript or TypeScript. For [two PR heads](../pr-review/README.md#compare-two-pull-requests), choose a common base.

```sh
slop-code compare --base main --head HEAD --json > review.json
slop-code compare --base main --head origin/pr-12 --against origin/pr-17 --json > pair.json
```

In the browser, enter the repository (`owner/name`) and label (`PR 123`), then import one JSON file. Check the commit IDs, changed paths and suggested tests. For two proposals, inspect shared paths with different results first. Reproduce each finding.

Exit 1 means findings. Exit 2 means an incomplete comparison or invalid arguments. You can import partial reports but not a bare error. Exit 0 can include limited checks.

## Review a reproduction

Use the console from the current main branch for this workflow. The table aligns the same base case on each side. **Unknown** means the checker could not predict the result. **Not checked** means that side supplied no result for the case. A new expectation in a proposal cannot replace the original rule.

Open **Prepare a report** to draft a note and download an invented starter. Follow [the replay guide](../maintenance/#replay-a-business-rule) to create a result. Keep the two files separate.

- `pair.json` is the input. It contains snippets and values. Keep it on your machine.
- `result.json` is the output of `cases --replay pair.json --json`. It carries a random run ID, the two predictions and any finding numbers and lines.

Choose **Import report** and select the result. You can also use `slop-console push --repo owner/name --label "Shipping example" result.json` with the [upload settings](#upload-from-a-trusted-job). Your repository and label are visible to the team. Retrying the same file in the same repository reopens the existing record. Running the CLI again creates a fresh ID.

Select **Business replays** to see those runs. Accepting one records a decision about the example. Git analytics exclude replays, even when accepted. The JSON export places them in `replays`, separately from `reviews`. Run the project tests before merging.

## Manage access

Run `slop-console init 'Team name'` on the server to create a team. It prints only the owner key to standard output. Issue a revocable key per person or job.

| Role | Access within one team |
| --- | --- |
| `viewer` | Read reports and trends |
| `reviewer` | Read, import and record decisions |
| `owner` | All reviewer actions, settings, key management and deletion |
| `ingest` | Upload only via `POST /api/import` |

If you lose owner access, run `slop-console recover 'Team name'` on the server. Sign in with the new owner key and revoke lost keys. Recovery leaves existing keys valid.

## Upload from a trusted job

Load an ingest key into `ANTI_SLOP_CONSOLE_KEY` from your secret manager. Never give it to a runner that executes untrusted PR code. Set `ANTI_SLOP_URL` or pass `--url` with the console origin. Use HTTPS except on loopback.

```sh
export ANTI_SLOP_URL=http://127.0.0.1:8787
slop-console push --repo owner/name --label 'PR 123' review.json
```

Omit the filename or use `-` to read standard input. This CI script preserves exit 1 or 2 from the comparison even if the upload succeeds.

```sh
report=$(mktemp) || exit 2
trap 'rm -f "$report"' EXIT
scan=0
upload=0
slop-code compare --base main --head HEAD --json > "$report" || scan=$?
slop-console push --repo owner/name --label 'PR 123' "$report" || upload=$?
[ "$scan" -eq 0 ] || exit "$scan"
exit "$upload"
```

## Interpret the queue

New reviews start `open`. Accept a review, request changes or dismiss it locally. For two distinct proposals, record which one you prefer. Trends use UTC. Decision time runs from import to the latest decision. Reopening clears that time. Look at recurring findings to choose regression tests.

In **Analytics**, **Chosen proposals** counts one selection per accepted revision or preferred side. In the shipping example, choosing B keeps A's finding in the report totals and leaves B's finding count at zero. A choice can have both findings and coverage gaps. Expand the list to inspect those choices. The counts use the current repository and import period, independent of the triage threshold.

For [reviews split across several pages](../pr-review/pages.md#track-pages-in-the-team-console), each page counts as a report. Open **Excluded page choices** to inspect page decisions separately. They do not count toward the chosen proposal totals, even if one side passed on that page.

Reopening a review removes its choice from this breakdown. An accepted pair with identical commits counts once. When an API client accepts two distinct commits without choosing a side, the console lists the excluded count separately. A preference records a local decision. Check GitHub for the actual merge.

Owners can set a triage threshold from 1 to 100. A threshold of 3 flags reviews with at least 3 findings. The console uses provider, model and language preferences to suggest [CLI preview commands](../pr-review/models.md). Keep model keys outside the console. Sending a confirmed request may incur provider charges.

## Busy periods and recovery

The server runs up to eight handlers. After accepting a connection, the listener waits up to 250 ms for a free handler. If none becomes available, it tries to return HTTP 503 with a one-second retry hint. It then waits at most 100 ms per connection until it assigns a handler again. Connections still in the socket queue can wait longer.

Database requests wait up to two seconds for their turn in this process. SQLite still coordinates access across processes. Health checks verify the HTTP listener only.

After a timeout or busy response, check the team history before repeating a change. The uploader never replays a write automatically. Importing the same summary for the same repository and team returns the existing review. Use the [local workload](../../tests/performance.md) to measure a machine before increasing traffic.

## Protect the data

- Use a private directory. On Linux and macOS the database must belong to the service user, with mode `0600` and no links. Stop the service before restoring a backup. Restart it afterwards. The server refuses to switch to a replacement file while running.
- The CLI checks a report and sends the fields the dashboard needs. Browser imports send the chosen JSON file to your server, which keeps only the summary. Use the CLI to strip extra fields before transfer.
- Run `slop-console serve --host 127.0.0.1 --port 8787` for an existing database. For remote access, put an HTTPS reverse proxy in front of this listener. Restrict access and keep authorization headers and request bodies out of logs.
- Set `ANTI_SLOP_DB` to the same file for all server commands. The default is `~/.anti-slop/console.sqlite3`. Teams share one SQLite database with logical separation. Anyone who controls that file can recover owner access. Restrict file access, stop the service before copying it and protect backups separately.
- The server receives the comparison JSON and stores selected fields including paths, commit IDs, rule names and line numbers. Requests must fit in 2 MiB. Each team can store up to 500 reviews or 8 MiB of summaries, whichever comes first.
- Retention defaults to 90 days from import. Owners can choose 1–365 days. The console removes expired reviews on team access. Shortening retention can delete reviews immediately. Apply a separate expiry policy to backups.
