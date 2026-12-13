# Run a private GitHub App

Use one Linux service to comment on pull requests in one GitHub.com repository. The app reads changes through GitHub APIs and never checks out a proposed branch. It updates one comment under its own bot identity. For a required merge check or the `/anti-slop review` command, use the [Actions workflow](README.md) instead. Enabling both can produce two comments.

## Try a review offline

From a trusted checkout with Python 3.9 or newer, run the signed [sample event](../../integrations/github-app/event.json).

```sh
python3 -I integrations/github-app/app.py demo
python3 -m unittest discover -s tests -p test_github_app.py
```

Look for `json-duplicate-key` in `fees.json` on line 1. The demo generates a temporary signing secret in memory and uses invented GitHub responses. It runs the same scanner and renderer as the service. No app, network request, model key or linter is needed.

## Prepare a server

1. Use a dedicated, unprivileged account and an immutable Git checkout at a reviewed commit. Keep the checkout owned by that account. The service uses `/usr/bin/git`, `/usr/bin/openssl` and Python with SQLite. Use a trusted PATH. For Python and JavaScript checks, install Ruff 0.17.7 and Oxlint 1.97.0. For the optional syntax checks install ast-grep-py 0.51.4 in the service's Python environment. Missing tools can leave reviews incomplete.
2. Provide an HTTPS reverse proxy that forwards only `POST /github/events` to `http://127.0.0.1:8790/github/events`. Buffer requests, set a 2 MiB limit, preserve the original bytes and signature headers, and pass a single Content-Length. Disable request body logging. Keep the local registration endpoint private.
3. Allow outbound HTTPS to `api.github.com`. Keep the signing key and state outside the checkout. Use a separate private, persistent directory for the SQLite file.

## Register and install

Run registration on the machine with your browser. Replace the example origin with the public HTTPS address of the server. Add `--org ORGANIZATION` for organization ownership. Choose a new configuration directory.

```sh
python3 -I integrations/github-app/app.py register \
  --origin https://review.example.org --config "$HOME/anti-slop-credentials"
```

Open the temporary loopback URL printed in your terminal. Review the [manifest](../../integrations/github-app/manifest.json) before continuing. Choose the app name on GitHub. Complete the [manifest flow](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-from-a-manifest) within an hour. The local callback checks the state and saves `app.json` and `private.pem` with owner-only permissions. Transfer both through your secret manager to the server. Keep the final page open for the installation link.

| Permission or event | Purpose |
| --- | --- |
| Contents, read | Read Git trees and blobs at the reviewed commits |
| Pull requests, write | Inspect open PRs and create or update an [issue comment](https://docs.github.com/en/rest/issues/comments) |
| Pull request events | Start a review on open, new commits, reopen or ready for review |

The app is private. Registration grants no repository access. On the server, supply the reviewed 40-character commit ID and the exact owner and repository name. Replace `OWNER/REPOSITORY` and set `REVIEWED_SHA` to the commit you inspected.

```sh
mkdir -m 700 "$HOME/anti-slop-state"
python3 -I integrations/github-app/app.py serve \
  --revision "${REVIEWED_SHA:?Set the reviewed commit ID}" \
  --repo OWNER/REPOSITORY --config "$HOME/anti-slop-credentials" \
  --db "$HOME/anti-slop-state/jobs.sqlite3"
```

Run this foreground command under a supervisor with restart on failure. Use a single instance per database. Follow the installation link and choose **Only select repositories**. Select the same repository as `--repo`. Open a disposable PR with a duplicate JSON key. Check the comment's revision and line. Push the correction and confirm the same comment updates. The app reads fork changes as data too. Reviewers should treat filenames, summaries and findings as visible to everyone who can read the PR.

## Delivery and recovery

The receiver [checks the signature](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries) before parsing and returns HTTP 202 after queuing the revisions, repository and installation IDs. It ignores other repositories and events. It remembers successful delivery IDs and body digests for a day. One worker handles up to 32 outstanding deliveries. Pending work survives a restart. HTTP 503 means the queue is full or unavailable.

The service checks the deployment commit before each scan. It requests a [repository-scoped read token](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app) for the scanner. Only after scanning does it request a separate token for PR comments. It rechecks the open state and both commit IDs immediately before writing. A push can still race the final API call. Confirm the displayed revision before acting.

A successful webhook response confirms queue admission only. Monitor service logs for failed delivery IDs. Check the current PR revision and existing comments before manually redelivering a failed event from GitHub. For an older revision, review the newest delivery instead. To update the scanner, stop the worker, deploy a clean reviewed checkout and change the pinned revision. To disconnect, suspend or uninstall the app in GitHub and stop the service.
