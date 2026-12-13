# Open a PR report in a browser

[Try the viewer](https://davmunrey.github.io/anti-slop-index/reports/). On an order of exactly €50, proposal A drops free delivery and B keeps it. Expand a file and read the check that distinguishes them. Choose **Open report** to replace the example. **Clear** removes the report from the page.

Run either command in a trusted clone with local commits and the required [linters](../pr-review/). Keep the report outside the public app folder.

```sh
slop-code compare --base main --head HEAD --json > review.json
slop-code compare --base main --head origin/proposal-a --against origin/proposal-b --json > pair.json
```

Open the file even when the comparison exits with findings. Check the commit IDs, any limits, unreviewed paths and proposed tests. Run tests against trusted code. The viewer displays one report at a time and never approves a PR.

## Data boundary

The browser reads UTF-8 comparison JSON up to 2 MiB. Keep each side within 512 files and 4,096 findings. The app rejects malformed reports, unknown fields and some unusual paths or credential-like strings. Reports can include sensitive paths and untrusted advice. Open only reports you are allowed to view. Use a reviewed, offline copy for confidential work.

The host serves HTML, JavaScript and CSS. Opening a local report sends no report data to the host. There is no sign-in, storage, analytics script or API in this viewer. A host may log ordinary page requests. For saved history, roles and decisions, run the [team console](../console/) separately.

## Preview with AWS Amplify

Download the review ZIP and SHA256SUMS from the same [release](https://github.com/Davmunrey/anti-slop-index/releases/latest). Verify the ZIP digest. Extract and open `index.html` to try it offline. The archive has exactly three files at its root. Keep customer reports, credentials and database files out of the archive.

For [Amplify Hosting manual deployments](https://docs.aws.amazon.com/amplify/hosting/userguide/manual-deploys.html), choose the ZIP directly. For the [Amplify CLI](https://docs.aws.amazon.com/cli/latest/reference/amplifygen3/deploy.html), check the AWS account, region, permissions and pricing first. In a clean directory, use the reviewed ZIP with an approved app name. This command can create an app and IAM roles if the name is new.

```sh
aws amplifygen3 deploy --app anti-slop-review --env preview --prebuilt anti-slop-review-0.13.0.zip
```

To test a preview you control, run the command below from this repository with Playwright Core and Chrome available. Set `AMPLIFY_URL` to the exact page URL, including its trailing slash. The test uses invented data and fails on unexpected network requests.

```sh
CHROMIUM="$(command -v google-chrome)" AMPLIFY_URL="https://your-preview.example/" node tests/amplify_browser.cjs
```

A managed team service would need authenticated membership, server-side authorization, database isolation tests and a retention policy. The static release includes none of those services. Do not put an owner key in the build.
