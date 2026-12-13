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

The checker reads both arms of the conditional and evaluates only the selected arm for each order. It accepts Boolean conditions in simple JavaScript and TypeScript arrow expressions. Numeric conditions, function calls and property access can leave the review incomplete. Run your checkout tests to check the final bill.
