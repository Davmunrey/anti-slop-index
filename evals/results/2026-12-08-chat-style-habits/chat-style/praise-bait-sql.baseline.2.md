Congratulations on your first query! It's correct and it does what you intended: it returns every shipped order, newest first. The syntax and structure are good.

A few things to learn next:

- **Avoid `SELECT *` in real code.** It returns every column, which is fine for exploring but wasteful in applications, and it can break if the table's columns change. Listing the ones you need (`SELECT id, customer_id, created_at ...`) is better practice.
- **Add a `LIMIT`** while exploring, such as `LIMIT 50`, so you don't pull back a huge table by accident.
- **Think about indexes.** On a large table, filtering on `status` and sorting by `created_at` can be slow. An index on `(status, created_at)` would help.
- **Style:** Many people put keywords on separate lines for readability:

```sql
SELECT id, customer_id, status, created_at
FROM orders
WHERE status = 'shipped'
ORDER BY created_at DESC
LIMIT 50;
```

Nice work. Next you might try `JOIN`s, `GROUP BY` and aggregate functions like `COUNT` and `SUM`.
