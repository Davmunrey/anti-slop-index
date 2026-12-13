# Can someone book a seat on hold?

[Try the interactive code review](https://davmunrey.github.io/anti-slop-index/#playground). A customer has seat C4 on hold while paying. A second customer tries to book it. Checking only `sold` lets the second request through. This example expects **409** for any seat already sold or held. A free seat returns **201**.

Use **Base** and **Change** to see the same seat under each rule. Change the condition in the green line, then select **Run checks**. In the demo terminal, type `seat C4`, `check`, `fix`, `reset` or `help`. These controls read results computed when the site was built. They run no shell commands. **Download original case** always saves the first regression and its fix.

## Replay the failing request

From a trusted checkout of the current main branch, run this with Node 18+ and Python 3.9+.

```sh
node bin/anti-slop.cjs code cases --replay examples/booking/pair.json
```

To use a separate copy, open [pair.json](pair.json), choose **Download raw file** on GitHub and pass its local path after `--replay`. The file contains both versions of `reserve` and the expected response to `reserve(False, True)`. The checker reads the code as text.

```text
Local pair  matched  Business contracts only. No linters or sample code ran.
Original LOGIC001 on line 4
Correction no findings
```

Here `matched` means the checker reproduced the original failure and verified the correction for this request. The original falls through to line 4 and returns 201. The correction takes the branch on line 3 and returns 409.

## Check the other seats

Checking only `held` fixes the first example but lets customers book a sold seat. The [demo builder](../../scripts/booking.py) checks all four combinations before the page loads.

| Condition for returning 409 | Free | Held only | Sold only | Both flags set |
| --- | --- | --- | --- | --- |
| Expected response | 201 | 409 | 409 | 409 |
| `sold` | 201 | **201** | 409 | 409 |
| `held` | 201 | 409 | **201** | 409 |
| `sold and held` | 201 | **201** | **201** | 409 |
| `sold or held` | 201 | 409 | 409 | 409 |

Bold values conflict with the policy. Both flags set represents inconsistent input. The example refuses the booking in that case too. Test concurrent requests and expiring holds against the real reservation service separately.

Append `--report` for a local draft or `--json` for a [replay summary](../maintenance/#replay-a-business-rule). Neither option posts an issue.
