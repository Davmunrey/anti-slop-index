# Follow 48 fixes across six repositories

Six reviewers each selected eight historical fixes with a changed regression test. They read the history, the original source, the change and the tests before the first measurement. The [manifest](pairs.json) pins one production file per fix, its parent, both Git objects, a test path and the original lines where a diagnostic could help. Its SHA-256 digest covers all 48 rows. The public cases now belong to the development data.

The [previous reviewer](https://github.com/Davmunrey/anti-slop-index/commit/76a5652e70fb6fb29db69ed55556e1afdc8e5091) had zero matching signals on the labelled lines. The first new scan and the final scan both produced two suggestions. Neither reviewer produced a blocking finding on those lines.

| Project | Pairs checked | Matching suggestions | Fixes with a signal on an edited line |
| --- | ---: | ---: | ---: |
| Angular | 8 | 1 | 0 |
| ESLint | 8 | 0 | 0 |
| Node.js | 8 | 0 | 2 |
| VS Code | 8 | 0 | 0 |
| Vite | 8 | 0 | 0 |
| Vue | 8 | 1 | 0 |

Both matches came from a lookup that can return a negative index.

- In [Angular](https://github.com/angular/angular/commit/a5acd1611ae38a77a61101224fcd2dcea47862cd), repeating cleanup could remove a different listener. Check that removing an absent listener leaves the others intact.
- In [Vue](https://github.com/vuejs/core/commit/374a046fd4445af9ab3a7d573f951344c5b84ac9), a component could have no position in the active block. Writing to index minus one fails to insert the clone into the array.

The rules missed 46 changes. The sample includes ordering, program state, lifecycle and compatibility issues. It is small and deliberately selected. No maintainer tests ran. The reviewer saw one file at a time, without the expected cause or test. The evaluator counts a candidate if a signal at a labelled location disappears throughout the fix and the edited lines of the fix have no other signals. Two Node.js corrections had signals on edited lines. Those require separate review. Across the sample, 24 corrected files had at least one signal somewhere.

## Repeat the comparison

Use Git with `--no-lazy-fetch`, Python 3.9+, Oxlint 1.97.0 and ast-grep-py 0.51.4. Start at the Anti-Slop root. For a full local history clone the six projects as bare repositories. The Git data can be large. Existing local mirrors with the same names also work.

```sh
work=$(mktemp -d)
for item in angular/angular:angular eslint/eslint:eslint microsoft/vscode:vscode nodejs/node:node vitejs/vite:vite vuejs/core:vue
do
  git clone --bare "https://github.com/${item%:*}.git" "$work/large-${item#*:}.git"
done
testdir=evals/results/2026-12-13-projects
ANTI_SLOP_AST=1 python3 -I "$testdir/check.py" "$work" > "$work/projects.json"
python3 -I "$testdir/check.py" "$work" --reversals > "$work/reversals.json"
```

[The offline runner](check.py) verifies the first parent, the changed test path, both source identities and the labelled lines. It reads raw Git objects without checking out or running the external programs. Exit 2 means missing data or tools. Check unsupported counts on every run. Results contain IDs, counts, rules and locations. Use the commit IDs in the manifest to inspect the upstream sources and their licenses.

## Can the tool retrieve a test for a reversal?

The second command simulates restoring each old file in full, with the corresponding fix as the starting revision. This gives the reviewer the history including the correction. It looks for the earlier change and a test edited with it. The opposite file order acts as a control.

Initially the reviewer suggested 44 tests and retrieved the labelled test and commit 43 times. After examining ambiguous paths and improving test selection, it suggested 47 and matched 46. One Vite change pointed to another test and one Vue change had a tie. The opposite order produced zero suggestions. All 48 history searches had limited depth. These numbers measure retrieval on known reversals only. They give no credit toward detecting new defects.

## A separate check on six Day.js changes

After [#226](https://github.com/Davmunrey/anti-slop-index/pull/226), we tried one more project. We fixed the six inputs, old lines, expected behavior and tests in [dayjs.json](dayjs.json) before running the scanner. Its SHA-256 digest is `ddc313681fa6ce45cf3ef3287f9816a53fde783071394b9452b6dfe33e882f9e`. The scanner tree in [88ee2de](https://github.com/Davmunrey/anti-slop-index/commit/88ee2dea03be29dab91f4b96fa9831d2bcfbe04c) matches the review head in the manifest.

The scanner checked all six pairs and missed all six defects. No corrected file raised a signal. With no alerts, this sample cannot estimate precision. It covers one library and several changes concern time zones. Keep the results separate from the 48 pairs and use fresh changes for the next measurement.

| Regression test | What the original did wrong |
| --- | --- |
| [Spring clock change](https://github.com/iamkun/dayjs/blob/e27ee8021a512b5770ffe683e010830bb9b6fb6d/test/plugin/timezone.test.js#L382) | A change of offset on the host affected a fixed-offset destination. |
| [Updating one format](https://github.com/iamkun/dayjs/blob/99691c5f3bd1371d3b763d5f9dfaed9a1945a477/test/plugin/updateLocale.test.js#L72) | Changing one nested format lost a sibling setting. |
| [Italian relative time](https://github.com/iamkun/dayjs/blob/9e9f76cf117fa834260b30193434bc4481b4b6be/test/locale/it.test.js#L41) | A relative time had an extra space after an apostrophe. |
| [Cloning a date](https://github.com/iamkun/dayjs/blob/fefdcd4b6b807786f65139b6dd801e0014d7dc6f/test/plugin/utc-utcOffset.test.js#L153) | A clone could show a different time after an offset change. |
| [Switching locale](https://github.com/iamkun/dayjs/blob/d0e6738a66e1b65d3706aad2f9168ebb43d4f887/test/timezone.test.js#L85) | Changing the locale could shift midnight in UTC. |
| [Week boundary](https://github.com/iamkun/dayjs/blob/4f4501256fa1bc72128aae1d841bbd782df86aed/test/plugin/timezone.test.js#L322) | The first day of the week could follow the wrong locale. |

Run this from the Anti-Slop root with the tools above. It reads a bare Git mirror and runs only the local evaluator. The upstream tests supply the expected behavior.

```sh
work=$(mktemp -d)
git clone --bare https://github.com/iamkun/dayjs.git "$work/large-dayjs.git"
ANTI_SLOP_AST=1 python3 -I - "$work" <<'PY'
import hashlib, json, runpy, sys
from pathlib import Path
folder = Path(sys.argv[1])
study = Path("evals/results/2026-12-13-projects")
raw = (study / "dayjs.json").read_bytes().replace(b"\r\n", b"\n")
assert hashlib.sha256(raw).hexdigest() == "ddc313681fa6ce45cf3ef3287f9816a53fde783071394b9452b6dfe33e882f9e"
runner = runpy.run_path(str(study / "check.py"))
runner["REPOS"]["iamkun/dayjs"] = "dayjs"
assert runner["REVIEW"]["verify"].inspect_types("sample.ts", "function sample() { return 1 }")
cases = []
for row in json.loads(raw)["rows"]:
    test = row["commit"] + ":" + row["test"]
    assert runner["git"](folder / "large-dayjs.git", "rev-parse", test).strip() == row["test_oid"]
    assert sorted(runner["inputs"](folder, row)[2]) == row["added"]
    cases.append(runner["evaluate"](folder, row))
totals = runner["summarize"](cases)
print(totals)
assert totals["checked"] == len(cases) == 6
PY
```

If a rule starts firing, inspect each location against the linked test before counting a match.

## What does an author see on a correction?

We rendered one corrected file from each of the 48 pairs as a separate review. This simulation uses the real patch and a neutral PR number. It omits unchanged callers and other files. At [the earlier checkpoint](https://github.com/Davmunrey/anti-slop-index/commit/c36959bcdad154aafdd22f14a7614596e1b5e465) none had both explanation headings. [The later scanner](https://github.com/Davmunrey/anti-slop-index/commit/bbec5fda53397305e7967267c674af002d31be3b) showed both the reason for the result and the reason for the suggested check in all 48 comments and summaries.

Specific descriptions rose from eight to 18. Fifteen point to an edited condition and three count declarations. The other 30 offer general source guidance. The same 24 whole files still required review in both runs. A warning elsewhere in a file can cause that outcome. These counts measure what the reader sees. They give no credit toward detecting defects.

Use the six mirrors and tools from [the comparison](#repeat-the-comparison). Run from the repository root with the mirror folder in `work`.

```sh
ANTI_SLOP_AST=1 python3 -I - "$work" <<'PY'
import os, runpy, sys
from collections import Counter
from pathlib import Path
study = runpy.run_path("evals/results/2026-12-13-projects/check.py")
from scorer import pr_bot, pr_comment, pr_scan, verify

assert verify.inspect_types("sample.ts", "function sample() { return 1 }")
folder = Path(sys.argv[1])
counts = Counter()
manifest = study["manifest"]
for row in manifest():
    project = row["repo"]
    root = folder / ("large-" + study["REPOS"][project] + ".git")
    _, source, added = study["inputs"](folder, row)
    diff = study["git"](root, "diff", "--no-ext-diff", "--no-textconv", "--no-color",
                        "--diff-algorithm=myers", "--indent-heuristic", "--inter-hunk-context=0",
                        "-U0", row["before"], row["after"])
    patch = diff[diff.index("@@ -"):]
    lines = patch.splitlines()
    entry = dict(filename=row["path"], status="modified", patch=patch,
                 additions=sum(s.startswith("+") for s in lines),
                 deletions=sum(s.startswith("-") for s in lines))
    item = verify.review_bytes(row["path"], source.encode())
    assert item["status"] in ("passed", "findings")
    for issue in item["findings"] + item.get("advice", []):
        issue["scope"] = "changed" if issue["line"] in added else "context"
    change = item["change"] = pr_scan._describe(entry)
    report = dict(files=[item], sha=row["commit"], removed=0, unscanned=0)
    os.environ["GITHUB_REPOSITORY"] = project
    comment = pr_comment.render(report, 7, project)
    summary = "\n".join(pr_bot._summary_rows(report))
    counts["checked"] += 1
    counts["explained"] += all("**Why this result**" in text and "**Why it matters**" in text
                              for text in (comment, summary))
    counts["specific"] += change["summary"] != "Changed a source file."
    counts["blocked"] += pr_comment.needs_review(report)
    if "line" in change:
        assert change["line"] in added
        counts["linked"] += 1
print(dict(counts))
PY
```

## Day.js after tuning

On the six Day.js changes, the later scanner gives [one suggestion](../../../examples/pr-review/javascript-flow.md#why-a-time-zone-test-can-fail-on-just-one-machine) at the reparse on line 99 in the first original. Five defects still have no matching signal. All six corrections are clean. The team had seen these cases before changing the scanner.

## Five more Day.js changes

After implementing the time zone suggestion, we froze [five different fixes](dayjs-followup.json) before scoring them. The file records the selection, expected results and test lines. It covers language rules, fractional seconds, instances from a second module and null inputs. It has no repeat of the offset calculation. Both [the earlier scanner](https://github.com/Davmunrey/anti-slop-index/commit/99ec60423306a39eb83c40a104a250c772fe280a) and [the new one](https://github.com/Davmunrey/anti-slop-index/commit/bbec5fda53397305e7967267c674af002d31be3b) checked all five pairs. Both missed all five defects and flagged none of the corrections. With no alerts, precision is undefined. This small sample comes from the same library. Keep it separate from the six development cases.

Use the Day.js mirror above. Pass its parent directory as `work`.

```sh
ANTI_SLOP_AST=1 python3 -I - "$work" <<'PY'
import hashlib, json, runpy, sys
from pathlib import Path
folder = Path(sys.argv[1])
study = Path("evals/results/2026-12-13-projects")
raw = (study / "dayjs-followup.json").read_bytes().replace(b"\r\n", b"\n")
assert hashlib.sha256(raw).hexdigest() == "8a8c792c38d01e148a904553db4dc4c581e4d6dc48bdc2520595eae2bdc5f4e8"
runner = runpy.run_path(str(study / "check.py"))
runner["REPOS"]["iamkun/dayjs"] = "dayjs"
assert runner["REVIEW"]["verify"].inspect_types("sample.ts", "function sample() { return 1 }")
cases = []
for row in json.loads(raw)["rows"]:
    test = runner["source"](folder / "large-dayjs.git", row["test"], row["commit"], row["test_oid"])
    assert all(1 <= n <= len(test.splitlines()) for n in row["test_lines"])
    assert sorted(runner["inputs"](folder, row)[2]) == row["added"]
    cases.append(runner["evaluate"](folder, row))
totals = runner["summarize"](cases)
print(totals)
assert totals["checked"] == len(cases) == 5
PY
```
