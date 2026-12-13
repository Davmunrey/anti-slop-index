# Ask about earlier review decisions

Did the team request changes on earlier revisions with a shipping error? Did it choose the proposal with that finding? Use the same [Analytics export](../console/memory.md) for either question. Keep the file in a private folder outside the project. Run these commands from a trusted source checkout with Python 3.9 or later.

## How did the team handle this rule?

In the [console demo](https://davmunrey.github.io/anti-slop-index/console/), select **Compare two shipping proposals**, choose **Prefer B** and export JSON from **Analytics** before reloading. Select the last seven days.

```sh
history_file="$HOME/Downloads/anti-slop-reviews.json"
python3 -m scripts.review_questions "$history_file" --repo example/checkout --rule LOGIC001
```

Look for the same short commit ID in review 1 and review 3. The team requested changes on A alone, then preferred B in the pair. Only A had the finding. It counts as one revision with mixed decisions. Inspect [the original shipping case](../console/shipping.json) to see which side met the requirement. Choosing a side gives no reason for the choice.

Reopen review 3 and export again to a fresh file. Using that file removes the pair decision from the answer. Each export captures the latest state of each review. It has no log of earlier choices on a reopened review.

## Which rules recur?

```sh
python3 -m scripts.review_questions "$history_file" --repo example/checkout
```

Each rule counts once per distinct head with an eligible decision, regardless of how many paths or reports had the finding. The list shows up to ten rules on at least two heads, ranked by head count. The shipping demo alone supplies only one head with a finding.

| Outcome | Evidence |
| --- | --- |
| `accepted`, `changes`, `dismissed` | A single revision had the finding when the team recorded this decision. |
| `preferred`, `alternative` | The finding appeared on the chosen side or the other side of a pair, respectively. |
| `mixed` | The same head has multiple recorded outcomes for this rule. |

Each outcome cites the latest example by decision time, with its console review ID and short commit ID. A mixed example cites each different decision on that head. With fewer than two heads having one outcome each, the answer flags insufficient history. A dismissal alone cannot establish a false alarm.

## What should I recheck on an incoming review?

```sh
python3 -m scripts.review_questions "$history_file" --repo example/checkout --review 3 --json
```

Use the console review ID. This selects the rules observed on the review and compares them with other heads whose decisions strictly predate the import. The same second is too close to order reliably. In the demo, review 3 reuses both earlier heads, so it has no independent precedents. The answer flags gaps in the selected review. Use `--rule` for a rule beyond the first ten. The JSON includes the UTC import window, counts, guidance and example references.

Historical evidence excludes open reports, limited or incomplete checks, individual pages of a larger comparison and decisions on pairs without a preferred side. Business replays stay separate. Check the original reports for older exports without page metadata.

The command reads one regular file of up to 32 MiB and writes to the terminal. It never uploads data, changes a decision or disables a check. Review the repository label, IDs and counts before sharing. A local decision cannot establish whether a PR merged.
