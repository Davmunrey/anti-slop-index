# Review an assertion after its test file changes

A pull request changes the checkout calculation and updates its tests. The reviewer wants to know whether an assertion that passed before the change would still pass.

Consider this Python test in `test_pricing.py`.

```python
from pricing import total

def test_bill():
    assert total(1000, 100) == 900
```

The base version of `pricing.py` subtracts the discount. A proposal adds it. A second proposal rewrites the subtraction. Both authors add comments to the test. Compare the three local revisions from the project directory.

```sh
slop-code compare --base main --head proposal-a --against proposal-b
```

For the addition, look for `LOGIC002` on the changed return expression. Follow the test link to its line in the proposed revision. Check the assertion count for both proposals. A separate `S101` warning asks you to review the use of `assert` in the edited file.

## Find the test in a large pull request

Ask `/anti-slop tests` on a pull request. The answer links up to three distinct assertions that the checker predicts will fail. Each link points to the reviewed commit. Review the checkout before running any tests. If fewer than three assertions qualify, the remaining slots show checks for changed files.

In the comment and Actions summary, findings on changed lines still come first. Within each group, the reviewer puts one example of each credential or business rule before other rules, then shows distinct rules before repeats in the preview. For instance, twenty unused imports cannot push a `LOGIC002` regression out of the twelve visible findings on changed lines. The four suggestion slots also favor different rules. Review the summary for the remaining locations and check for a truncation notice.

## Check a Boolean boundary

Suppose shipping is free on orders of 5000 cents or more. The checker can use these assertions directly.

```python
from pricing import ships_free

def test_shipping():
    assert not ships_free(4999)
    assert ships_free(5000)
    assert ships_free(5001) is True
```

Changing `return cents >= 5000` to `return cents > 5000` breaks the middle assertion. Changing the function to return the integers 0 and 1 breaks only the last assertion. Python treats 1 as true in a condition, but `1 is True` fails.

Bare calls and `not` require a Boolean result in the base revision. The checker also accepts `is` and `is not` with a Boolean literal, and `==` with an integer or Boolean literal. The literal may appear on either side of the comparison. Keep the arguments literal too.

## What counts as evidence

- The checker reads the two Git snapshots. It never imports or runs the project.
- It compares untouched Python tests first. An edited test can also supply evidence when the same plain test function keeps the same literal assertion and direct import. Comments, line moves and formatting may change. Copying an assertion cannot increase its count.
- A finding requires a matching prediction on the base version and a failing prediction on the proposal. The checker must be able to trace the change to one file.
- A changed expectation, reordered keyword arguments, an ambiguous import or an unsupported expression can leave a claim unchecked. A zero count gives no assurance. Review changes in expected behavior and use independent examples in [anti-slop.contracts.json](../../anti-slop.contracts.json) for critical requirements.

The checker considers up to 32 modified Python modules for prior versions and attempts up to 64 assertions across both kinds of test files. Other read and analysis limits also apply. Run the actual tests in a trusted environment.
