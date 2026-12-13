## Reproduce the cloud checks

From a trusted [source checkout](https://github.com/Davmunrey/anti-slop-index/wiki/Getting-started), run the same smoke tests used on Linux, macOS and Windows.

```sh
node tests/cloud.cjs
```

Look for `passed` under **CLI**, **App** and **CRM** in the JSON. Compare with [cloud run 49108850297](https://github.com/Davmunrey/anti-slop-index/actions/runs/49108850297). On each operating system the CLI matched 12 pairs and rejected a bad correction. The signed App event exposed a duplicate key.

**Why are 256 errors a passing result?** The [export test](https://github.com/Davmunrey/anti-slop-index/blob/main/tests/cloud.md) tries six functions on 640 inputs. Each OS compared 7,680 JavaScript and TypeScript predictions with 3,840 Node results. Two functions deliberately reject free accounts at the exact limit. The policy check expects 2 faulty functions × 64 limits × 2 languages = 256 findings. A different count needs investigation.

## Check recovery after a burst

```sh
python3 -I tests/console_stress.py
```

The [isolated Linux run](https://github.com/Davmunrey/anti-slop-index/actions/runs/49108850297) sent 816 requests across three teams. During the burst with 24 clients, p95 latency was 67.95 ms. The server recovered all 105 distinct reviews after restart.

Check `stored` and `restart` before comparing timings. The test deliberately sends invalid requests and revoked keys. Unexpected responses, disconnects or lost records fail the run. Timings depend on the machine and synthetic workload. See the [load test design](https://github.com/Davmunrey/anti-slop-index/blob/main/tests/performance.md) before estimating capacity.

## Report a security problem

Use [private vulnerability reporting](https://github.com/Davmunrey/anti-slop-index/security/advisories/new). Include the affected commit, path, line and a minimal reproduction with invented data. Keep keys, customer records and private code out of reports. The [security policy](https://github.com/Davmunrey/anti-slop-index/blob/main/SECURITY.md) explains what the checks cover and where imports and optional model calls send data.
