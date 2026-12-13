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

Use top-level named functions or `const` arrows. A block can start with one Boolean `if` that returns early. End the block with a return. Keep both functions in the same file. The checker allows up to 32 direct calls per function. A helper must make no calls of its own. Unknown names, ambiguous bindings and unsupported statements leave the example incomplete, even on paths the input skips.
