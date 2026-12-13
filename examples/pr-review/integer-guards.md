# Check the first condition on an integer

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

`RANGE001` means the branch cannot run for any integer. `RANGE002` means the condition accepts every integer. The checker compares each boundary and its two neighbors. Outside those transitions, neither comparison changes its answer. The report names the operator's location and leaves out the parameter name and values.

## Scope

The check needs an initial `if` with two comparisons joined by `&&` or `||`. Both compare the same plain parameter with signed decimal literals of up to nine digits. Either operand order works. Supported parameter types are `int` and `long` in Java and C#, `int`, `int32` and `int64` in Go, `i32`, `i64` and `isize` in Rust, and `int` in PHP.

The [tests](../../tests/test_verify_ranges.py) cover both outcomes and nearby corrections in all five languages. The parser reads one file up to 128 KiB. It cannot resolve types defined in another file. It skips calls, properties, floating point inputs, later conditions and Go initializers. Without the parser, the lexical checks still run. Look for `integer guards` in the checks list before relying on this result.
