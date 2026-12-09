It's correct and easy to read: it gets the shipped orders, newest first. A few things worth learning early:

**1. Name the columns instead of `SELECT *`**

```sql
SELECT id, customer_id, total, created_at
FROM orders
WHERE status = 'shipped'
ORDER BY created_at DESC;
```

`SELECT *` is fine for exploring, but in application code it fetches data you don't need and can break things when someone adds or renames a column.

**2. Add a `LIMIT` if you only need recent orders**

```sql
... ORDER BY created_at DESC
LIMIT 50;
```

Without it, you get every shipped order ever, which can be a lot of rows on a real table.

**3. Make the order deterministic**

If two orders have the same `created_at`, their order in the results can vary between runs. Add a tie-breaker:

```sql
ORDER BY created_at DESC, id DESC
```

**4. Think about an index on a big table**

An index on `(status, created_at)` lets the database find shipped orders and return them already sorted, instead of scanning and sorting the whole table.

**5. Check how `status` is stored**

The match is exact in most databases, so `'Shipped'` or `'shipped '` won't match. Worth confirming the values are consistent.

Good start. Next things to try are `JOIN` (to pull in customer names) and `GROUP BY` (for counts or totals per day).
