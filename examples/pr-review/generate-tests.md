# Turn business examples into unit tests

A customer spends exactly €50 and should get free shipping. A reviewer can check that rule against a change with [business examples](README.md#check-free-shipping). To keep testing the actual function in a trusted checkout, generate a test suite from the same examples.

## Preview a suite

Run these commands from the root of this checkout. The first selects case 1 from [the contract](../../anti-slop.contracts.json). The second selects cases 2, 3 and 4.

```sh
python3 -m scorer.generate_tests examples/pr-review/checkout/pricing.py
python3 -m scorer.generate_tests examples/pr-review/checkout/shipping.ts
```

The generator reads the manifest and checks the target path. It prints source code, including the input values and expected answers, to standard output. It does not import, read or run the target module. Review the output before saving it or sharing a log. The same contract and file name produce the same suite.

## Run trusted code

Running a generated suite **executes the target module** and its imports. Only do this after reviewing and trusting that code. Keep untrusted pull requests in the [static review workflow](README.md). Save each suite in the project root using an unused name. A shell redirect can overwrite an existing file.

```sh
python3 -m scorer.generate_tests examples/pr-review/checkout/pricing.py > test_pricing.py
python3 -I test_pricing.py
python3 -m scorer.generate_tests examples/pr-review/checkout/shipping.ts > shipping.test.mjs
node --test shipping.test.mjs
```

Expect one passing Python test and three passing Node tests. In a disposable copy of [shipping.ts](checkout/shipping.ts), change `>=` to `>` and rerun `node --test shipping.test.mjs`. Only case 3 should fail. It covers the order at exactly 5,000 cents. The neighboring orders cost 4,999 and 5,001 cents.

## Test a Python import

The [invoice example](python-invoices.md) imports `free` from `shipping.py` in the project root. Isolated Python leaves that directory off its search path. In a trusted copy of the example with Anti-Slop installed, run the following from the root.

```sh
slop-code generate-tests invoice.py --project-imports > test_invoice.py
python3 -I -B test_invoice.py
```

The generated suite puts its directory first on the import path for the test class. Review the whole checkout first. A local file can take precedence over an installed module. Run each suite in a fresh process because Python caches imports. Without the flag, the suite leaves the import path alone.

All three tests should pass with `>=`. Change it to `>` in `shipping.py` and rerun the suite. Only `test_case_02` fails. The invoice charges 5,399 cents instead of 5,000.

## Use your own rule

Pass one file at a time with the exact path in the manifest. Use `--contracts policy.json` for a different manifest. Each test keeps its original case number. Regenerate the suite when the team changes an expectation. The generator creates no extra inputs and makes no guesses about missing answers.

| Target | Runner and scope |
| --- | --- |
| Python | Python 3.9+ with `unittest`. The suite loads a file using `run_path`. It preserves the order of keyword arguments and supports integer list results. Package-relative imports require a project-specific test harness. |
| JavaScript | Node 18+ with `node:test`. Use named exports and configure the project for ES modules. |
| TypeScript | The same Node suite imports the `.ts` file directly. Use Node 24 with built-in type stripping for erasable syntax, or adapt the import to your team's build. |

Use synchronous functions. A Boolean and the number 1 are distinct. A Python numeric answer can be an equal integer or float. Node treats negative zero as zero here. Test files contain the expected results, so they run independently of the manifest and the generator.

The command exits with 0 after printing a suite. Exit 2 means invalid input. Check the [manifest format](README.md#check-free-shipping), file selection and permissions. Use ordinary files without links. For target paths, use letters from A to Z, digits, underscores, dots, hyphens and forward slashes. Begin with a letter, digit or underscore and avoid hidden directories.
