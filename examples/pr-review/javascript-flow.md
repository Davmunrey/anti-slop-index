# Test a missing match before editing an array

Call a removal function twice with the same input. Does the second call remove the last remaining record?

```js
export function remove(items, key) {
  const pos = items.findIndex(item => item.key === key)
  items.splice(pos, 1)
}
```

When the search fails, the index is minus one. For a nonempty array the splice removes the last item. Check for a nonnegative index before removing. Test a match at index zero too.

The reviewer uses the optional syntax parser on files up to 128 KiB. It suggests tests without executing the submitted code. With the parser and Oxlint installed, set `ANTI_SLOP_AST=1` and run `slop-code verify -- file.js`. Look for the following suggestions.

| Rule | What to try |
| --- | --- |
| JS-LOOKUP001 | Omit a match, then put the match first. Check the index, removal or property access. |
| JS-ASYNC001 | Resolve the predicate to false. Check whether a synchronous array operation uses the promise as a truthy value. |
| JS-CALLBACK001 | Follow both the error path and the continuation. Count how many times the completion handler runs. |
| JS-DATE001 | Run the same offset calculation on a UTC host and one whose clocks change. Keep the destination fixed. |
| JS-NUMERIC001 | Supply a question mark to a numeric range check. Ordered comparisons with NaN are false. |
| JS-VARIANT001 | Supply a string, a list and an empty list. Check the receiver before a method call. |

The rules follow selected local branches and aliases. A custom collection can define different behavior. The checks can miss dynamic dispatch, long functions, values crossing files and effects inside other handlers. Suggestions alone do not fail a review. When there are many, GitHub gives added lines priority if the patch is complete.

## Why a time zone test can fail on just one machine

A program can format a time for another zone and then parse that display string as a local date. [ECMAScript](https://tc39.es/ecma262/multipage/numbers-and-dates.html#sec-date.parse) gives no guarantee that this recovers the original instant. The [host offset](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Date/getTimezoneOffset) can change between the two times.

The [regression test](../../tests/test_js_date.py) uses a fixed destination in Barbados. In a separate Node 24 reproduction, the calculation returned −240 minutes on March 29, 30 and 31 of 2025 with the host set to UTC. In Berlin it returned −180 on March 30. The reviewer points to the parse and suggests checking both hosts. Display alone gives no such advice. See the [Day.js test](https://github.com/iamkun/dayjs/blob/e27ee8021a512b5770ffe683e010830bb9b6fb6d/test/plugin/timezone.test.js#L374-L386) for the original failure.

## Recover a test from history

In a trusted clone with local Git history, compare two commits.

```sh
slop-code compare --base HEAD~1 --head HEAD --history --impact
```

When the proposed file exactly restores the previous bytes at the same path, the history check looks for a test changed with the earlier edit. It considers the last 32 first-parent commits from the base, skips merges and stops at resource limits. A shallow clone can hide older changes. Look under `history` in JSON for the number of changes examined, the limit flag and the suggested test paths.

The test may have moved. Inspect it at the reported commit before relying on it. A match can be an intentional rollback. Partial rewrites and renamed files fall outside the check.

See the [independent examples](../../evals/results/2026-12-13-js-flow/) and the [historical comparisons](../../evals/results/2026-12-13-projects/).
