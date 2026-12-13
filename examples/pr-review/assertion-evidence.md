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

## What counts as evidence

- The checker reads the two Git snapshots. It never imports or runs the project.
- It compares untouched Python tests first. An edited test can also supply evidence when the same plain test function keeps the same literal assertion and direct import. Comments, line moves and formatting may change. Copying an assertion cannot increase its count.
- A finding requires a matching prediction on the base version and a failing prediction on the proposal. The checker must be able to trace the change to one file.
- A changed expectation, reordered keyword arguments, an ambiguous import or an unsupported expression can leave a claim unchecked. A zero count gives no assurance. Review changes in expected behavior and use independent examples in [anti-slop.contracts.json](../../anti-slop.contracts.json) for critical requirements.

The checker considers up to 32 modified Python modules for prior versions and attempts up to 64 assertions across both kinds of test files. Other read and analysis limits also apply. Run the actual tests in a trusted environment.
