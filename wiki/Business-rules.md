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

## Follow a charge across files

Install the current CLI from a trusted source checkout with `python3 -m pip install .` in a virtual environment. In [the Python invoice walkthrough](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/pr-review/python-invoices.md), commit three files in a disposable repository. Then change only `shipping.py` from `>=` to `>` and commit it. With Ruff on your path, run this in the example repository.

```sh
slop-code compare --base HEAD~1 --head HEAD
```

Check for `LOGIC001` at `shipping.py` line 2. Follow the caller link to `invoice.py` line 4. The €50 invoice passed before the edit. The comparison needs that evidence to attribute a new failure to the imported rule. Ambiguous imports can leave the result incomplete.

## Generate tests for the shipping rule

Back in the Anti-Slop checkout, preview the tests for the TypeScript example.

```sh
slop-code generate-tests examples/pr-review/checkout/shipping.ts
```

Expect cases 2, 3 and 4 for €49.99, €50 and €50.01. The preview prints contract inputs and answers. Keep it private. Running the suite executes the module and its imports. For trusted code, [save and run the suite](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/pr-review/generate-tests.md) with Node 24. Changing `>=` to `>` in a disposable copy should fail only case 3.

## Check another boundary

To check CRM exports, open `examples/pr-review/repair` and run `slop-code repair export.ts --patch` and `slop-code repair export.ts --json`. Check that only example 2 fails at 100 contacts. Inspect the proposed `<=` and confirm that `rechecked` equals 4. To change one local file, [apply the reviewed edit](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/pr-review/repair/README.md#apply-a-reviewed-edit) with `--apply` and the exact `proposed_sha256` from the preview.

[Try a Java export check](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/pr-review/integer-guards.md). With the optional parser enabled, `RANGE001` marks an impossible condition and `RANGE002` one that always holds. This covers selected entry conditions in Java, C#, Go, Rust and PHP.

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
