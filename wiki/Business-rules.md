## Catch a €3.99 error on a €50 order

The shop promises free shipping from €50. A patch changes `>=` to `>`. [Try three totals](https://davmunrey.github.io/anti-slop-index/#shipping-title) and find the one receipt that changes.

| Order | Expected fee | Fee with the patch |
| --- | ---: | ---: |
| €49.99 | €3.99 | €3.99 |
| €50.00 | €0 | €3.99 |
| €50.01 | €0 | €0 |

From the [source folder](https://github.com/Davmunrey/anti-slop-index/wiki/Getting-started), replay the [fee calculation](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/maintenance/fee.json). The example uses integer cents.

```sh
node bin/anti-slop.cjs code cases --replay examples/maintenance/fee.json
```

Look for `Original LOGIC001 on line 2` and `Correction no findings`. Both versions should charge zero for an order of 5,000 cents. The original charges 399.

## Make the rule part of a PR review

The checkout calls a Boolean function, `shipsFree`. [The contract file](https://github.com/Davmunrey/anti-slop-index/blob/main/anti-slop.contracts.json) passes both the total and the threshold. Its third example covers equality.

```json
{
  "file": "examples/pr-review/checkout/shipping.ts",
  "function": "shipsFree",
  "args": [5000, 5000],
  "expected": true
}
```

Put this object in the `cases` array of a version 1 `anti-slop.contracts.json` at your repository root. Adapt the path and function to your project. Add both neighbors and land the expectations on the base branch before reviewing a change. The [local verification guide](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/pr-review/README.md#check-free-shipping) includes the required linters.

When [comparing two proposals](https://github.com/Davmunrey/anti-slop-index/wiki/Team-console), **Base example 3** always points back to the original requirement. If the checker reports **Unknown**, it could not predict the result. Run a focused test against the implementation. Keep runtime tests for calls that depend on a database, time or external services.
