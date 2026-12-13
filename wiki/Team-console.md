## Decide which shipping change to keep

Open the [sample console](https://davmunrey.github.io/anti-slop-index/console/) and select **Compare two shipping proposals**. Both patches touch `shipping.ts`. Check the example at €50 before choosing a side.

| Proposal | Base example 3 | What the buyer sees |
| --- | --- | --- |
| A | `LOGIC001` on line 5 | A €3.99 shipping charge |
| B | Matches | Free shipping |

Check [the original rule](https://github.com/Davmunrey/anti-slop-index/blob/main/anti-slop.contracts.json) and the totals on either side. **Prefer B** records the choice in the demo. The console never approves or merges a GitHub PR.

## Keep a decision locally

From the [source folder](https://github.com/Davmunrey/anti-slop-index/wiki/Getting-started), use Python 3.9+.

```sh
python3 -m scorer.console start
```

1. On first startup, save the **Personal** team owner key in a password manager. Open [the local console](http://127.0.0.1:8787) and paste the key. An empty history is normal.
2. Open **Import report**. Enter `example/checkout` for the repository and `Shipping` for the label. Choose [examples/console/shipping.json](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/console/shipping.json) from your checkout.
3. Verify the base and both head commits, then select **Prefer B**. Look for **Preferred B** under **Team decision**. Stop the server with Ctrl+C. Restart it and sign in again to check that the choice persisted.

If the import fails, check the file type. For a [business replay](https://github.com/Davmunrey/anti-slop-index/wiki/Business-rules), add `--json` to the replay command and import the resulting summary. Keep the input snippets private. The console tracks replay decisions separately from Git comparisons.

## Revisit a previous decision

In the sample console, choose **Prefer B** and export the last seven days as JSON from **Analytics**. From the trusted source checkout, replace the path with the private export on your machine.

```sh
python3 -m scripts.review_questions "$HOME/Downloads/anti-slop-reviews.json" --repo example/checkout --rule LOGIC001
```

Look for the same short commit ID in reviews 1 and 3. The tool counts one revision with mixed decisions. It leaves every finding intact. To check for independent precedents, [query a single review](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/pr-review/team-feedback.md) with `--review 3` in place of `--rule LOGIC001`.

For a shared server, [issue separate keys](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/console/README.md#manage-access). Reviewers can record decisions. An ingest key can only upload. Owner recovery creates a new key and leaves existing keys active, so revoke lost keys after recovery.
