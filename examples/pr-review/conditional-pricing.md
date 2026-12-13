# Check a shipping fee in cents

Shipping costs €3.99 below €50. A customer who spends exactly €50 qualifies for free shipping. The [Boolean example](README.md#check-free-shipping) checks eligibility. Here we also check the amount charged.

Install this checkout in a virtual environment with `python3 -m pip install .` and put Oxlint on your path. In an empty directory, save this as `fee.ts`.

```ts
export const fee = (total: number, threshold: number): number =>
  total > threshold ? 0 : 399;
```

Save these three orders as `anti-slop.contracts.json`.

```json
{
  "version": 1,
  "cases": [
    {"file": "fee.ts", "function": "fee", "args": [4999, 5000], "expected": 399},
    {"file": "fee.ts", "function": "fee", "args": [5000, 5000], "expected": 0},
    {"file": "fee.ts", "function": "fee", "args": [5001, 5000], "expected": 0}
  ]
}
```

Run `slop-code verify --contracts anti-slop.contracts.json fee.ts`. Expect one `LOGIC001` finding at line 2 for example 2. Change `>` to `>=` and rerun. All three examples should pass.

The checker reads both arms of the conditional and evaluates only the selected arm for each order. Use Boolean conditions in JavaScript and TypeScript. Numeric conditions and property access can leave the review incomplete. Run your checkout tests to check the final bill.

## Check a half-cent charge

A service charges 1% on positive orders, capped at €3. It waives the fee for some customers. At €10.50 the fee is 10.5 cents. The seller expects 11 cents, but `Math.floor` gives 10. Replay [the example and its correction](fee-rounding.json) from the checkout.

```sh
node bin/anti-slop.cjs code cases --replay examples/pr-review/fee-rounding.json
```

Expect one `LOGIC001` finding on line 4 and none after switching to `Math.round`. Check the policy for refunds too. JavaScript rounds ties toward positive infinity, so `Math.round(-1.5)` gives `-1`.

The checker recognizes numeric calls to `Math.round`, `Math.floor`, `Math.ceil`, `Math.trunc`, `Math.abs`, `Math.min` and `Math.max`. It assumes the standard built-ins. An explicit local binding for `Math` can prevent a prediction. Custom rounding rules and changes to globals need runtime tests.

## Check a CRM export limit

Free accounts can export up to 100 contacts per batch. Pro accounts can export 101 too. This version refuses exactly 100 for free accounts. Save it as `contacts.ts`.

```ts
function withinLimit(rows: number): boolean {
  return rows < 100;
}

export function canExport(rows: number, pro: boolean): boolean {
  if (pro) return true;
  return withinLimit(rows);
}
```

Save the policy in `contacts.json`. The last two examples check the same batch size on different plans.

```json
{
  "version": 1,
  "cases": [
    {"file": "contacts.ts", "function": "canExport", "args": [99, false], "expected": true},
    {"file": "contacts.ts", "function": "canExport", "args": [100, false], "expected": true},
    {"file": "contacts.ts", "function": "canExport", "args": [101, false], "expected": false},
    {"file": "contacts.ts", "function": "canExport", "args": [101, true], "expected": true}
  ]
}
```

Run `slop-code verify --contracts contacts.json contacts.ts`. Example 2 produces `LOGIC001` at the return expression in `canExport` on line 7. Follow the call to line 2. Change `<` to `<=` and rerun. All four examples should pass.

Two equivalent return expressions are `pro || withinLimit(rows)` and `pro ? true : withinLimit(rows)`. The checker also accepts `&&`. Logical operators only evaluate the right operand when needed.

Use top-level named functions or `const` arrows. Keep both functions in the same file. The checker allows up to 32 direct calls per function, including supported `Math` calls. A helper can use these built-ins but cannot call another helper. Unknown names, ambiguous bindings and unsupported statements leave the example incomplete, even on paths the input skips.

## What happens when a Pro account is suspended?

A suspended account must lose export access on every plan. In [this TypeScript example](suspended-export.json), the function grants Pro access before it checks whether the account is active. Replay both versions from the checkout.

```sh
node bin/anti-slop.cjs code cases --replay examples/pr-review/suspended-export.json
```

For 101 rows on a suspended Pro account, the original returns `true` on line 2. Expect `LOGIC001` there. Moving `if (!active) return false;` above the plan check fixes this case. The checker follows the first matching return and reads the remaining branches for syntax. A block can start with up to 32 Boolean `if` or `else if` guards that each return a value. End the block with a fallback return, optionally inside an `else` branch.

## Follow a calculation through local constants

A function or braced branch can assign intermediate values with `const`. The checker reads declarations in order and keeps branch bindings local. For example, a rule can compute a fee, return early for a waived charge and cap the result on the final line. It accepts up to 32 local names per function. Reassignment, uninitialized names and ambiguous helper references make the prediction unavailable. See the [JavaScript and TypeScript cases](../../tests/test_business_js_flow.py).
