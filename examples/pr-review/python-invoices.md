# A shipping change can break an untouched invoice

A customer spends €50 and qualifies for free shipping. A change to the shipping module adds €3.99 to the invoice. The pull request leaves the invoice and its three examples alone.

## Reproduce the review

Use a disposable Git repository with an installed checkout of Anti-Slop and Ruff on your path. Start with these three files at its root. Keep the amounts in cents.

**shipping.py**

```python
def free(total):
    return total >= 5000
```

**invoice.py**

```python
from shipping import free

def invoice(total):
    return total if free(total) else total + 399
```

**anti-slop.contracts.json**

```json
{
  "version": 1,
  "cases": [
    {"file": "invoice.py", "function": "invoice", "args": [4999], "expected": 5398},
    {"file": "invoice.py", "function": "invoice", "args": [5000], "expected": 5000},
    {"file": "invoice.py", "function": "invoice", "args": [5001], "expected": 5001}
  ]
}
```

Commit the files together. Change `>=` to `>` in the shipping rule and commit that one edit. Run the [two-revision review](README.md#compare-two-revisions).

```sh
slop-code compare --base HEAD~1 --head HEAD
```

Expect one finding, `LOGIC001` at line 2 in `shipping.py`. The caller link points to line 4 in `invoice.py`. Example 2 returns too much. Both neighboring amounts still pass. Reverse the revisions to check the correction.

## What the result covers

PR reviews and local comparisons use verified Git snapshots. The checker follows one imported function. It accepts a named import such as `from .shipping import free as eligible` or a direct module call such as `shipping.free(total)` after `import shipping`. With `import shop.shipping as rates`, call `rates.free(total)`. A local helper can make the call. Chained attributes and dynamic lookups fall outside this check.

The checker follows up to eight nested calls and 32 calls per prediction. It considers packages and modules under the repository root and `src/`. It never imports or runs the project.

To attribute a new failure to a supplier, the caller must be unchanged and the same input must have passed in the base revision. Missing or ambiguous suppliers, multiple possible call sites for a failure and pre-existing failures leave the affected check incomplete. One review can read up to 32 distinct supplier blobs totaling 2 MiB. The checker limits repeated predictions to 8 MiB of source.

A [local replay](../maintenance/#trace-a-shipping-fee-into-a-python-invoice) has only the supplied snippets. Keep its helpers in the same file.
