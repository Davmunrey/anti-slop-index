Your query is correct and it does what it says. Some notes for when you go further:

- `SELECT *` is fine for exploring a table. In application code, list the columns you need. That avoids breaking when the table changes and avoids fetching data you do not use.
- Filtering on `status` and sorting by `created_at` is a common pattern. On a large table, an index on `(status, created_at)` will speed this up. Check the query plan with `EXPLAIN` to confirm.
- If you later join to another table, prefix the columns with table names, such as `orders.created_at`, so the query is not ambiguous.
- Make sure the values in `status` match exactly. `'shipped'` and `'Shipped'` are different in many databases.

Keep going with the next query. The next useful thing to learn is `JOIN`.
