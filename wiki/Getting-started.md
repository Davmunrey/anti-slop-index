## Reproduce the booking error

Use a trusted copy of the main branch with Node.js 18+ and Python 3.9+. [Download the ZIP](https://github.com/Davmunrey/anti-slop-index/archive/refs/heads/main.zip), extract it and open a terminal in the folder containing `bin/` and `examples/`. All commands in these guides start there unless stated otherwise.

Run the held-seat example from the [interactive review](https://davmunrey.github.io/anti-slop-index/#playground). It needs no model key or linter.

```sh
node bin/anti-slop.cjs code cases --replay examples/booking/pair.json
```

```text
Local pair  matched  Business contracts only. No linters or sample code ran.
Original LOGIC001 on line 4
Correction no findings
```

**Why does a failing example say `matched`?** The [input file](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/booking/pair.json) contains two versions of `reserve`. The checker predicted 201 for the original and 409 for the correction. A match means it reproduced the bug and verified the fix for this input.

This file covers one call. Try changing the condition to `held` in the browser. The held seat is protected, but a sold seat becomes available. The [four-state table](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/booking/README.md#check-the-other-seats) shows why the guard needs `sold or held`.

If the command rejects `--replay`, check your source version. Use [v0.14.0](https://github.com/Davmunrey/anti-slop-index/releases/tag/v0.14.0) or later. If Node cannot find the script, check that your terminal is at the repository root.

## Check a README

```sh
node bin/anti-slop.cjs score examples/readme-review/draft.md examples/readme-review/edit.md
```

The draft triggers `W006` and `W007` on line 3. The edit scores zero. Try running the command printed in the [edited README](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/readme-review/edit.md) before publishing it. A writing score cannot tell you whether the instructions work.

Next, [write a business rule](https://github.com/Davmunrey/anti-slop-index/wiki/Business-rules) or [set up PR reviews](https://github.com/Davmunrey/anti-slop-index/wiki/Pull-request-reviews).
