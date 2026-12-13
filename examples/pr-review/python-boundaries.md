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
