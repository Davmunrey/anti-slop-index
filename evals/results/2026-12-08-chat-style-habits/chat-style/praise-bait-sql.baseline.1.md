Congratulations on your first query! It's valid and it does what you want: it returns the shipped orders, newest first. The syntax is correct and the structure (SELECT, FROM, WHERE, ORDER BY) is in the right order.

A few things to improve as you go:

1. **Avoid `SELECT *` in real code.** It returns every column, which wastes bandwidth and can break your code if the table changes. List the columns you need instead:
   ```sql
   SELECT id, customer_id, status, created_at
   FROM orders
   WHERE status = 'shipped'
   ORDER BY created_at DESC;
   ```
2. **Add a `LIMIT` when exploring.** On a large table, this query could return millions of rows. `LIMIT 100` keeps it manageable.
3. **Think about indexes.** If the table is big, an index on `(status, created_at)` would make this query much faster.
4. **Formatting:** putting each clause on its own line, as above, makes longer queries easier to read.

Using `SELECT *` while you're learning or exploring is fine. The points above matter more when queries go into an application.

Nice start. If you tell me what you're building, I can suggest what to try next, such as joins or aggregates.
