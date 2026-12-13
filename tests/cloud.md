# Cloud tests

[Cloud tests](../.github/workflows/cloud-tests.yml) runs on standard Linux, macOS and Windows runners. Pull requests and pushes to main trigger it for the paths listed in the workflow. It also runs on Tuesdays at 05:27 UTC. To run it on a branch, select **Actions → Cloud tests → Run workflow**.

Each job saves its measurements for seven days. The artifact name includes the runner, checked commit and run attempt. For a pull request, `sha` is the tested merge commit and `prHead` is the contributor's commit. Each summary shows elapsed times and counts. Compare timings across repeated runs on similar machines.

## Reproduce the checks

Use a trusted checkout with Node 18+ and Python 3.9+. The workflow sets up Python 3.12 and records the runner's Node version.

```sh
node tests/cloud.cjs
```

The CLI checks the discount example, the bundled pairs and a replay from a temporary directory with spaces in its name. Repeating the defect as the correction must fail. The GitHub App scans a signed local fixture without a GitHub installation or API call.

The [CRM export rule](../examples/pr-review/conditional-pricing.md#check-a-crm-export-limit) allows free accounts to export up to their limit. Pro accounts can exceed it. The test varies the limit 64 ways and tries five row counts on both plans. Node calls nine fixed JavaScript functions on those 640 inputs, including negated conditions and consecutive early returns. The checker reads the functions as JavaScript and again with TypeScript annotations. Its 11,520 predictions must agree with the 5,760 Node results. A separate policy check expects 384 findings across both languages. Only three faulty functions should fail, only on the free plan at the exact limit.

The [invoice check](cloud_invoices.py) uses 2,688 synthetic orders. Members receive a 10% discount rounded down to the cent. Customers pay 399 cents for delivery on orders below 5,000 cents after discounts. Pickup is free. The test compares each prediction with a separate calculation and checks the exact order numbers that trigger `LOGIC001`.

| Python version of the rule | Expected findings |
| --- | ---: |
| Charge delivery at exactly 5,000 cents | 9 |
| Check the threshold before the discount | 45 |
| Charge for pickup below the threshold | 671 |
| Apply all three rules correctly | 0 |
| Express free shipping as a negated comparison | 0 |

These are repeated checks of five implementations. The totals measure agreement with this policy on the selected inputs. The checker reads the Python examples as text.

## Reproduce the Linux load test

Install the [browser test prerequisites](README.md#website-coverage). Run the following in a fresh shell with Playwright Core on the Node search path.

```sh
CHROMIUM="$(command -v google-chrome)" node tests/cloud.cjs --load
```

The [existing load tests](performance.md) run in sequence. A loopback server handles 816 requests across three teams. A separate server checks concurrent reads near the storage limit. Chromium opens the local viewer offline and imports 2 MiB comparisons at two screen widths. The scripts reject unexpected responses, lost records, storage leaks and unexpected viewer requests. Timings describe the test machine. They do not predict production throughput.

If a phase fails, compare its client counts with `busy_attempts` in the Actions log. The server counts each 503 before sending it. A disconnect can prevent a client from receiving the reply.

| Counter | Where the request stopped |
| --- | --- |
| `admission` | All workers were busy when the listener stopped waiting. |
| `store_slot` | A worker timed out waiting for the local storage lock. |
| `sqlite` | SQLite reported a busy or locked database. |
