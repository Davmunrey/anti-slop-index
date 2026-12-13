## Reproduce the cloud checks

From a trusted [source checkout](https://github.com/Davmunrey/anti-slop-index/wiki/Getting-started), run the same smoke tests used on Linux, macOS and Windows.

```sh
node tests/cloud.cjs
```

Look for `passed` on each check. The CLI must reproduce 12 pairs and reject a bad correction. The signed App event should expose a duplicate key.

**Why are 384 findings a passing result?** The [CRM export test](https://github.com/Davmunrey/anti-slop-index/blob/main/tests/cloud.md) compares 11,520 JavaScript and TypeScript predictions with 5,760 Node results. Three faulty functions reject free accounts at their exact limit. The policy check expects 3 faulty functions × 64 limits × 2 languages = 384 findings.

The invoice test uses 2,688 synthetic orders. Three faulty implementations should flag 9, 45 and 671 orders respectively. Both correct implementations should flag none.

## Compare with historical fixes

Open a [Historical Python fixes run](https://github.com/Davmunrey/anti-slop-index/actions/workflows/historical-review.yml). Compare the original and corrected files that both reviewers checked. A green run means the original comparison finished. Check the separate suggestion counts and look for incomplete analyses before interpreting the results. The [frozen scoring method](https://github.com/Davmunrey/anti-slop-index/blob/main/evals/results/2026-12-13-review-trial/README.md#read-a-fresh-ci-result) can credit only the two undefined names in each group of ten fixes. Inspect coverage and alarms on fixes alongside the detection count.

## Check recovery after a burst

```sh
python3 -I tests/console_stress.py
```

The [isolated Linux run](https://github.com/Davmunrey/anti-slop-index/actions/runs/49108850297) sent 816 requests across three teams. During the burst with 24 clients, p95 latency was 67.95 ms. The server recovered all 105 distinct reviews after restart.

Check `stored` and `restart` before comparing timings. The test deliberately sends invalid requests and revoked keys. Unexpected responses, disconnects or lost records fail the run. Timings depend on the machine and synthetic workload. See the [load test design](https://github.com/Davmunrey/anti-slop-index/blob/main/tests/performance.md) before estimating capacity.

## Report a security problem

Use [private vulnerability reporting](https://github.com/Davmunrey/anti-slop-index/security/advisories/new). Include the affected commit, path, line and a minimal reproduction with invented data. Keep keys, customer records and private code out of reports. The [security policy](https://github.com/Davmunrey/anti-slop-index/blob/main/SECURITY.md) explains what the checks cover and where imports and optional model calls send data.
