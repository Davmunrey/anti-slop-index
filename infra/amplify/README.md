# Host the static report viewer with CloudFormation

[viewer.json](viewer.json) creates a public [Amplify Hosting app](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-amplify-app.html) and one [branch](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-amplify-branch.html) named `preview`. You publish the three viewer files separately. The stack has no repository connection, build job, backend, IAM role or sign-in. Anyone can visit the deployed page. Keep confidential work on a reviewed [offline copy](../../examples/amplify/).

## Decide before creating anything

- Check your AWS account, region and budget. [Amplify Hosting charges](https://aws.amazon.com/amplify/amplifyhosting/) include storage and data transfer. Storage charges can continue until you delete the app. Basic, Pro and Pro Plus are [Amplify Gen 3 plans](https://aws.amazon.com/amplify/pricing/). This template uses [Amplify Hosting](https://docs.aws.amazon.com/amplify/latest/userguide/amplify-gen3-vs-amplify-hosting.html) and changes no billing settings.
- Give the stack operator permission to create, describe and delete this stack. The identity CloudFormation uses needs app and branch creation, read, tagging and deletion permissions. The publisher needs `amplify:CreateDeployment`, `amplify:StartDeployment` and `amplify:GetJob`. Scope these to this branch and its jobs using the [AWS permissions reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_amplify.html).
- Download the review ZIP and SHA256SUMS from the same [release](https://github.com/Davmunrey/anti-slop-index/releases/latest). Verify the SHA-256 digest and inspect the archive. Its root must contain exactly `index.html`, `app.css` and `app.js`. Never upload a report, database, credential or checkout.

## Create the host

Run the following from the repository root with AWS CLI v2 configured for the intended account and region. Choose an unused stack name. The first command that creates resources is `create-stack`.

```bash
stack=anti-slop-report-viewer
aws cloudformation create-stack --stack-name "$stack" --template-body file://infra/amplify/viewer.json
aws cloudformation wait stack-create-complete --stack-name "$stack"
aws cloudformation describe-stacks --stack-name "$stack" --query 'Stacks[0].Outputs' --output table
```

Record `AppId`, `BranchName` and `ViewerUrl`. The app takes its name from the stack. The URL serves the viewer after a successful deployment.

## Upload the ZIP

In [Amplify Hosting](https://docs.aws.amazon.com/amplify/hosting/userguide/manual-deploys.html), open the existing app by ID and deploy the verified ZIP to `preview`. Alternatively, use Bash and curl below. Replace the app ID and ZIP path. The temporary upload URL grants write access. Keep shell tracing and CLI debug logging off. [CreateDeployment](https://docs.aws.amazon.com/cli/latest/reference/amplify/create-deployment.html) and [StartDeployment](https://docs.aws.amazon.com/cli/latest/reference/amplify/start-deployment.html) must be within eight hours of each other.

```bash
app=REPLACE_WITH_APP_ID
archive=/path/to/verified-review.zip
(
  set +x
  set -euo pipefail
  test -s "$archive"
  read -r job upload < <(aws amplify create-deployment --app-id "$app" --branch-name preview \
    --query '[jobId,zipUploadUrl]' --output text)
  [[ "$job" =~ ^[0-9]+$ && "$upload" == https://* ]]
  status=$(printf 'url = "%s"\n' "$upload" | curl -q --config - --proto '=https' --fail --silent \
    --upload-file "$archive" --output /dev/null --write-out '%{http_code}')
  test "$status" = 200
  aws amplify start-deployment --app-id "$app" --branch-name preview --job-id "$job" \
    --query 'jobSummary.jobId' --output text
)
```

Use the printed job ID to [check progress](https://docs.aws.amazon.com/cli/latest/reference/amplify/get-job.html). Wait for `SUCCEED` before testing.

```bash
aws amplify get-job --app-id "$app" --branch-name preview --job-id JOB_ID --query 'job.summary.status'
```

## Verify and remove

Use a checkout matching the ZIP with Chrome and Playwright Core available. Replace the URL with the exact `ViewerUrl`, including its trailing slash. The [browser test](../../tests/amplify_browser.cjs) compares all three files and their headers and exercises local reports with invented data. [Header changes](https://docs.aws.amazon.com/amplify/hosting/userguide/setting-custom-headers.html) require another deployment.

```bash
AMPLIFY_URL=https://your-preview.example/ AMPLIFY_HEADERS=1 \
  CHROMIUM="$(command -v google-chrome)" node tests/amplify_browser.cjs
```

Confirm the account, region and stack name again. Deleting the stack removes the branch, app and hosted copy. Keep the verified ZIP if you need to restore it.

```bash
aws cloudformation delete-stack --stack-name "$stack"
aws cloudformation wait stack-delete-complete --stack-name "$stack"
```
