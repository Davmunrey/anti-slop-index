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
