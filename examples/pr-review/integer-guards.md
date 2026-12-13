# Check integer conditions at function entry

A free plan allows exports from 1 to 100 rows. This Java method accepts every integer, including 0 and 101. Save it as `Exports.java`.

```java
class Exports {
    boolean allow(int rows) {
        if (rows >= 1 || rows <= 100) return true;
        return false;
    }
}
```

From a trusted checkout, use a virtual environment with the optional parser installed. The [PR review workflow](../../.github/workflows/review.yml) pins its own scanner revision. A local checkout can contain checks newer than that revision.

```sh
python3 -m pip install --only-binary=:all: ast-grep-py==0.51.4
ANTI_SLOP_AST=1 node bin/anti-slop.cjs code verify Exports.java
```

Expect `RANGE002` on line 3 at the logical operator. Change `||` to `&&` and repeat. The warning clears. Check 0, 1, 100 and 101 in your application to confirm that the policy is right.

## Two mistakes to look for

| Language | Condition | Result | Control |
| --- | --- | --- | --- |
| Java | `rows >= 1 \|\| rows <= 100` | Always true | `rows >= 1 && rows <= 100` |
| C# | `rows > 99 && rows < 100` | Always false | `rows >= 99 && rows < 100` |
| Go | `100 <= rows && rows < 100` | Always false | `100 <= rows && rows <= 100` |
| Rust | `rows == 0 \|\| rows != 0` | Always true | `rows == 0 \|\| rows != 1` |
| PHP | `$rows > -1 && $rows < 0` | Always false | `$rows >= -1 && $rows < 0` |

`RANGE001` means the branch cannot run for any combination of integer inputs. `RANGE002` means the condition accepts all combinations. The report points to the outer logical operator and leaves out parameter names and values.

## Trace a rule across two parameters

A dispatcher rejects a shipment when the order has fewer than two items or the parcel is ten days old. A change accidentally adds the opposite requirement to the same guard.

```go
package shipping

func reject(items int, days int64) bool {
    if (items < 2 || days == 10) && (items >= 2 && days != 10) {
        return true
    }
    return false
}
```

The left side needs at least one of the conditions that the right side rules out. Expect `RANGE001` at the outer `&&`. Remove the right side to restore the stated policy. Test `(1, 9)`, `(2, 10)` and `(2, 11)`. Only the last shipment should pass.

The checker evaluates each threshold and both adjacent integers. These points cover every region where the comparisons have the same truth value. It combines the points for each parameter independently. If two combinations give different answers, the condition can go either way. The checker cannot tell whether that behavior matches your policy.

## Scope

The check needs an initial `if`. It accepts nested comparisons joined by `&&` and `||`, with optional `!` on groups or comparisons. Each comparison must use a plain integer parameter and a signed decimal literal of up to nine digits. Either operand order works. Supported parameter types are `int` and `long` in Java and C#, `int`, `int32` and `int64` in Go, `i32`, `i64` and `isize` in Rust, and `int` in PHP.

The [pair tests](../../tests/test_verify_ranges.py) and [compound tests](../../tests/test_ranges_flow.py) cover both outcomes and nearby corrections in all five languages. The checker skips a whole guard above 64 comparison and logical operations or 256 combinations of input values. The parser reads one file up to 128 KiB. It cannot resolve types defined in another file. It skips calls, properties, floating point inputs, later conditions and Go initializers. Without the parser, the lexical checks still run. Look for `integer guards` in the checks list before relying on this result.
