# Try three Python boundary checks

From the root of a trusted clone of `main`, run this in Bash with Node 18+, Python 3.9+ and Ruff on your PATH. The example uses a temporary file and removes it on exit.

```sh
(
  work=$(mktemp -d) || exit 1
  trap 'rm -f "$work/batch.py" && rmdir "$work"' EXIT
  cat > "$work/batch.py" <<'PY'
def percent_shipped(sent, ordered):
    return 100 * sent // ordered

def starts_with_digit(label):
    return label[0].isdigit()

def odd_part(units: int):
    while units and units % 2 == 0:
        units /= 2
    return units
PY
  node bin/anti-slop.cjs code verify "$work/batch.py"
)
```

Expect three suggestions, zero findings and exit code 0. The checker reads the code without running it. Check the inputs below against your own requirements.

| Suggestion | Input to try | What happens |
| --- | --- | --- |
| `PY-ZERO001` | `percent_shipped(0, 0)` | Python raises `ZeroDivisionError`. Decide whether an empty order should have a percentage. |
| `PY-INDEX001` | `starts_with_digit("")` | Python raises `IndexError`. If empty labels are valid, try `return bool(label) and label[0].isdigit()`. |
| `PY-PRECISION001` | `odd_part(2 * (2**53 + 1))` | True division rounds the first quotient down to an even number. The loop returns `1.0` instead of `9007199254740993`. Try `//=` for exact integer division. |

In a Python shell, compare `(2**54 + 2) / 2` with `(2**54 + 2) // 2`. Only the second result stays odd.

The checks recognize specific syntax. They cannot tell whether callers allow an empty label or how large an order can get. The review shows up to ten Python boundary suggestions per file.

When reviewing a GitHub diff, the scanner gives added lines priority before applying the ten-suggestion limit. If a patch is missing or its counts disagree, it keeps source order and reports the scope as unknown. The comment previews four suggestions across the whole PR. Look in the Actions summary for the rest and check for a limit warning.

For repeated code, the scope of `DUP001` refers to the first line of the second block. An edit farther down the block can still matter. Compare both linked locations.

## What the checker follows

The reviewer reads Python syntax without importing the project. It follows some local assignments through arithmetic, counts and filtering. For example, a guard on the original rows can still leave an empty list after filtering. A loop that repeatedly divides an integer can lose a factor after the first conversion to a float.

The suggestions cover some first, last and calculated positions. They can also follow totals through a simple accumulator or a ratio, and a quotient through rounding. The checker can miss a change to an object inside a loop, calls to helpers, dynamic dispatch or a guard that covers only part of the input range. It cannot infer your policy for empty inputs, rounding ties or refunds.

[Repeat the measurements](../../evals/results/2026-12-13-boundary-control/#compare-the-next-revision-on-new-inputs) on both sides of each change. Keep warnings on corrected code separate from matches on the original.

The precision check also considers binary floating point in conversions, fractional scales and integer decisions. The divisor check covers selected modulo operations, in-place changes, reductions and counts that can become zero after a guard. The index check follows more slices, removals, nested rows and filtered iterables. Each check can miss indirect effects or warn about an input your application forbids. Review the [results on fresh examples](../../evals/results/2026-12-13-boundary-control/#two-more-rounds-with-frozen-inputs).

## Does the next step make progress?

For a function that halves a count, try an input of one. If the function rounds up and only stops at zero, it can call itself with one indefinitely.

```python
def drain(count: int):
    if count == 0:
        return 0
    return drain((count + 1) // 2)
```

`RECURSE001` proposes a small argument list that reaches the same direct call without changing its inputs. Check that the input belongs to the domain. The model tries nonnegative integers from zero to two, at most four parameters, and a small set of comparisons and arithmetic operations. It also checks simple Java, C#, Go, JavaScript and TypeScript declarations with the optional parser enabled. Java supports a single-element integer array. An unknown operation on the modeled path stops the check.

`PY-PROGRESS001` looks for repeated integer state in small Python loops. It can miss longer cycles, indirect recursion, and loops that call helpers. Both suggestions are non-blocking. They never run the submitted code. See the [paired comparison](../../evals/results/2026-12-13-quixbugs/) for examples and misses.
