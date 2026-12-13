# Open a PR report in a browser

[Try the viewer](https://davmunrey.github.io/anti-slop-index/reports/). On an order of exactly €50, proposal A drops free delivery and B keeps it. Expand a file and read the check that distinguishes them. Choose **Open report** to replace the example. **Clear** removes the report from the page.

Run either command in a trusted clone with local commits and the required [linters](../pr-review/). Keep the report outside the public app folder.

```sh
slop-code compare --base main --head HEAD --json > review.json
slop-code compare --base main --head origin/proposal-a --against origin/proposal-b --json > pair.json
```

Open the file even when the comparison exits with findings. Check the commit IDs, any limits, unreviewed paths and proposed tests. Run tests against trusted code. The viewer displays one report at a time and never approves a PR.

Add [`--impact`](../pr-review/impact.md) to either command and expand **Import impact** under each revision. In `fees.ts ← cart.ts:8`, line 8 of `cart.ts` imports or re-exports from `fees.ts`. Check those callers for behavior changes. A partial graph warns about gaps even when the revision passes.

For more than 50 findings on one file, use the range picker on either proposal. Searching by rule opens the first range containing that rule. The [browser workload](../../tests/performance.md) exercises the largest supported comparison on narrow and desktop screens.

## Compare screenshots

Open [Compare screenshots](https://davmunrey.github.io/anti-slop-index/reports/#screenshots) with or without a report. Capture the same page before and after the change. Keep the viewport, zoom, content and browser the same. Choose two local PNG, JPEG or WebP stills with identical dimensions or drop the pair on the viewer in that order. Each may use up to 8 MiB, 4 million pixels and 4,096 pixels per side. Prefer PNG to avoid compression artifacts.

Drag across the picture or move the slider with the arrow keys. **Highlight changes** marks every changed pixel in red. The count compares decoded color and opacity at full size, even if the display shrinks the images. Font rendering, animation and compression can all affect it. Inspect the result and test the behavior separately. The viewer never opens the site or runs its code.

**Clear images** or closing the panel discards both captures. **Clear** removes the report and the captures. The viewer keeps images in this tab and sends no pixels to the host. Use a reviewed offline copy for confidential captures.

## Data boundary

The browser reads UTF-8 comparison JSON up to 2 MiB. Keep each side within 512 files and 4,096 findings. The app rejects malformed reports, unknown fields and some unusual paths or credential-like strings. Reports can include sensitive paths and untrusted advice. Open only reports you are allowed to view. Use a reviewed, offline copy for confidential work.

The host serves HTML, JavaScript and CSS. Opening a local report sends no report data to the host. There is no sign-in, storage, analytics script or API in this viewer. A host may log ordinary page requests. For saved history, roles and decisions, run the [team console](../console/) separately.

## Host the viewer with AWS

Download the review ZIP and SHA256SUMS from the same [release](https://github.com/Davmunrey/anti-slop-index/releases/latest). Verify the ZIP digest. Extract and open `index.html` to try it offline. The archive has exactly three files at its root. Keep customer reports, credentials and database files out of the archive.

For [Amplify Hosting manual deployments](https://docs.aws.amazon.com/amplify/hosting/userguide/manual-deploys.html), choose the ZIP directly. To create a separate public host from code, review the [CloudFormation stack](../../infra/amplify/). Its [Amplify Hosting charges](https://aws.amazon.com/amplify/amplifyhosting/) depend on usage. It creates no team backend.

### Separate option for Amplify Gen 3

[Amplify plans](https://aws.amazon.com/amplify/pricing/) apply to this option. Use it only with an account and plan you intend to use for Gen 3. For the [Amplify CLI](https://docs.aws.amazon.com/cli/latest/reference/amplifygen3/deploy.html), check the AWS account, region, permissions and pricing first. In a clean directory, use the reviewed ZIP with an approved app name. This command can create an app and IAM roles if the name is new.

```sh
aws amplifygen3 deploy --app anti-slop-review --env preview --prebuilt anti-slop-review-0.14.1.zip
```

## Deploy from GitHub

For a dedicated viewer, use a trusted branch with reviewed changes. Check the [hosting charges](https://aws.amazon.com/amplify/amplifyhosting/) and limit GitHub access to the repository you intend to deploy. Leave pull request previews and automatic branch creation off. Build jobs run code from the selected branch. Keep deployment credentials and team or model keys out of the build.

1. Connect the repository and branch in Amplify Hosting. Select the repository root and a build image with Python 3.9 or newer.
2. Use [amplify.yml](amplify.yml) for the [build settings](https://docs.aws.amazon.com/amplify/hosting/userguide/build-settings.html). Paste the file in the console or copy it to the root of your deployment branch. Check for an existing configuration before replacing anything. Run `python3 -I -S scripts/build_amplify.py` in a clean checkout to try the build locally. It creates `review-public` and stops if that directory exists.
3. Apply [customHttp.yml](customHttp.yml) in [Custom headers](https://docs.aws.amazon.com/amplify/hosting/userguide/setting-custom-headers.html) or place it at the root of that branch. These policies apply to every path. Use a separate app for the viewer. Redeploy after changing headers.

Both templates live here to keep them opt-in. The build stages only the three static files. The ZIP is a separate manual option and carries no server settings.

## Check a deployment

To test a preview you control, run the command below from this repository with Playwright Core and Chrome available. Set `AMPLIFY_URL` to the exact page URL, including its trailing slash. Use a checkout at the deployed revision. The test compares the HTML, CSS and JavaScript with local files, uses invented data and fails on unexpected network requests. Add `AMPLIFY_HEADERS=1` to check the headers above on all three responses.

```sh
CHROMIUM="$(command -v google-chrome)" AMPLIFY_URL="https://your-preview.example/" node tests/amplify_browser.cjs
```

A managed team service would need authenticated membership, server-side authorization, database isolation tests and a retention policy. The static release includes none of those services. Do not put an owner key in the build.
