It is correct: it returns every shipped order, newest first. Three changes would make it ready for real use:

1. Name the columns instead of using `SELECT *`. You fetch only what you need, and the result does not change shape when someone adds a column to `orders`.
2. Add a limit if you only need the most recent orders, for example `LIMIT 50`. Without it, the query returns every shipped order ever. `LIMIT` works in PostgreSQL, MySQL and SQLite; SQL Server uses `TOP` instead.
3. Add a tiebreaker to the sort, such as `ORDER BY created_at DESC, id DESC`, if two orders can share a timestamp. Without one, rows with the same timestamp can come back in a different order on each run, which breaks paging.

On a large table, an index on `(status, created_at)` lets the database find and sort these rows without scanning the whole table.

```sql
SELECT id, created_at  -- list the columns you need
FROM orders
WHERE status = 'shipped'
ORDER BY created_at DESC, id DESC
LIMIT 50;
```
