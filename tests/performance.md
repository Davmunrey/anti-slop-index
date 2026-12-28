# Measure review performance locally

Run from a trusted checkout. The workloads create disposable teams and synthetic changes. They take no host, repository URL or credential arguments. Run them one at a time. Compare the same commit, runtime and machine across several runs. Timing results depend on competing work.

## Team console

```sh
python3 -I tests/console_stress.py
```

The test starts its own server on loopback with a temporary database. Each client imports a new review, reads the team history, repeats an import and checks a restricted decision, a revoked key, invalid input and health. It reads the history again. HTTP 401 and 400 are expected for the refusal cases. Unexpected status, disclosure, disconnects, busy responses and failed recovery fail the test. Stop and inspect the results before retrying.

Five paired runs on Linux with Python 3.12 used three teams. Each run sent 144 requests at six clients, 576 at 24 and 96 at six before restarting. The baseline was commit `cad07fa`. The table shows the burst phase. Latencies are medians of the five per-run percentiles for completed requests. The totals cover all five bursts.

| Measure | Baseline | With bounded waiting |
| --- | ---: | ---: |
| Disconnected requests | 805 of 2,880 | 0 of 2,880 |
| Completed requests per second, median | 192 | 606 |
| p50 | 3.2 ms | 39.2 ms |
| p95 | 58.4 ms | 56.2 ms |
| p99 | 1,106 ms | 61 ms |

More requests wait their turn. The median rises and the long waits shrink. All five updated runs recovered every acknowledged review after restart, with 105 distinct reviews each. The combined client and server process peaked at 31–32 MiB with these small reports. Measure your own storage and memory needs with representative report sizes. These results do not set a production capacity limit.

A slow disk can fail this test. An import holds the store lock until its data reaches the disk. When one sync takes longer than 250 ms, all eight workers can wait behind it, and the server answers new connections with 503. The median stays normal and the p99 rises. This is the likely cause of five failed CI runs in December 2026, so CI keeps this database in memory with `TMPDIR=/dev/shm`. A pause of the whole machine can fail the test in the same way. The Ubuntu job in Cloud tests still uses the disk when a change touches the console or the tests.

## Size a team history

```sh
python3 -IS tests/console_capacity.py
```

This separate test fills a disposable team with 512-file summaries until the next import exceeds the storage quota. Four simultaneous clients must receive the same complete snapshot as a single reader before and after a server restart. The script compares digests without printing the records. It also checks database integrity.

CI uses the freshly built image in a separate container with one CPU, 512 MiB of memory, 64 tasks and a 64 MiB temporary filesystem. Only loopback is available. The process peak includes the clients and server. It excludes container overhead. Use the timings to compare runs on similar hardware. The test does not model many teams at full capacity or establish a service level.

## Local comparison

On Linux with Git and Ruff on PATH, run the following command.

```sh
python3 -I tests/compare_stress.py
```

The test creates a temporary repository with many repeated files. A single paired run on Python 3.12.16 and Git 2.56.1 took 2.23 seconds before reuse and 0.88 seconds after reuse for 512 changed paths per side. The output retained 31 duplicate suggestions per side. Git and Ruff processes are excluded from the reported memory peak. Repositories with unique file contents get less benefit.

At 4,096 changed paths per side the test expects an incomplete result. Each side lists 512 reviewed and 3,584 unscanned paths. It also checks the 2 MiB file and 32 MiB read limits, confirms that a known error survives and retries a clean comparison in a fresh process. The workload never reads a customer repository.

## Local viewer

Use the [browser test prerequisites](README.md#website-coverage).

```sh
CHROMIUM="$(command -v google-chrome)" node tests/viewer_stress.cjs
```

Chromium opens local files offline. The test imports pairs at 2 MiB with 512 files and 4,096 findings per side. It exercises both distributed findings and a single file containing all findings, at widths of 320 and 1,280 pixels. It measures operations through the next animation frame. A second sample one byte over the limit must fail. The next valid upload must work. Every clear must return to the original element count. Storage checks and unexpected requests also fail the run.

With concentrated findings, the page went from 33,779 elements to 1,581 when each side showed 50 at a time. Both proposals still expose finding 4,096. Inspect per-run timings and heap after garbage collection in the JSON output. Two imports per concentrated case are insufficient to predict latency on another device.
